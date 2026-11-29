<script setup>
import { LoaderCircle } from 'lucide-vue-next'

import { t } from '@/i18n'

defineProps({ label: { type: String, default: '' } })
</script>

<template>
  <div class="flex items-center justify-center gap-2 py-16 text-sm text-muted" role="status">
    <LoaderCircle class="size-4 animate-spin" />
    {{ label || t('common.loading') }}
  </div>
</template>
