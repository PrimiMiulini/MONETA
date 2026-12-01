<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

import FormField from '@/components/FormField.vue'
import { useToast } from '@/composables/useToast'
import AuthLayout from '@/layouts/AuthLayout.vue'
import { t } from '@/i18n'
import { register } from '@/services/auth'

const router = useRouter()
const toast = useToast()

const form = reactive({ name: '', email: '', password: '' })
const errors = ref({})
const formError = ref('')
const submitting = ref(false)

async function submit() {
  errors.value = {}
  formError.value = ''
  submitting.value = true
  try {
    await register(form)
    toast.success(t('auth.welcome'))
    router.replace({ name: 'accounts', query: { new: '1' } })
  } catch (error) {
    if (error.code === 'VALIDATION_ERROR') errors.value = error.details
    else if (error.code === 'EMAIL_ALREADY_REGISTERED') errors.value = { email: error.message }
    else formError.value = error.message
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <AuthLayout :title="t('auth.registerTitle')" :subtitle="t('auth.registerSubtitle')">
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <FormField :label="t('auth.name')" for="register-name" :error="errors.name">
        <input id="register-name" v-model="form.name" autocomplete="name" class="input" :class="{ 'input-error': errors.name }" required />
      </FormField>
      <FormField :label="t('auth.email')" for="register-email" :error="errors.email">
        <input
          id="register-email"
          v-model="form.email"
          type="email"
          autocomplete="email"
          class="input"
          :class="{ 'input-error': errors.email }"
          required
        />
      </FormField>
      <FormField
        :label="t('auth.password')"
        for="register-password"
        :error="errors.password"
        :hint="t('auth.passwordHint')"
      >
        <input
          id="register-password"
          v-model="form.password"
          type="password"
          autocomplete="new-password"
          class="input"
          :class="{ 'input-error': errors.password }"
          required
        />
      </FormField>
      <p v-if="formError" class="text-sm text-danger" role="alert">{{ formError }}</p>
      <button type="submit" class="btn-primary w-full" :disabled="submitting">
        {{ submitting ? t('auth.creating') : t('auth.createAccount') }}
      </button>
    </form>
    <p class="text-sm text-muted mt-6">
      {{ t('auth.haveAccount') }}
      <RouterLink :to="{ name: 'login' }" class="font-medium text-ink underline underline-offset-2 hover:no-underline">{{ t('auth.logInLink') }}</RouterLink>
    </p>
  </AuthLayout>
</template>
