<script setup>
import { ChartColumn, Plus, ReceiptText, Wallet } from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'

import CashflowChart from '@/components/charts/CashflowChart.vue'
import CategoryDonut from '@/components/charts/CategoryDonut.vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import LiquidAssetsHero from '@/components/LiquidAssetsHero.vue'
import LoadingState from '@/components/LoadingState.vue'
import MonthSwitcher from '@/components/MonthSwitcher.vue'
import PageHeader from '@/components/PageHeader.vue'
import TransactionRow from '@/components/TransactionRow.vue'
import { colorForSlot, slotMap, useChartColors } from '@/composables/chartColors'
import { useQuickAdd } from '@/composables/useQuickAdd'
import { t } from '@/i18n'
import { categoriesApi, dashboardApi, transactionsApi } from '@/services/finance'
import { currentMonth, formatIDR, monthLabel } from '@/utils/format'

const quick = useQuickAdd()
const month = ref(currentMonth())
const loading = ref(true)
const error = ref('')
const summary = ref(null)
const breakdown = ref(null)
const trend = ref([])
const recent = ref([])
const categories = ref([])

const colors = useChartColors()
const expenseSlots = computed(() => slotMap(categories.value.filter((c) => c.type === 'expense')))

// The category dot: the same hue marks a category in "Where it went" and in the latest list.
function dotFor(tx) {
  return tx.type === 'income' ? colors.value.income : colorForSlot(colors.value, expenseSlots.value.get(tx.category.id))
}

// Compare with the month before, taken from the six-month trend that ends at this month.
const previous = computed(() => (trend.value.length > 1 ? trend.value[trend.value.length - 2] : null))
function percentChange(key) {
  const before = Number(previous.value?.[key] ?? 0)
  if (!before) return ''
  const pct = Math.round(((Number(summary.value[key]) - before) / before) * 100)
  return t('dashboard.vsLastMonth', { change: `${pct > 0 ? '+' : pct < 0 ? '−' : ''}${Math.abs(pct)}%` })
}
const stats = computed(() => {
  if (!summary.value) return []
  const net = Number(summary.value.net_cash_flow)
  return [
    { key: 'income', label: t('common.income'), value: formatIDR(summary.value.income), change: percentChange('income') },
    { key: 'expense', label: t('common.expenses'), value: formatIDR(summary.value.expense), change: percentChange('expense') },
    {
      key: 'net',
      label: t('common.netCashFlow'),
      value: formatIDR(net, { sign: true }),
      negative: net < 0,
      change: previous.value
        ? t('dashboard.vsLastMonth', { change: formatIDR(net - Number(previous.value.net_cash_flow), { sign: true }) })
        : '',
    },
  ]
})

async function load() {
  loading.value = !summary.value
  error.value = ''
  try {
    const params = { month: month.value }
    const [s, b, m, t, c] = await Promise.all([
      dashboardApi.summary(params),
      dashboardApi.categories({ ...params, type: 'expense' }),
      dashboardApi.monthly({ months: 6, end_month: month.value }),
      transactionsApi.list({ ...params, per_page: 6 }),
      categoriesApi.list(),
    ])
    summary.value = s
    breakdown.value = b
    trend.value = m.months
    recent.value = t.transactions
    categories.value = c.categories
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

watch(month, load, { immediate: true })
watch(quick.savedCount, load)
</script>

<template>
  <PageHeader :title="monthLabel(month)">
    <MonthSwitcher v-model="month" />
    <button v-if="summary?.accounts.length" class="btn-primary hidden sm:inline-flex" @click="quick.open()">
      <Plus class="size-4" /> {{ t('dashboard.addTransaction') }}
    </button>
  </PageHeader>

  <LoadingState v-if="loading" />
  <ErrorState v-else-if="error && !summary" :message="error" @retry="load" />

  <div v-else-if="summary && !summary.accounts.length" class="panel">
    <EmptyState
      :title="t('dashboard.emptyTitle')"
      :text="t('dashboard.emptyText')"
    >
      <template #icon><Wallet class="size-5" /></template>
      <RouterLink :to="{ name: 'accounts', query: { new: '1' } }" class="btn-primary"><Plus class="size-4" /> {{ t('dashboard.addAccount') }}</RouterLink>
    </EmptyState>
  </div>

  <div v-else-if="summary" class="space-y-6">
    <ErrorState v-if="error" :message="error" @retry="load" />

    <LiquidAssetsHero :accounts="summary.accounts" :total="summary.total_liquid_assets" />

    <section class="panel grid sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-line" :aria-label="t('dashboard.cashFlowIn', { month: monthLabel(month) })">
      <div v-for="stat in stats" :key="stat.key" class="p-5">
        <p class="text-sm text-muted">{{ stat.label }}</p>
        <p class="text-2xl font-medium num mt-1" :class="{ 'text-danger': stat.negative }">{{ stat.value }}</p>
        <p v-if="stat.change" class="text-xs text-muted num mt-1">{{ stat.change }}</p>
      </div>
    </section>

    <div class="grid lg:grid-cols-5 gap-6">
      <section class="panel p-5 lg:col-span-3 min-w-0" aria-labelledby="trend-title">
        <h2 id="trend-title" class="font-medium">{{ t('dashboard.trendTitle') }}</h2>
        <p class="text-sm text-muted">{{ t('dashboard.trendSubtitle', { month: monthLabel(month) }) }}</p>
        <div class="mt-4"><CashflowChart :months="trend" height="h-64 lg:h-[23rem]" /></div>
      </section>

      <section class="panel p-5 lg:col-span-2 min-w-0" aria-labelledby="spend-title">
        <h2 id="spend-title" class="font-medium">{{ t('dashboard.spendTitle') }}</h2>
        <p class="text-sm text-muted">{{ t('dashboard.spendSubtitle', { month: monthLabel(month) }) }}</p>
        <div class="mt-5">
          <CategoryDonut
            v-if="breakdown.categories.length"
            :items="breakdown.categories"
            :total="breakdown.total"
            :slots="expenseSlots"
            :label="t('dashboard.spent')"
            stacked
          />
          <EmptyState v-else :title="t('dashboard.noExpensesTitle')" :text="t('dashboard.noExpensesText')">
            <template #icon><ChartColumn class="size-5" /></template>
          </EmptyState>
        </div>
      </section>
    </div>

    <section class="panel p-5" aria-labelledby="recent-title">
      <div class="flex items-center justify-between">
        <h2 id="recent-title" class="font-medium">{{ t('dashboard.latest', { month: monthLabel(month) }) }}</h2>
        <RouterLink :to="{ name: 'transactions' }" class="text-sm text-muted hover:text-ink transition-colors">{{ t('dashboard.allTransactions') }}</RouterLink>
      </div>
      <ul v-if="recent.length" class="divide-y divide-line mt-2">
        <TransactionRow v-for="tx in recent" :key="tx.id" :transaction="tx" :dot="dotFor(tx)" />
      </ul>
      <EmptyState v-else :title="t('dashboard.nothingTitle')" :text="t('dashboard.nothingText')">
        <template #icon><ReceiptText class="size-5" /></template>
        <button class="btn-primary" @click="quick.open()"><Plus class="size-4" /> {{ t('dashboard.addTransaction') }}</button>
      </EmptyState>
    </section>
  </div>

</template>
