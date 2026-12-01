<script setup>
import { t } from '@/i18n'
</script>

<template>
  <div class="min-h-dvh grid place-items-center p-6 text-center">
    <div>
      <p class="text-6xl font-semibold num">404</p>
      <h1 class="text-xl font-semibold mt-4">{{ t('notFound.title') }}</h1>
      <p class="text-muted mt-1">{{ t('notFound.text') }}</p>
      <RouterLink :to="{ name: 'dashboard' }" class="btn-primary mt-6">{{ t('notFound.back') }}</RouterLink>
    </div>
  </div>
</template>
