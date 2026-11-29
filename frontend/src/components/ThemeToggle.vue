<script setup>
import { Moon, Sun } from 'lucide-vue-next'

import { useTheme } from '@/composables/useTheme'
import { t } from '@/i18n'

const { isDark, toggle } = useTheme()
</script>

<template>
  <button class="icon-btn" :aria-label="isDark ? t('theme.toLight') : t('theme.toDark')" @click="toggle">
    <Sun v-if="isDark" class="size-[18px]" />
    <Moon v-else class="size-[18px]" />
  </button>
</template>
