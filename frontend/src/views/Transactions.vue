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
import { useToast } from '@/composables/useToast'
import { accountsApi, categoriesApi, transactionsApi } from '@/services/finance'
import { currentMonth, formatDate, formatIDR } from '@/utils/format'

const toast = useToast()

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

const TYPE_OPTIONS = [
  { value: '', label: 'All' },
  { value: 'income', label: 'Income' },
  { value: 'expense', label: 'Expenses' },
]

const filterCategories = computed(() =>
  filters.type ? categories.value.filter((c) => c.type === filters.type) : categories.value,
)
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

function openCreate() {
  editing.value = null
  formOpen.value = true
}
function openEdit(tx) {
  editing.value = tx
  formOpen.value = true
}
function onSaved() {
  toast.success(editing.value ? 'Transaction updated.' : 'Transaction added.')
  formOpen.value = false
  load()
}

async function confirmDelete() {
  deleteBusy.value = true
  try {
    await transactionsApi.remove(deleting.value.id)
    toast.success('Transaction deleted.')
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
  <PageHeader title="Transactions" subtitle="Everything you've recorded, newest first.">
    <button class="btn-primary" :disabled="!accounts.length" @click="openCreate"><Plus class="size-4" /> Add transaction</button>
  </PageHeader>

  <section class="panel p-4 mb-4 flex flex-wrap items-end gap-3" aria-label="Filters">
    <div>
      <label for="f-month" class="label text-xs text-muted">Month</label>
      <input id="f-month" v-model="filters.month" type="month" class="input w-44" />
    </div>
    <div>
      <span class="label text-xs text-muted">Type</span>
      <SegmentedControl v-model="filters.type" :options="TYPE_OPTIONS" label="Transaction type" />
    </div>
    <div class="min-w-40 flex-1 sm:flex-none">
      <label for="f-account" class="label text-xs text-muted">Account</label>
      <select id="f-account" v-model="filters.account_id" class="input">
        <option value="">All accounts</option>
        <option v-for="a in accounts" :key="a.id" :value="a.id">{{ a.account_name }}</option>
      </select>
    </div>
    <div class="min-w-44 flex-1 sm:flex-none">
      <label for="f-category" class="label text-xs text-muted">Category</label>
      <select id="f-category" v-model="filters.category_id" class="input">
        <option value="">All categories</option>
        <option v-for="c in filterCategories" :key="c.id" :value="c.id">{{ c.name }}</option>
      </select>
    </div>
    <button v-if="hasFilters" class="btn-ghost" @click="clearFilters">Clear filters</button>
  </section>

  <LoadingState v-if="loading" />
  <ErrorState v-else-if="error" :message="error" @retry="load" />

  <section v-else-if="result" class="panel">
    <EmptyState
      v-if="!result.transactions.length"
      :title="hasFilters ? 'No transactions match these filters' : 'No transactions this month'"
      :text="hasFilters ? 'Try another account, category or type.' : 'Pick another month or record something new.'"
    >
      <template #icon><ReceiptText class="size-5" /></template>
      <button v-if="hasFilters" class="btn-secondary" @click="clearFilters">Clear filters</button>
      <button v-else-if="accounts.length" class="btn-primary" @click="openCreate"><Plus class="size-4" /> Add transaction</button>
      <RouterLink v-else :to="{ name: 'accounts', query: { new: '1' } }" class="btn-primary">Add an account first</RouterLink>
    </EmptyState>

    <template v-else>
      <!-- Desktop table -->
      <table class="hidden md:table w-full text-sm">
        <thead>
          <tr class="text-left text-muted border-b border-line">
            <th scope="col" class="font-medium px-5 py-3">Date</th>
            <th scope="col" class="font-medium px-3 py-3">Description</th>
            <th scope="col" class="font-medium px-3 py-3">Category</th>
            <th scope="col" class="font-medium px-3 py-3">Account</th>
            <th scope="col" class="font-medium px-3 py-3 text-right">Amount</th>
            <th scope="col" class="px-5 py-3"><span class="sr-only">Actions</span></th>
          </tr>
        </thead>
        <tbody class="divide-y divide-line">
          <tr v-for="tx in result.transactions" :key="tx.id" class="hover:bg-surface-2/60">
            <td class="px-5 py-3 whitespace-nowrap text-muted num">{{ formatDate(tx.transaction_date) }}</td>
            <td class="px-3 py-3 max-w-64 truncate">{{ tx.description || '—' }}</td>
            <td class="px-3 py-3">
              <span class="inline-flex items-center gap-2">
                <span class="size-2 rounded-full" :class="tx.type === 'income' ? 'bg-income' : 'bg-expense'" aria-hidden="true" />
                {{ tx.category.name }}
              </span>
            </td>
            <td class="px-3 py-3 text-muted">{{ tx.account.account_name }}</td>
            <td class="px-3 py-3 text-right font-semibold num whitespace-nowrap">
              <span class="sr-only">{{ tx.type === 'income' ? 'Income' : 'Expense' }}</span>
              {{ formatIDR(tx.type === 'income' ? tx.amount : -tx.amount, { sign: true }) }}
            </td>
            <td class="px-5 py-3">
              <div class="flex justify-end -mr-2">
                <button class="icon-btn" :aria-label="`Edit transaction from ${formatDate(tx.transaction_date)}`" @click="openEdit(tx)">
                  <Pencil class="size-4" />
                </button>
                <button class="icon-btn hover:text-danger" :aria-label="`Delete transaction from ${formatDate(tx.transaction_date)}`" @click="deleting = tx">
                  <Trash2 class="size-4" />
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>

      <!-- Mobile list -->
      <ul class="md:hidden divide-y divide-line px-4">
        <TransactionRow v-for="tx in result.transactions" :key="tx.id" :transaction="tx" actions @edit="openEdit(tx)" @delete="deleting = tx" />
      </ul>

      <footer class="flex items-center justify-between gap-4 px-5 py-3 border-t border-line text-sm">
        <p class="text-muted">{{ result.pagination.total }} {{ result.pagination.total === 1 ? 'transaction' : 'transactions' }}</p>
        <div v-if="result.pagination.pages > 1" class="flex items-center gap-2">
          <button class="icon-btn disabled:opacity-30" :disabled="page <= 1" aria-label="Previous page" @click="page -= 1">
            <ChevronLeft class="size-4" />
          </button>
          <span class="num">Page {{ page }} of {{ result.pagination.pages }}</span>
          <button class="icon-btn disabled:opacity-30" :disabled="page >= result.pagination.pages" aria-label="Next page" @click="page += 1">
            <ChevronRight class="size-4" />
          </button>
        </div>
      </footer>
    </template>
  </section>

  <TransactionForm :open="formOpen" :transaction="editing" :accounts="accounts" :categories="categories" @close="formOpen = false" @saved="onSaved" />
  <ConfirmDialog
    :open="!!deleting"
    title="Delete this transaction?"
    :message="deleting ? `${formatIDR(deleting.amount)} on ${formatDate(deleting.transaction_date)} will be removed and balances recalculated. This can't be undone.` : ''"
    confirm-label="Delete transaction"
    :busy="deleteBusy"
    @cancel="deleting = null"
    @confirm="confirmDelete"
  />
</template>
