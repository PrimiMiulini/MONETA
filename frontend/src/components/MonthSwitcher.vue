<script setup>
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'
import { computed } from 'vue'

import { t } from '@/i18n'
import { currentMonth, monthLabel, shiftMonth } from '@/utils/format'

const model = defineModel({ type: String, required: true })
const atLatest = computed(() => model.value >= currentMonth())
</script>

<template>
  <div class="inline-flex items-center gap-1 rounded-[10px] border border-line bg-surface p-1">
    <button class="icon-btn size-8 rounded-md" :aria-label="t('month.previous')" @click="model = shiftMonth(model, -1)">
      <ChevronLeft class="size-4" />
    </button>
    <span class="min-w-32 text-center text-sm font-medium num" aria-live="polite">{{ monthLabel(model) }}</span>
    <button
      class="icon-btn size-8 rounded-md disabled:opacity-30 disabled:cursor-not-allowed"
      :aria-label="t('month.next')"
      :disabled="atLatest"
      @click="model = shiftMonth(model, 1)"
    >
      <ChevronRight class="size-4" />
    </button>
  </div>
</template>
