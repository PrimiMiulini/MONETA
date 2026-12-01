<script setup>
import { ChevronLeft, ChevronRight, Pencil, Plus, ReceiptText, Trash2 } from 'lucide-vue-next'
import { computed, onMounted, reactive, ref, watch } from 'vue'

import ConfirmDialog from '@/components/ConfirmDialog.vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import LoadingState from '@/components/LoadingState.vue'
import PageHeader from '@/components/PageHeader.vue'
import SegmentedControl from '@/components/SegmentedControl.vue'
import TransactionForm from '@/components/TransactionForm.vue'
import TransactionRow from '@/components/TransactionRow.vue'
import { colorForSlot, slotMap, useChartColors } from '@/composables/chartColors'
import { useQuickAdd } from '@/composables/useQuickAdd'
import { useToast } from '@/composables/useToast'
import { t } from '@/i18n'
import { categoryName } from '@/i18n/categories'
import { accountsApi, categoriesApi, transactionsApi } from '@/services/finance'
import { currentMonth, formatDate, formatIDR } from '@/utils/format'

const toast = useToast()
const quick = useQuickAdd()

const filters = reactive({ month: currentMonth(), type: '', account_id: '', category_id: '' })
const page = ref(1)
const result = ref(null)
const accounts = ref([])
const categories = ref([])
const loading = ref(true)
const error = ref('')

const formOpen = ref(false)
const editing = ref(null)
const deleting = ref(null)
const deleteBusy = ref(false)

const TYPE_OPTIONS = computed(() => [
  { value: '', label: t('common.all') },
  { value: 'income', label: t('common.income') },
  { value: 'expense', label: t('common.expenses') },
])

const filterCategories = computed(() =>
  filters.type ? categories.value.filter((c) => c.type === filters.type) : categories.value,
)
const colors = useChartColors()
const expenseSlots = computed(() => slotMap(categories.value.filter((c) => c.type === 'expense')))
function dotFor(tx) {
  return tx.type === 'income' ? colors.value.income : colorForSlot(colors.value, expenseSlots.value.get(tx.category.id))
}
const hasFilters = computed(() => filters.type || filters.account_id || filters.category_id)

function params() {
  const p = { page: page.value, per_page: 20 }
  for (const [key, value] of Object.entries(filters)) if (value) p[key] = value
  return p
}

async function load() {
  error.value = ''
  loading.value = !result.value
  try {
    result.value = await transactionsApi.list(params())
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  try {
    const [a, c] = await Promise.all([accountsApi.list(), categoriesApi.list()])
    accounts.value = a.accounts
    categories.value = c.categories
  } catch (e) {
    error.value = e.message
  }
})

watch(
  filters,
  () => {
    if (filters.category_id && !filterCategories.value.some((c) => c.id === Number(filters.category_id))) {
      filters.category_id = ''
    }
    page.value = 1
    load()
  },
  { deep: true, immediate: true },
)
watch(page, load)
watch(quick.savedCount, load)

function openCreate() {
  quick.open()
}
function openEdit(tx) {
  editing.value = tx
  formOpen.value = true
}
function onSaved() {
  toast.success(t('transactions.updated'))
  formOpen.value = false
  load()
}

async function confirmDelete() {
  deleteBusy.value = true
  try {
    await transactionsApi.remove(deleting.value.id)
    toast.success(t('transactions.deleted'))
    deleting.value = null
    if (result.value.transactions.length === 1 && page.value > 1) page.value -= 1
    else load()
  } catch (e) {
    toast.error(e.message)
  } finally {
    deleteBusy.value = false
  }
}

function clearFilters() {
  Object.assign(filters, { type: '', account_id: '', category_id: '' })
}
</script>

