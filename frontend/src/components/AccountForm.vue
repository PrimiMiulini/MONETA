<script setup>
import { reactive, ref, watch } from 'vue'

import { accountsApi } from '@/services/finance'
import { ACCOUNT_TYPE_LABELS, amountToInput, parseAmountInput } from '@/utils/format'

import AmountInput from './AmountInput.vue'
import BaseModal from './BaseModal.vue'
import FormField from './FormField.vue'

const props = defineProps({
  open: { type: Boolean, default: false },
  account: { type: Object, default: null }, // null = create
})
const emit = defineEmits(['close', 'saved'])

const form = reactive({ account_name: '', account_type: 'bank', opening_balance: '' })
const errors = ref({})
const formError = ref('')
const saving = ref(false)

watch(
  () => props.open,
  (open) => {
    if (!open) return
    errors.value = {}
    formError.value = ''
    form.account_name = props.account?.account_name ?? ''
    form.account_type = props.account?.account_type ?? 'bank'
    form.opening_balance = props.account ? amountToInput(props.account.opening_balance) : ''
  },
)

async function submit() {
  errors.value = {}
  formError.value = ''
  const opening = form.opening_balance.trim() === '' ? '0' : parseAmountInput(form.opening_balance)
  if (opening === null) {
    errors.value = { opening_balance: 'Enter an amount like 1500000 or 1.500.000.' }
    return
  }

  saving.value = true
  const body = { account_name: form.account_name, account_type: form.account_type, opening_balance: opening }
  try {
    const data = props.account ? await accountsApi.update(props.account.id, body) : await accountsApi.create(body)
    emit('saved', data.account)
  } catch (error) {
    errors.value = error.details || {}
    if (error.code === 'ACCOUNT_NAME_TAKEN') errors.value = { account_name: error.message }
    else if (!Object.keys(errors.value).length) formError.value = error.message
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <BaseModal
    :open="open"
    :title="account ? 'Edit account' : 'Add account'"
    description="Opening balance is what the account held before you started tracking it."
    @close="emit('close')"
  >
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <FormField label="Account name" for="account-name" :error="errors.account_name">
        <input
          id="account-name"
          v-model="form.account_name"
          class="input"
          :class="{ 'input-error': errors.account_name }"
          maxlength="100"
          placeholder="e.g. BCA, Wallet, GoPay"
          required
        />
      </FormField>
      <FormField label="Type" for="account-type" :error="errors.account_type">
        <select id="account-type" v-model="form.account_type" class="input">
          <option v-for="(label, value) in ACCOUNT_TYPE_LABELS" :key="value" :value="value">{{ label }}</option>
        </select>
      </FormField>
      <FormField label="Opening balance" for="account-opening" :error="errors.opening_balance" hint="Leave empty for Rp0.">
        <AmountInput id="account-opening" v-model="form.opening_balance" :invalid="!!errors.opening_balance" />
      </FormField>
      <p v-if="formError" class="text-sm text-danger" role="alert">{{ formError }}</p>
      <div class="flex justify-end gap-2 pt-2">
        <button type="button" class="btn-secondary" @click="emit('close')">Cancel</button>
        <button type="submit" class="btn-primary" :disabled="saving">
          {{ saving ? 'Saving…' : account ? 'Save changes' : 'Add account' }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>
