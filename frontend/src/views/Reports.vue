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
import { useQuickAdd } from '@/composables/useQuickAdd'
import { t } from '@/i18n'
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

const RANGE_OPTIONS = computed(() => [
  { value: 6, label: t('reports.months', { count: 6 }) },
  { value: 12, label: t('reports.months', { count: 12 }) },
])
const TYPE_OPTIONS = computed(() => [
  { value: 'expense', label: t('common.expenses') },
  { value: 'income', label: t('common.income') },
])

const totals = computed(() => ({
  income: sumMoney(months.value.map((m) => m.income)),
  expense: sumMoney(months.value.map((m) => m.expense)),
  net: sumMoney(months.value.map((m) => m.net_cash_flow)),
}))
const slots = computed(() => slotMap(categories.value.filter((c) => c.type === breakdownType.value)))
const rangeLabel = computed(() =>
  t('reports.rangeLabel', { from: monthLabel(months.value[0]?.month ?? endMonth.value), to: monthLabel(endMonth.value) }),
)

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
watch(useQuickAdd().savedCount, load)
</script>

<template>
  <PageHeader :title="t('reports.title')" :subtitle="t('reports.subtitle')">
    <SegmentedControl v-model="range" :options="RANGE_OPTIONS" :label="t('reports.range')" />
    <MonthSwitcher v-model="endMonth" />
  </PageHeader>

  <LoadingState v-if="loading" />
  <ErrorState v-else-if="error" :message="error" @retry="load" />

  <div v-else class="space-y-6">
    <section class="panel grid sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-line" :aria-label="t('reports.totals', { range: rangeLabel })">
      <div class="p-5">
        <p class="text-sm text-muted">{{ t('reports.incomeRange', { count: range }) }}</p>
        <p class="text-2xl font-semibold num mt-1">{{ formatIDR(totals.income) }}</p>
      </div>
      <div class="p-5">
        <p class="text-sm text-muted">{{ t('reports.expenseRange', { count: range }) }}</p>
        <p class="text-2xl font-semibold num mt-1">{{ formatIDR(totals.expense) }}</p>
      </div>
      <div class="p-5">
        <p class="text-sm text-muted">{{ t('common.netCashFlow') }}</p>
        <p class="text-2xl font-semibold num mt-1" :class="Number(totals.net) < 0 ? 'text-danger' : 'text-accent'">
          {{ formatIDR(totals.net, { sign: true }) }}
        </p>
      </div>
    </section>

    <section class="panel p-5 min-w-0" aria-labelledby="monthly-title">
      <h2 id="monthly-title" class="font-semibold">{{ t('reports.monthlyTitle') }}</h2>
      <p class="text-sm text-muted">{{ rangeLabel }}</p>
      <div class="mt-4"><CashflowChart :months="months" /></div>

      <div class="mt-6 overflow-x-auto">
        <table class="w-full text-sm">
          <caption class="sr-only">{{ t('reports.tableCaption') }}</caption>
          <thead>
            <tr class="text-left text-muted border-b border-line">
              <th scope="col" class="font-medium py-2 pr-3">{{ t('reports.month') }}</th>
              <th scope="col" class="font-medium py-2 px-3 text-right">{{ t('common.income') }}</th>
              <th scope="col" class="font-medium py-2 px-3 text-right">{{ t('common.expenses') }}</th>
              <th scope="col" class="font-medium py-2 pl-3 text-right">{{ t('reports.net') }}</th>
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
          <h2 id="breakdown-title" class="font-semibold">{{ t('reports.byCategory') }}</h2>
          <p class="text-sm text-muted">{{ monthLabel(endMonth) }}</p>
        </div>
        <SegmentedControl v-model="breakdownType" :options="TYPE_OPTIONS" :label="t('reports.categoryType')" />
      </div>
      <div class="mt-5 max-w-3xl">
        <CategoryDonut
          v-if="breakdown?.categories.length"
          :items="breakdown.categories"
          :total="breakdown.total"
          :slots="slots"
          :label="breakdownType === 'expense' ? t('dashboard.spent') : t('reports.earned')"
        />
        <EmptyState
          v-else
          :title="breakdownType === 'expense' ? t('reports.noExpenses') : t('reports.noIncome')"
          :text="t('reports.pickAnother')"
        >
          <template #icon><ChartColumn class="size-5" /></template>
        </EmptyState>
      </div>
    </section>
  </div>
</template>
