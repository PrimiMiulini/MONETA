<script setup>
import { computed } from 'vue'
import { Doughnut } from 'vue-chartjs'

import { colorForSlot, useChartColors } from '@/composables/chartColors'
import { t } from '@/i18n'
import { categoryName } from '@/i18n/categories'
import { formatIDR } from '@/utils/format'

import './setup'

const props = defineProps({
  items: { type: Array, required: true }, // [{ category_id, name, total, percentage }]
  total: { type: String, required: true },
  slots: { type: Map, required: true }, // category_id -> stable color slot
  label: { type: String, required: true },
  stacked: { type: Boolean, default: false }, // chart above the list (for narrow panels)
})

const colors = useChartColors()

// Whole percents read calmer next to rupiah figures; slivers under 1% stay visible as "<1%".
function share(value) {
  const n = Number(value)
  return n > 0 && n < 1 ? '<1%' : `${Math.round(n)}%`
}

const rows = computed(() =>
  props.items.map((item) => ({
    ...item,
    label: categoryName(item.name, item.is_system),
    color: colorForSlot(colors.value, props.slots.get(item.category_id)),
  })),
)

const data = computed(() => ({
  labels: rows.value.map((row) => row.label),
  datasets: [
    {
      data: rows.value.map((row) => Number(row.total)),
      backgroundColor: rows.value.map((row) => row.color),
      borderColor: colors.value.surface,
      borderWidth: 2,
      hoverOffset: 4,
    },
  ],
}))

const options = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  cutout: '70%',
  plugins: {
    legend: { display: false },
    tooltip: {
      backgroundColor: colors.value.tooltipBg,
      titleColor: colors.value.tooltipText,
      bodyColor: colors.value.tooltipText,
      padding: 10,
      callbacks: {
        label: (item) => ` ${formatIDR(item.raw)} (${share(rows.value[item.dataIndex].percentage)})`,
      },
    },
  },
}))
</script>

<template>
  <div class="flex flex-col gap-6 items-center" :class="{ 'sm:flex-row': !stacked }">
    <div class="relative size-44 shrink-0">
      <Doughnut :data="data" :options="options" role="img" :aria-label="t('charts.byCategory', { label })" />
      <div class="absolute inset-0 grid place-items-center pointer-events-none text-center">
        <div>
          <p class="text-xs text-muted">{{ label }}</p>
          <p class="text-sm font-medium num">{{ formatIDR(total) }}</p>
        </div>
      </div>
    </div>
    <ul class="w-full min-w-0 space-y-3">
      <li v-for="row in rows" :key="row.category_id" class="flex items-center gap-3 text-sm min-w-0">
        <span class="size-2 rounded-full shrink-0" :style="{ background: row.color }" aria-hidden="true" />
        <span class="flex-1 min-w-0 truncate">{{ row.label }}</span>
        <span class="num text-muted shrink-0 text-right w-10">{{ share(row.percentage) }}</span>
        <span class="num font-medium shrink-0 text-right min-w-24">{{ formatIDR(row.total) }}</span>
      </li>
    </ul>
  </div>
</template>
