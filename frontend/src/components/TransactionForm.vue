<script setup>
import { computed, reactive, ref, watch } from 'vue'

import { transactionsApi } from '@/services/finance'
import { t } from '@/i18n'
import { categoryName } from '@/i18n/categories'
import { amountToInput, parseAmountInput, todayISO } from '@/utils/format'

import AmountInput from './AmountInput.vue'
import BaseModal from './BaseModal.vue'
import FormField from './FormField.vue'
import SegmentedControl from './SegmentedControl.vue'

const props = defineProps({
  open: { type: Boolean, default: false },
  transaction: { type: Object, default: null }, // null = create
  accounts: { type: Array, required: true },
  categories: { type: Array, required: true },
})
const emit = defineEmits(['close', 'saved'])

const TYPES = computed(() => [
  { value: 'expense', label: t('common.expense') },
  { value: 'income', label: t('common.income') },
])

const form = reactive({ type: 'expense', amount: '', account_id: '', category_id: '', transaction_date: '', description: '' })
const errors = ref({})
const formError = ref('')
const saving = ref(false)

const categoryOptions = computed(() => props.categories.filter((category) => category.type === form.type))

watch(
  () => props.open,
  (open) => {
    if (!open) return
    errors.value = {}
    formError.value = ''
    const t = props.transaction
    form.type = t?.type ?? 'expense'
    form.amount = t ? amountToInput(t.amount) : ''
    form.account_id = t?.account.id ?? props.accounts[0]?.id ?? ''
    form.category_id = t?.category.id ?? ''
    form.transaction_date = t?.transaction_date ?? todayISO()
    form.description = t?.description ?? ''
  },
)

// Switching income/expense clears a category that no longer fits.
watch(
  () => form.type,
  () => {
    if (!categoryOptions.value.some((category) => category.id === form.category_id)) form.category_id = ''
  },
)

async function submit() {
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
    const data = props.transaction
      ? await transactionsApi.update(props.transaction.id, body)
      : await transactionsApi.create(body)
    emit('saved', data.transaction)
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
    <p v-if="!accounts.length" class="text-sm text-muted">
      {{ t('transactionForm.needAccount') }}
    </p>
    <form v-else class="space-y-4" novalidate @submit.prevent="submit">
      <SegmentedControl v-model="form.type" :options="TYPES" :label="t('transactions.typeLabel')" />

      <FormField :label="t('transactionForm.amount')" for="tx-amount" :error="errors.amount">
        <AmountInput id="tx-amount" v-model="form.amount" :invalid="!!errors.amount" />
      </FormField>

      <div class="grid sm:grid-cols-2 gap-4">
        <FormField :label="t('transactionForm.account')" for="tx-account" :error="errors.account_id">
          <select id="tx-account" v-model="form.account_id" class="input" :class="{ 'input-error': errors.account_id }">
            <option v-for="account in accounts" :key="account.id" :value="account.id">{{ account.account_name }}</option>
          </select>
        </FormField>
        <FormField :label="t('transactionForm.category')" for="tx-category" :error="errors.category_id">
          <select id="tx-category" v-model="form.category_id" class="input" :class="{ 'input-error': errors.category_id }">
            <option value="" disabled>{{ t('transactionForm.chooseCategory') }}</option>
            <option v-for="category in categoryOptions" :key="category.id" :value="category.id">{{ categoryName(category) }}</option>
          </select>
        </FormField>
      </div>

      <FormField :label="t('transactionForm.date')" for="tx-date" :error="errors.transaction_date">
        <input id="tx-date" v-model="form.transaction_date" type="date" class="input" :class="{ 'input-error': errors.transaction_date }" />
      </FormField>

      <FormField :label="t('transactionForm.description')" for="tx-description" :error="errors.description" :hint="t('common.optional')">
        <input id="tx-description" v-model="form.description" class="input" maxlength="255" :placeholder="t('transactionForm.descriptionPlaceholder')" />
      </FormField>

      <p v-if="formError" class="text-sm text-danger" role="alert">{{ formError }}</p>
      <div class="flex justify-end gap-2 pt-2">
        <button type="button" class="btn-secondary" @click="emit('close')">{{ t('common.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="saving">
          {{ saving ? t('common.saving') : transaction ? t('common.saveChanges') : t('transactionForm.submit') }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>
