<script setup>
import { ChartColumn } from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'

import CashflowChart from '@/components/charts/CashflowChart.vue'
import CategoryDonut from '@/components/charts/CategoryDonut.vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import LoadingState from '@/components/LoadingState.vue'
import MonthSwitcher from '@/components/MonthSwitcher.vue'
import PageHeader from '@/components/PageHeader.vue'
import SegmentedControl from '@/components/SegmentedControl.vue'
import { slotMap } from '@/composables/chartColors'
import { categoriesApi, dashboardApi } from '@/services/finance'
import { currentMonth, formatIDR, monthLabel, sumMoney } from '@/utils/format'

const endMonth = ref(currentMonth())
const range = ref(6)
const breakdownType = ref('expense')

const months = ref([])
const breakdown = ref(null)
const categories = ref([])
const loading = ref(true)
const error = ref('')

const RANGE_OPTIONS = [
  { value: 6, label: '6 months' },
  { value: 12, label: '12 months' },
]
const TYPE_OPTIONS = [
  { value: 'expense', label: 'Expenses' },
  { value: 'income', label: 'Income' },
]

const totals = computed(() => ({
  income: sumMoney(months.value.map((m) => m.income)),
  expense: sumMoney(months.value.map((m) => m.expense)),
  net: sumMoney(months.value.map((m) => m.net_cash_flow)),
}))
const slots = computed(() => slotMap(categories.value.filter((c) => c.type === breakdownType.value)))
const rangeLabel = computed(() => `${monthLabel(months.value[0]?.month ?? endMonth.value)} to ${monthLabel(endMonth.value)}`)

async function load() {
  error.value = ''
  try {
    const [m, b, c] = await Promise.all([
      dashboardApi.monthly({ months: range.value, end_month: endMonth.value }),
      dashboardApi.categories({ month: endMonth.value, type: breakdownType.value }),
      categories.value.length ? Promise.resolve({ categories: categories.value }) : categoriesApi.list(),
    ])
    months.value = m.months
    breakdown.value = b
    categories.value = c.categories
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

watch([endMonth, range, breakdownType], load, { immediate: true })
</script>

<template>
  <PageHeader title="Reports" subtitle="How your income and spending change over time.">
    <SegmentedControl v-model="range" :options="RANGE_OPTIONS" label="Report range" />
    <MonthSwitcher v-model="endMonth" />
  </PageHeader>

  <LoadingState v-if="loading" />
  <ErrorState v-else-if="error" :message="error" @retry="load" />

  <div v-else class="space-y-6">
    <section class="panel grid sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-line" :aria-label="`Totals, ${rangeLabel}`">
      <div class="p-5">
        <p class="text-sm text-muted">Income, {{ range }} months</p>
        <p class="text-2xl font-bold num mt-1">{{ formatIDR(totals.income) }}</p>
      </div>
      <div class="p-5">
        <p class="text-sm text-muted">Expenses, {{ range }} months</p>
        <p class="text-2xl font-bold num mt-1">{{ formatIDR(totals.expense) }}</p>
      </div>
      <div class="p-5">
        <p class="text-sm text-muted">Net cash flow</p>
        <p class="text-2xl font-bold num mt-1" :class="Number(totals.net) < 0 ? 'text-danger' : 'text-accent'">
          {{ formatIDR(totals.net, { sign: true }) }}
        </p>
      </div>
    </section>

    <section class="panel p-5 min-w-0" aria-labelledby="monthly-title">
      <h2 id="monthly-title" class="font-semibold">Monthly cash flow</h2>
      <p class="text-sm text-muted">{{ rangeLabel }}</p>
      <div class="mt-4"><CashflowChart :months="months" /></div>

      <div class="mt-6 overflow-x-auto">
        <table class="w-full text-sm">
          <caption class="sr-only">Income, expenses and net cash flow per month</caption>
          <thead>
            <tr class="text-left text-muted border-b border-line">
              <th scope="col" class="font-medium py-2 pr-3">Month</th>
              <th scope="col" class="font-medium py-2 px-3 text-right">Income</th>
              <th scope="col" class="font-medium py-2 px-3 text-right">Expenses</th>
              <th scope="col" class="font-medium py-2 pl-3 text-right">Net</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line">
            <tr v-for="m in [...months].reverse()" :key="m.month">
              <th scope="row" class="font-medium text-left py-2.5 pr-3">{{ monthLabel(m.month) }}</th>
              <td class="py-2.5 px-3 text-right num">{{ formatIDR(m.income) }}</td>
              <td class="py-2.5 px-3 text-right num">{{ formatIDR(m.expense) }}</td>
              <td class="py-2.5 pl-3 text-right num font-semibold" :class="{ 'text-danger': Number(m.net_cash_flow) < 0 }">
                {{ formatIDR(m.net_cash_flow, { sign: true }) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="panel p-5" aria-labelledby="breakdown-title">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 id="breakdown-title" class="font-semibold">By category</h2>
          <p class="text-sm text-muted">{{ monthLabel(endMonth) }}</p>
        </div>
        <SegmentedControl v-model="breakdownType" :options="TYPE_OPTIONS" label="Category type" />
      </div>
      <div class="mt-5 max-w-3xl">
        <CategoryDonut
          v-if="breakdown?.categories.length"
          :items="breakdown.categories"
          :total="breakdown.total"
          :slots="slots"
          :label="breakdownType === 'expense' ? 'Spent' : 'Earned'"
        />
        <EmptyState
          v-else
          :title="breakdownType === 'expense' ? 'No expenses in this month' : 'No income in this month'"
          text="Pick another month with the arrows above."
        >
          <template #icon><ChartColumn class="size-5" /></template>
        </EmptyState>
      </div>
    </section>
  </div>
</template>
