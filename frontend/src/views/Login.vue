<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import FormField from '@/components/FormField.vue'
import AuthLayout from '@/layouts/AuthLayout.vue'
import { safeRedirect } from '@/router'
import { t } from '@/i18n'
import { login } from '@/services/auth'

const router = useRouter()
const route = useRoute()

const form = reactive({ email: '', password: '' })
const errors = ref({})
const formError = ref('')
const submitting = ref(false)

async function submit() {
  errors.value = {}
  formError.value = ''
  submitting.value = true
  try {
    await login(form.email, form.password)
    router.replace(safeRedirect(route.query.redirect))
  } catch (error) {
    if (error.code === 'VALIDATION_ERROR') errors.value = error.details
    else formError.value = error.message
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <AuthLayout :title="t('auth.loginTitle')" :subtitle="t('auth.loginSubtitle')">
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <FormField :label="t('auth.email')" for="login-email" :error="errors.email">
        <input
          id="login-email"
          v-model="form.email"
          type="email"
          autocomplete="email"
          class="input"
          :class="{ 'input-error': errors.email }"
          required
        />
      </FormField>
      <FormField :label="t('auth.password')" for="login-password" :error="errors.password">
        <input
          id="login-password"
          v-model="form.password"
          type="password"
          autocomplete="current-password"
          class="input"
          :class="{ 'input-error': errors.password }"
          required
        />
      </FormField>
      <p v-if="formError" class="text-sm text-danger" role="alert">{{ formError }}</p>
      <button type="submit" class="btn-primary w-full" :disabled="submitting">
        {{ submitting ? t('auth.loggingIn') : t('auth.loginTitle') }}
      </button>
    </form>
    <p class="text-sm text-muted mt-6">
      {{ t('auth.newHere') }}
      <RouterLink :to="{ name: 'register' }" class="font-medium text-ink underline underline-offset-2 hover:no-underline">{{ t('auth.createAccountLink') }}</RouterLink>
    </p>
  </AuthLayout>
</template>
