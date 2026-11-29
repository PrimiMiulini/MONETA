<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

import FormField from '@/components/FormField.vue'
import { useToast } from '@/composables/useToast'
import AuthLayout from '@/layouts/AuthLayout.vue'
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
    toast.success('Your account is ready. Start by adding the accounts you use.')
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
  <AuthLayout title="Create your account" subtitle="It takes less than a minute.">
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <FormField label="Name" for="register-name" :error="errors.name">
        <input id="register-name" v-model="form.name" autocomplete="name" class="input" :class="{ 'input-error': errors.name }" required />
      </FormField>
      <FormField label="Email" for="register-email" :error="errors.email">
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
        label="Password"
        for="register-password"
        :error="errors.password"
        hint="At least 8 characters, with a letter and a number."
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
        {{ submitting ? 'Creating account…' : 'Create account' }}
      </button>
    </form>
    <p class="text-sm text-muted mt-6">
      Already have an account?
      <RouterLink :to="{ name: 'login' }" class="font-semibold text-accent hover:underline">Log in</RouterLink>
    </p>
  </AuthLayout>
</template>