<template>
  <PageHeader :title="t('transactions.title')" :subtitle="t('transactions.subtitle')">
    <button class="btn-primary hidden sm:inline-flex" :disabled="!accounts.length" @click="openCreate"><Plus class="size-4" /> {{ t('transactions.add') }}</button>
  </PageHeader>

  <section class="panel p-4 mb-4 flex flex-wrap items-end gap-3" :aria-label="t('transactions.filters')">
    <div>
      <label for="f-month" class="label text-xs text-muted">{{ t('transactions.month') }}</label>
      <input id="f-month" v-model="filters.month" type="month" class="input w-44" />
    </div>
    <div>
      <span class="label text-xs text-muted">{{ t('transactions.type') }}</span>
      <SegmentedControl v-model="filters.type" :options="TYPE_OPTIONS" :label="t('transactions.typeLabel')" />
    </div>
    <div class="min-w-40 flex-1 sm:flex-none">
      <label for="f-account" class="label text-xs text-muted">{{ t('transactions.account') }}</label>
      <select id="f-account" v-model="filters.account_id" class="input">
        <option value="">{{ t('transactions.allAccounts') }}</option>
        <option v-for="a in accounts" :key="a.id" :value="a.id">{{ a.account_name }}</option>
      </select>
    </div>
    <div class="min-w-44 flex-1 sm:flex-none">
      <label for="f-category" class="label text-xs text-muted">{{ t('transactions.category') }}</label>
      <select id="f-category" v-model="filters.category_id" class="input">
        <option value="">{{ t('transactions.allCategories') }}</option>
        <option v-for="c in filterCategories" :key="c.id" :value="c.id">{{ categoryName(c) }}</option>
      </select>
    </div>
    <button v-if="hasFilters" class="btn-ghost" @click="clearFilters">{{ t('transactions.clearFilters') }}</button>
  </section>

  <LoadingState v-if="loading" />
  <ErrorState v-else-if="error" :message="error" @retry="load" />

  <section v-else-if="result" class="panel">
    <EmptyState
      v-if="!result.transactions.length"
      :title="hasFilters ? t('transactions.noMatchTitle') : t('transactions.noneTitle')"
      :text="hasFilters ? t('transactions.noMatchText') : t('transactions.noneText')"
    >
      <template #icon><ReceiptText class="size-5" /></template>
      <button v-if="hasFilters" class="btn-secondary" @click="clearFilters">{{ t('transactions.clearFilters') }}</button>
      <button v-else-if="accounts.length" class="btn-primary" @click="openCreate"><Plus class="size-4" /> {{ t('transactions.add') }}</button>
      <RouterLink v-else :to="{ name: 'accounts', query: { new: '1' } }" class="btn-primary">{{ t('transactions.addAccountFirst') }}</RouterLink>
    </EmptyState>

    <template v-else>
      <!-- Desktop table -->
      <table class="hidden md:table w-full text-sm">
        <thead>
          <tr class="text-left text-muted border-b border-line">
            <th scope="col" class="font-medium px-5 py-3">{{ t('transactions.date') }}</th>
            <th scope="col" class="font-medium px-3 py-3">{{ t('transactions.description') }}</th>
            <th scope="col" class="font-medium px-3 py-3">{{ t('transactions.category') }}</th>
            <th scope="col" class="font-medium px-3 py-3">{{ t('transactions.account') }}</th>
            <th scope="col" class="font-medium px-3 py-3 text-right">{{ t('transactions.amount') }}</th>
            <th scope="col" class="px-5 py-3"><span class="sr-only">{{ t('transactions.actions') }}</span></th>
          </tr>
        </thead>
        <tbody class="divide-y divide-line">
          <tr v-for="tx in result.transactions" :key="tx.id" class="hover:bg-surface-2/60">
            <td class="px-5 py-3 whitespace-nowrap text-muted num">{{ formatDate(tx.transaction_date) }}</td>
            <td class="px-3 py-3 max-w-64 truncate">{{ tx.description || '—' }}</td>
            <td class="px-3 py-3">
              <span class="inline-flex items-center gap-2">
                <span class="size-2 rounded-full shrink-0" :style="{ background: dotFor(tx) }" aria-hidden="true" />
                {{ categoryName(tx.category) }}
              </span>
            </td>
            <td class="px-3 py-3 text-muted">{{ tx.account.account_name }}</td>
            <td class="px-3 py-3 text-right font-semibold num whitespace-nowrap">
              <span class="sr-only">{{ tx.type === 'income' ? t('common.income') : t('common.expense') }}</span>
              {{ formatIDR(tx.type === 'income' ? tx.amount : -tx.amount, { sign: true }) }}
            </td>
            <td class="px-5 py-3">
              <div class="flex justify-end -mr-2">
                <button class="icon-btn" :aria-label="t('transactions.editFrom', { date: formatDate(tx.transaction_date) })" @click="openEdit(tx)">
                  <Pencil class="size-4" />
                </button>
                <button class="icon-btn hover:text-danger" :aria-label="t('transactions.deleteFrom', { date: formatDate(tx.transaction_date) })" @click="deleting = tx">
                  <Trash2 class="size-4" />
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>

      <!-- Mobile list -->
      <ul class="md:hidden divide-y divide-line px-4">
        <TransactionRow v-for="tx in result.transactions" :key="tx.id" :transaction="tx" :dot="dotFor(tx)" actions @edit="openEdit(tx)" @delete="deleting = tx" />
      </ul>

      <footer class="flex items-center justify-between gap-4 px-5 py-3 border-t border-line text-sm">
        <p class="text-muted">{{ result.pagination.total }} {{ t('common.transaction', { count: result.pagination.total }) }}</p>
        <div v-if="result.pagination.pages > 1" class="flex items-center gap-2">
          <button class="icon-btn disabled:opacity-30" :disabled="page <= 1" :aria-label="t('transactions.previousPage')" @click="page -= 1">
            <ChevronLeft class="size-4" />
          </button>
          <span class="num">{{ t('transactions.page', { page, pages: result.pagination.pages }) }}</span>
          <button class="icon-btn disabled:opacity-30" :disabled="page >= result.pagination.pages" :aria-label="t('transactions.nextPage')" @click="page += 1">
            <ChevronRight class="size-4" />
          </button>
        </div>
      </footer>
    </template>
  </section>

  <TransactionForm :open="formOpen" :transaction="editing" :accounts="accounts" :categories="categories" @close="formOpen = false" @saved="onSaved" />
  <ConfirmDialog
    :open="!!deleting"
    :title="t('transactions.deleteTitle')"
    :message="deleting ? t('transactions.deleteMessage', { amount: formatIDR(deleting.amount), date: formatDate(deleting.transaction_date) }) : ''"
    :confirm-label="t('transactions.deleteConfirm')"
    :busy="deleteBusy"
    @cancel="deleting = null"
    @confirm="confirmDelete"
  />
</template>
