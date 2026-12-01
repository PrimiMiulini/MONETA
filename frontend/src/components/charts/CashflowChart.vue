<script setup>
import { computed } from 'vue'
import { Bar } from 'vue-chartjs'

import { useChartColors } from '@/composables/chartColors'
import { t } from '@/i18n'
import { formatCompactIDR, formatIDR, monthLabel, shortMonthLabel } from '@/utils/format'

import './setup'

const props = defineProps({
  months: { type: Array, required: true }, // [{ month, income, expense, net_cash_flow }]
  height: { type: String, default: 'h-64' },
  highlightLast: { type: Boolean, default: true }, // the selected month leads, earlier months step back
})

const colors = useChartColors()

// Earlier months at 40% opacity so the selected month reads first. Within each month, income stays
// the stronger bar, so the pair still reads the same way.
function shades(color) {
  const last = props.months.length - 1
  return props.months.map((_, i) => (props.highlightLast && i !== last ? `${color}66` : color))
}

const data = computed(() => ({
  labels: props.months.map((m) => shortMonthLabel(m.month)),
  datasets: [
    { label: t('common.income'), data: props.months.map((m) => Number(m.income)), backgroundColor: shades(colors.value.income), color: colors.value.income },
    { label: t('common.expenses'), data: props.months.map((m) => Number(m.expense)), backgroundColor: shades(colors.value.expense), color: colors.value.expense },
  ].map((dataset) => ({
    ...dataset,
    borderRadius: 4,
    borderSkipped: 'start',
    borderWidth: 0,
    maxBarThickness: 22,
    categoryPercentage: 0.62,
    barPercentage: 0.9,
  })),
}))

const options = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  interaction: { mode: 'index', intersect: false },
  plugins: {
    legend: { display: false },
    tooltip: {
      backgroundColor: colors.value.tooltipBg,
      titleColor: colors.value.tooltipText,
      bodyColor: colors.value.tooltipText,
      padding: 10,
      boxPadding: 4,
      callbacks: {
        title: (items) => monthLabel(props.months[items[0].dataIndex].month),
        label: (item) => ` ${item.dataset.label}: ${formatIDR(item.raw)}`,
        footer: (items) => t('charts.net', { amount: formatIDR(props.months[items[0].dataIndex].net_cash_flow, { sign: true }) }),
      },
    },
  },
  scales: {
    x: {
      grid: { display: false },
      border: { display: false },
      ticks: {
        color: (ctx) => (props.highlightLast && ctx.index === props.months.length - 1 ? colors.value.income : colors.value.axis),
      },
    },
    y: {
      beginAtZero: true,
      border: { display: false },
      grid: { color: colors.value.grid },
      ticks: { color: colors.value.axis, maxTicksLimit: 5, callback: (value) => formatCompactIDR(value) },
    },
  },
}))
</script>

<template>
  <ul class="flex justify-end gap-4 text-xs text-muted" aria-hidden="true">
    <li v-for="dataset in data.datasets" :key="dataset.label" class="flex items-center gap-2">
      <span class="size-2 rounded-full" :style="{ background: dataset.color }" />{{ dataset.label }}
    </li>
  </ul>
  <div class="relative mt-2" :class="height">
    <Bar :data="data" :options="options" :aria-label="t('charts.incomeVsExpenses')" role="img" />
  </div>
</template>
