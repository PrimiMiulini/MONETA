<script setup>
import { computed, reactive, ref, watch } from 'vue'

import { transactionsApi } from '@/services/finance'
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

const TYPES = [
  { value: 'expense', label: 'Expense' },
  { value: 'income', label: 'Income' },
]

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
  if (!amount || Number(amount) <= 0) local.amount = 'Enter an amount greater than zero, like 25000 or 25.000.'
  if (!form.account_id) local.account_id = 'Choose an account.'
  if (!form.category_id) local.category_id = 'Choose a category.'
  if (!form.transaction_date) local.transaction_date = 'Choose a date.'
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
  <BaseModal :open="open" :title="transaction ? 'Edit transaction' : 'Add transaction'" @close="emit('close')">
    <p v-if="!accounts.length" class="text-sm text-muted">
      Add an account first. Every transaction belongs to an account.
    </p>
    <form v-else class="space-y-4" novalidate @submit.prevent="submit">
      <SegmentedControl v-model="form.type" :options="TYPES" label="Transaction type" />

      <FormField label="Amount" for="tx-amount" :error="errors.amount">
        <AmountInput id="tx-amount" v-model="form.amount" :invalid="!!errors.amount" />
      </FormField>

      <div class="grid sm:grid-cols-2 gap-4">
        <FormField label="Account" for="tx-account" :error="errors.account_id">
          <select id="tx-account" v-model="form.account_id" class="input" :class="{ 'input-error': errors.account_id }">
            <option v-for="account in accounts" :key="account.id" :value="account.id">{{ account.account_name }}</option>
          </select>
        </FormField>
        <FormField label="Category" for="tx-category" :error="errors.category_id">
          <select id="tx-category" v-model="form.category_id" class="input" :class="{ 'input-error': errors.category_id }">
            <option value="" disabled>Choose a category</option>
            <option v-for="category in categoryOptions" :key="category.id" :value="category.id">{{ category.name }}</option>
          </select>
        </FormField>
      </div>

      <FormField label="Date" for="tx-date" :error="errors.transaction_date">
        <input id="tx-date" v-model="form.transaction_date" type="date" class="input" :class="{ 'input-error': errors.transaction_date }" />
      </FormField>

      <FormField label="Description" for="tx-description" :error="errors.description" hint="Optional">
        <input id="tx-description" v-model="form.description" class="input" maxlength="255" placeholder="e.g. Lunch with team" />
      </FormField>

      <p v-if="formError" class="text-sm text-danger" role="alert">{{ formError }}</p>
      <div class="flex justify-end gap-2 pt-2">
        <button type="button" class="btn-secondary" @click="emit('close')">Cancel</button>
        <button type="submit" class="btn-primary" :disabled="saving">
          {{ saving ? 'Saving…' : transaction ? 'Save changes' : 'Add transaction' }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>
