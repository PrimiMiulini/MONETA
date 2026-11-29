<script setup>
import { computed, nextTick, reactive, ref, watch } from 'vue'

import { categoryUsage, lastChoice, remember } from '@/composables/transactionMemory'
import { t } from '@/i18n'
import { categoryName } from '@/i18n/categories'
import { transactionsApi } from '@/services/finance'
import { amountToInput, parseAmountInput, todayISO } from '@/utils/format'

import AmountInput from './AmountInput.vue'
import BaseModal from './BaseModal.vue'
import ChoiceChips from './ChoiceChips.vue'
import FormField from './FormField.vue'
import SegmentedControl from './SegmentedControl.vue'

const props = defineProps({
  open: { type: Boolean, default: false },
  transaction: { type: Object, default: null }, // null = create
  accounts: { type: Array, required: true },
  categories: { type: Array, required: true },
})
// saved(transaction, { another }) — another = true when the user wants to keep adding
const emit = defineEmits(['close', 'saved'])

const QUICK_AMOUNTS = [5000, 10000, 20000, 50000, 100000]

const TYPES = computed(() => [
  { value: 'expense', label: t('common.expense') },
  { value: 'income', label: t('common.income') },
])

const form = reactive({ type: 'expense', amount: '', account_id: '', category_id: '', transaction_date: '', description: '' })
const errors = ref({})
const formError = ref('')
const saving = ref(false)
const usage = ref({}) // snapshot taken when the form opens, so chips don't jump around while choosing

const isCreate = computed(() => !props.transaction)

const accountOptions = computed(() => props.accounts.map((a) => ({ value: a.id, label: a.account_name })))

// Most-used categories first, then alphabetical.
const categoryOptions = computed(() =>
  props.categories
    .filter((c) => c.type === form.type)
    .map((c) => ({ value: c.id, label: categoryName(c), uses: usage.value[c.id] ?? 0 }))
    .sort((a, b) => b.uses - a.uses || a.label.localeCompare(b.label)),
)

function rememberedFor(type) {
  const last = lastChoice(type)
  return {
    account_id: props.accounts.some((a) => a.id === last.account_id) ? last.account_id : null,
    category_id: props.categories.some((c) => c.id === last.category_id && c.type === type) ? last.category_id : '',
  }
}

watch(
  () => props.open,
  async (open) => {
    if (!open) return
    errors.value = {}
    formError.value = ''
    usage.value = categoryUsage()
    const tx = props.transaction
    if (tx) {
      Object.assign(form, {
        type: tx.type,
        amount: amountToInput(tx.amount),
        account_id: tx.account.id,
        category_id: tx.category.id,
        transaction_date: tx.transaction_date,
        description: tx.description ?? '',
      })
      return
    }
    const remembered = rememberedFor('expense')
    Object.assign(form, {
      type: 'expense',
      amount: '',
      account_id: remembered.account_id ?? props.accounts[0]?.id ?? '',
      category_id: remembered.category_id,
      transaction_date: todayISO(),
      description: '',
    })
  },
)

// Switching income/expense loads what was used last time for that type.
function changeType(type) {
  form.type = type
  const remembered = rememberedFor(type)
  if (isCreate.value && remembered.account_id) form.account_id = remembered.account_id
  form.category_id = remembered.category_id
}

function setQuickAmount(value) {
  form.amount = String(value)
  errors.value = { ...errors.value, amount: undefined }
}

function quickLabel(value) {
  return t('transactionForm.thousands', { n: value / 1000 })
}

