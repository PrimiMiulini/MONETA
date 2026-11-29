<script setup>
import { computed } from 'vue'

import BrandMark from '@/components/BrandMark.vue'
import LanguageSwitch from '@/components/LanguageSwitch.vue'
import ThemeToggle from '@/components/ThemeToggle.vue'
import { t } from '@/i18n'

defineProps({ title: { type: String, required: true }, subtitle: { type: String, default: '' } })

// Purely illustrative account split for the brand panel; no amounts are shown.
const illustration = computed(() => [
  { name: t('auth.illustration.bank'), width: 46, color: '#e7e9ea' },
  { name: t('auth.illustration.savings'), width: 30, color: '#a6abaf' },
  { name: t('auth.illustration.ewallet'), width: 14, color: '#71767b' },
  { name: t('auth.illustration.cash'), width: 10, color: '#3e4144' },
])
</script>

<template>
  <div class="min-h-dvh grid lg:grid-cols-[1fr_minmax(28rem,36rem)]">
    <section class="hidden lg:flex flex-col justify-between bg-black text-[#e7e9ea] p-12 xl:p-16 dark:border-r dark:border-line">
      <BrandMark size="lg" class="dark" />
      <div class="max-w-lg">
        <h1 class="text-5xl xl:text-6xl font-extrabold leading-[1.05] tracking-tight">{{ t('auth.tagline') }}</h1>
        <p class="mt-6 text-lg text-[#71767b] leading-relaxed">
          {{ t('auth.pitch') }}
        </p>
        <div class="mt-12">
          <div class="flex h-3 gap-0.5 rounded-full overflow-hidden">
            <span
              v-for="part in illustration"
              :key="part.name"
              class="h-full first:rounded-l-full last:rounded-r-full"
              :style="{ width: `${part.width}%`, background: part.color }"
            />
          </div>
          <div class="mt-3 flex gap-5 text-sm text-[#71767b]">
            <span v-for="part in illustration" :key="part.name" class="inline-flex items-center gap-2">
              <span class="size-2 rounded-sm" :style="{ background: part.color }" />{{ part.name }}
            </span>
          </div>
        </div>
      </div>
      <p class="text-sm text-[#536471]">{{ t('auth.currencyNote') }}</p>
    </section>

    <section class="flex flex-col px-6 sm:px-12 py-8 bg-surface">
      <div class="flex items-center justify-between">
        <BrandMark class="lg:invisible" />
        <div class="flex items-center gap-2"><LanguageSwitch /><ThemeToggle /></div>
      </div>
      <div class="flex-1 flex items-center">
        <div class="w-full max-w-sm mx-auto py-10">
          <h2 class="text-2xl font-bold tracking-tight">{{ title }}</h2>
          <p v-if="subtitle" class="text-muted mt-1.5">{{ subtitle }}</p>
          <div class="mt-8"><slot /></div>
        </div>
      </div>
    </section>
  </div>
</template>
