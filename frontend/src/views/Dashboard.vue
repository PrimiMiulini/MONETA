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
import TransactionForm from '@/components/TransactionForm.vue'
import TransactionRow from '@/components/TransactionRow.vue'
import { slotMap } from '@/composables/chartColors'
import { useToast } from '@/composables/useToast'
import { t } from '@/i18n'
import { session } from '@/services/auth'
import { categoriesApi, dashboardApi, transactionsApi } from '@/services/finance'
import { currentMonth, formatIDR, monthLabel } from '@/utils/format'

const toast = useToast()
const month = ref(currentMonth())
const loading = ref(true)
const error = ref('')
const summary = ref(null)
const breakdown = ref(null)
const trend = ref([])
const recent = ref([])
const categories = ref([])
const formOpen = ref(false)

const expenseSlots = computed(() => slotMap(categories.value.filter((c) => c.type === 'expense')))
const firstName = computed(() => session.user?.name?.split(' ')[0] ?? '')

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

function onSaved() {
  formOpen.value = false
  toast.success(t('dashboard.added'))
  load()
}
</script>

<template>
  <PageHeader :title="firstName ? t('dashboard.greeting', { name: firstName }) : t('nav.dashboard')" :subtitle="t('dashboard.subtitle')">
    <MonthSwitcher v-model="month" />
    <button v-if="summary?.accounts.length" class="btn-primary" @click="formOpen = true">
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
      <div class="p-5">
        <p class="text-sm text-muted flex items-center gap-2"><span class="size-2 rounded-full bg-income" />{{ t('dashboard.incomeIn', { month: monthLabel(month) }) }}</p>
        <p class="text-2xl font-bold num mt-1">{{ formatIDR(summary.income) }}</p>
      </div>
      <div class="p-5">
        <p class="text-sm text-muted flex items-center gap-2"><span class="size-2 rounded-full bg-expense" />{{ t('common.expenses') }}</p>
        <p class="text-2xl font-bold num mt-1">{{ formatIDR(summary.expense) }}</p>
      </div>
      <div class="p-5">
        <p class="text-sm text-muted">{{ t('common.netCashFlow') }}</p>
        <p class="text-2xl font-bold num mt-1" :class="Number(summary.net_cash_flow) < 0 ? 'text-danger' : 'text-accent'">
          {{ formatIDR(summary.net_cash_flow, { sign: true }) }}
        </p>
      </div>
    </section>

    <div class="grid lg:grid-cols-5 gap-6">
      <section class="panel p-5 lg:col-span-3 min-w-0" aria-labelledby="trend-title">
        <h2 id="trend-title" class="font-semibold">{{ t('dashboard.trendTitle') }}</h2>
        <p class="text-sm text-muted">{{ t('dashboard.trendSubtitle', { month: monthLabel(month) }) }}</p>
        <div class="mt-4"><CashflowChart :months="trend" height="h-64 lg:h-[23rem]" /></div>
      </section>

      <section class="panel p-5 lg:col-span-2 min-w-0" aria-labelledby="spend-title">
        <h2 id="spend-title" class="font-semibold">{{ t('dashboard.spendTitle') }}</h2>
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
        <h2 id="recent-title" class="font-semibold">{{ t('dashboard.latest', { month: monthLabel(month) }) }}</h2>
        <RouterLink :to="{ name: 'transactions' }" class="text-sm font-semibold text-accent hover:underline">{{ t('dashboard.allTransactions') }}</RouterLink>
      </div>
      <ul v-if="recent.length" class="divide-y divide-line mt-2">
        <TransactionRow v-for="tx in recent" :key="tx.id" :transaction="tx" />
      </ul>
      <EmptyState v-else :title="t('dashboard.nothingTitle')" :text="t('dashboard.nothingText')">
        <template #icon><ReceiptText class="size-5" /></template>
        <button class="btn-primary" @click="formOpen = true"><Plus class="size-4" /> {{ t('dashboard.addTransaction') }}</button>
      </EmptyState>
    </section>
  </div>

  <TransactionForm
    :open="formOpen"
    :accounts="summary?.accounts ?? []"
    :categories="categories"
    @close="formOpen = false"
    @saved="onSaved"
  />
</template>