async function submit(another = false) {
  errors.value = {}
  formError.value = ''
  const amount = parseAmountInput(form.amount)
  const local = {}
  if (!amount || Number(amount) <= 0) local.amount = t('transactionForm.amountError')
  if (!form.account_id) local.account_id = t('transactionForm.accountError')
  if (!form.category_id) local.category_id = t('transactionForm.categoryError')
  if (!form.transaction_date) local.transaction_date = t('transactionForm.dateError')
  if (Object.keys(local).length) {
    errors.value = local
    return
  }

  saving.value = true
  const body = {
    type: form.type,
    amount,
    account_id: Number(form.account_id),
    category_id: Number(form.category_id),
    transaction_date: form.transaction_date,
    description: form.description,
  }
  try {
    const data = isCreate.value
      ? await transactionsApi.create(body)
      : await transactionsApi.update(props.transaction.id, body)
    remember(body)
    emit('saved', data.transaction, { another })
    if (another) {
      // Keep type, account, category and date; clear what changes every time.
      form.amount = ''
      form.description = ''
      await nextTick()
      document.getElementById('tx-amount')?.focus()
    }
  } catch (error) {
    errors.value = error.details || {}
    if (!Object.keys(errors.value).length) formError.value = error.message
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <BaseModal :open="open" :title="transaction ? t('transactionForm.editTitle') : t('transactionForm.addTitle')" @close="emit('close')">
    <div v-if="!accounts.length" class="text-sm text-muted space-y-4">
      <p>{{ t('transactionForm.needAccount') }}</p>
      <RouterLink :to="{ name: 'accounts', query: { new: '1' } }" class="btn-primary" @click="emit('close')">
        {{ t('accounts.add') }}
      </RouterLink>
    </div>
    <form v-else class="space-y-5" novalidate @submit.prevent="submit(false)">
      <SegmentedControl :model-value="form.type" :options="TYPES" :label="t('transactions.typeLabel')" @update:model-value="changeType" />

      <FormField :label="t('transactionForm.amount')" for="tx-amount" :error="errors.amount">
        <AmountInput id="tx-amount" v-model="form.amount" :invalid="!!errors.amount" autofocus />
        <div v-if="form.type === 'expense'" class="flex flex-wrap gap-1.5 mt-2" :aria-label="t('transactionForm.quickAmounts')" role="group">
          <button
            v-for="value in QUICK_AMOUNTS"
            :key="value"
            type="button"
            class="h-7 px-2.5 rounded-full bg-surface-2 text-xs font-semibold text-muted hover:text-ink cursor-pointer num"
            @click="setQuickAmount(value)"
          >
            {{ quickLabel(value) }}
          </button>
        </div>
      </FormField>

      <div>
        <p id="tx-category-label" class="label">{{ t('transactionForm.category') }}</p>
        <ChoiceChips
          v-model="form.category_id"
          :options="categoryOptions"
          :label="t('transactionForm.category')"
          label-id="tx-category-label"
          :invalid="!!errors.category_id"
        />
        <p v-if="errors.category_id" class="text-xs text-danger mt-1.5">{{ errors.category_id }}</p>
      </div>

      <div>
        <p id="tx-account-label" class="label">{{ t('transactionForm.account') }}</p>
        <ChoiceChips
          v-model="form.account_id"
          :options="accountOptions"
          :label="t('transactionForm.account')"
          label-id="tx-account-label"
          :invalid="!!errors.account_id"
        />
        <p v-if="errors.account_id" class="text-xs text-danger mt-1.5">{{ errors.account_id }}</p>
      </div>

      <div class="grid sm:grid-cols-[11rem_1fr] gap-4">
        <FormField :label="t('transactionForm.date')" for="tx-date" :error="errors.transaction_date">
          <input id="tx-date" v-model="form.transaction_date" type="date" class="input" :class="{ 'input-error': errors.transaction_date }" />
        </FormField>
        <FormField :label="t('transactionForm.description')" for="tx-description" :error="errors.description" :hint="t('common.optional')">
          <input id="tx-description" v-model="form.description" class="input" maxlength="255" :placeholder="t('transactionForm.descriptionPlaceholder')" />
        </FormField>
      </div>

      <p v-if="formError" class="text-sm text-danger" role="alert">{{ formError }}</p>
      <!-- Sticky so Save is always reachable on a phone without scrolling -->
      <div class="sticky bottom-0 -mx-5 -mb-5 px-5 py-3 bg-surface border-t border-line flex flex-wrap justify-end gap-2">
        <button type="button" class="btn-ghost hidden sm:inline-flex" @click="emit('close')">{{ t('common.cancel') }}</button>
        <button v-if="isCreate" type="button" class="btn-secondary" :disabled="saving" @click="submit(true)">
          {{ t('transactionForm.saveAndAdd') }}
        </button>
        <button type="submit" class="btn-primary" :disabled="saving">
          {{ saving ? t('common.saving') : transaction ? t('common.saveChanges') : t('transactionForm.save') }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>
