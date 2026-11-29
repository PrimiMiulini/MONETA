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
})

const colors = useChartColors()

const data = computed(() => ({
  labels: props.months.map((m) => shortMonthLabel(m.month)),
  datasets: [
    { label: t('common.income'), data: props.months.map((m) => Number(m.income)), backgroundColor: colors.value.income },
    { label: t('common.expenses'), data: props.months.map((m) => Number(m.expense)), backgroundColor: colors.value.expense },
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
    legend: {
      position: 'top',
      align: 'end',
      labels: { color: colors.value.axis, boxWidth: 10, boxHeight: 10, useBorderRadius: true, borderRadius: 3 },
    },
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
    x: { grid: { display: false }, border: { display: false }, ticks: { color: colors.value.axis } },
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
  <div class="relative" :class="height">
    <Bar :data="data" :options="options" :aria-label="t('charts.incomeVsExpenses')" role="img" />
  </div>
</template>
