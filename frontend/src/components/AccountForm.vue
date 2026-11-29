<script setup>
import { reactive, ref, watch } from 'vue'

import { accountsApi } from '@/services/finance'
import { t } from '@/i18n'
import { ACCOUNT_TYPES, amountToInput, parseAmountInput } from '@/utils/format'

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
    errors.value = { opening_balance: t('amount.invalid') }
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
    :title="account ? t('accountForm.editTitle') : t('accountForm.addTitle')"
    :description="t('accountForm.description')"
    @close="emit('close')"
  >
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <FormField :label="t('accountForm.name')" for="account-name" :error="errors.account_name">
        <input
          id="account-name"
          v-model="form.account_name"
          class="input"
          :class="{ 'input-error': errors.account_name }"
          maxlength="100"
          :placeholder="t('accountForm.namePlaceholder')"
          required
        />
      </FormField>
      <FormField :label="t('accountForm.type')" for="account-type" :error="errors.account_type">
        <select id="account-type" v-model="form.account_type" class="input">
          <option v-for="value in ACCOUNT_TYPES" :key="value" :value="value">{{ t(`accountTypes.${value}`) }}</option>
        </select>
      </FormField>
      <FormField :label="t('accountForm.opening')" for="account-opening" :error="errors.opening_balance" :hint="t('accountForm.openingHint')">
        <AmountInput id="account-opening" v-model="form.opening_balance" :invalid="!!errors.opening_balance" />
      </FormField>
      <p v-if="formError" class="text-sm text-danger" role="alert">{{ formError }}</p>
      <div class="flex justify-end gap-2 pt-2">
        <button type="button" class="btn-secondary" @click="emit('close')">{{ t('common.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="saving">
          {{ saving ? t('common.saving') : account ? t('common.saveChanges') : t('accountForm.submit') }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>
