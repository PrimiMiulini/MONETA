<script setup>
import { CircleAlert } from 'lucide-vue-next'

import { t } from '@/i18n'

defineProps({ message: { type: String, required: true } })
const emit = defineEmits(['retry'])
</script>

<template>
  <div class="panel flex flex-col sm:flex-row sm:items-center gap-4 p-5 border-danger/40 bg-danger-soft" role="alert">
    <CircleAlert class="size-5 text-danger shrink-0" />
    <p class="text-sm flex-1">{{ message }}</p>
    <button class="btn-secondary" @click="emit('retry')">{{ t('common.tryAgain') }}</button>
  </div>
</template>
