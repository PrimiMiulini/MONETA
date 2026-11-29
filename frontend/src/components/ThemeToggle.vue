<script setup>
import { Moon, Sun } from 'lucide-vue-next'

import { useTheme } from '@/composables/useTheme'

const { isDark, toggle } = useTheme()
</script>

<template>
  <button class="icon-btn" :aria-label="isDark ? 'Switch to light mode' : 'Switch to dark mode'" @click="toggle">
    <Sun v-if="isDark" class="size-[18px]" />
    <Moon v-else class="size-[18px]" />
  </button>
</template>
