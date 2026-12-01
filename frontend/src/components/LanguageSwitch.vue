<script setup>
import { LOCALES, locale, setLocale, t } from '@/i18n'
</script>

<template>
  <div role="radiogroup" :aria-label="t('common.language')" class="inline-flex rounded-lg border border-line p-0.5 text-xs font-medium">
    <button
      v-for="option in LOCALES"
      :key="option.value"
      type="button"
      role="radio"
      :aria-checked="locale === option.value"
      :aria-label="option.label"
      class="h-7 px-2 rounded-md uppercase transition-colors cursor-pointer"
      :class="locale === option.value ? 'bg-surface-2 text-ink' : 'text-muted hover:text-ink'"
      @click="setLocale(option.value)"
    >
      {{ option.value }}
    </button>
  </div>
</template>
