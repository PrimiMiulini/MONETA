<script setup>
import { Pencil, Plus, Trash2, Wallet } from 'lucide-vue-next'
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AccountForm from '@/components/AccountForm.vue'
import AccountIcon from '@/components/AccountIcon.vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import LoadingState from '@/components/LoadingState.vue'
import PageHeader from '@/components/PageHeader.vue'
import { useToast } from '@/composables/useToast'
import { accountsApi } from '@/services/finance'
import { ACCOUNT_TYPE_LABELS, formatIDR, sumMoney } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const toast = useToast()

const accounts = ref([])
const loading = ref(true)
const error = ref('')
const formOpen = ref(false)
const editing = ref(null)
const deleting = ref(null)
const deleteBusy = ref(false)

const total = computed(() => sumMoney(accounts.value.map((a) => a.current_balance)))

async function load() {
  error.value = ''
  try {
    accounts.value = (await accountsApi.list()).accounts
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  await load()
  if (route.query.new) {
    openCreate()
    router.replace({ query: {} })
  }
})

function openCreate() {
  editing.value = null
  formOpen.value = true
}
function openEdit(account) {
  editing.value = account
  formOpen.value = true
}
function onSaved(account) {
  toast.success(editing.value ? 'Account updated.' : `${account.account_name} added.`)
  formOpen.value = false
  load()
}

async function confirmDelete() {
  deleteBusy.value = true
  try {
    await accountsApi.remove(deleting.value.id)
    toast.success(`${deleting.value.account_name} deleted.`)
    deleting.value = null
    load()
  } catch (e) {
    toast.error(e.message)
    deleting.value = null
  } finally {
    deleteBusy.value = false
  }
}
</script>

<template>
  <PageHeader title="Accounts" subtitle="Balances update automatically from your transactions.">
    <button class="btn-primary" @click="openCreate"><Plus class="size-4" /> Add account</button>
  </PageHeader>

  <LoadingState v-if="loading" />
  <ErrorState v-else-if="error" :message="error" @retry="load" />

  <div v-else-if="!accounts.length" class="panel">
    <EmptyState title="No accounts yet" text="Add a bank account, your cash wallet, an e-wallet or a savings account to start tracking.">
      <template #icon><Wallet class="size-5" /></template>
      <button class="btn-primary" @click="openCreate"><Plus class="size-4" /> Add account</button>
    </EmptyState>
  </div>

  <section v-else class="panel">
    <div class="flex items-baseline justify-between px-5 py-4 border-b border-line">
      <p class="text-sm text-muted">Total liquid assets</p>
      <p class="text-xl font-bold num">{{ formatIDR(total) }}</p>
    </div>
    <ul class="divide-y divide-line">
      <li v-for="account in accounts" :key="account.id" class="flex items-center gap-4 px-5 py-4">
        <AccountIcon :type="account.account_type" />
        <div class="min-w-0 flex-1">
          <p class="font-semibold truncate">{{ account.account_name }}</p>
          <p class="text-xs text-muted">
            {{ ACCOUNT_TYPE_LABELS[account.account_type] }}. Opening balance <span class="num">{{ formatIDR(account.opening_balance) }}</span>
          </p>
        </div>
        <p class="font-bold num text-right" :class="{ 'text-danger': Number(account.current_balance) < 0 }">
          {{ formatIDR(account.current_balance) }}
        </p>
        <div class="flex -mr-2">
          <button class="icon-btn" :aria-label="`Edit ${account.account_name}`" @click="openEdit(account)"><Pencil class="size-4" /></button>
          <button class="icon-btn hover:text-danger" :aria-label="`Delete ${account.account_name}`" @click="deleting = account">
            <Trash2 class="size-4" />
          </button>
        </div>
      </li>
    </ul>
  </section>

  <AccountForm :open="formOpen" :account="editing" @close="formOpen = false" @saved="onSaved" />
  <ConfirmDialog
    :open="!!deleting"
    :title="deleting ? `Delete ${deleting.account_name}?` : ''"
    message="Accounts that still have transactions can't be deleted. Remove or edit those transactions first."
    confirm-label="Delete account"
    :busy="deleteBusy"
    @cancel="deleting = null"
    @confirm="confirmDelete"
  />
</template>
