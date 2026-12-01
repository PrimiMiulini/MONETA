<script setup>
import { Pencil, Plus, Trash2, Wallet } from 'lucide-vue-next'
import { computed, onMounted, ref, watch } from 'vue'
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
import { useQuickAdd } from '@/composables/useQuickAdd'
import { t } from '@/i18n'
import { formatIDR, sumMoney } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const { savedCount } = useQuickAdd()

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

watch(savedCount, load)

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
  toast.success(editing.value ? t('accounts.updated') : t('accounts.added', { name: account.account_name }))
  formOpen.value = false
  load()
}

async function confirmDelete() {
  deleteBusy.value = true
  try {
    await accountsApi.remove(deleting.value.id)
    toast.success(t('accounts.deleted', { name: deleting.value.account_name }))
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
  <PageHeader :title="t('accounts.title')" :subtitle="t('accounts.subtitle')">
    <button class="btn-primary" @click="openCreate"><Plus class="size-4" /> {{ t('accounts.add') }}</button>
  </PageHeader>

  <LoadingState v-if="loading" />
  <ErrorState v-else-if="error" :message="error" @retry="load" />

  <div v-else-if="!accounts.length" class="panel">
    <EmptyState :title="t('accounts.emptyTitle')" :text="t('accounts.emptyText')">
      <template #icon><Wallet class="size-5" /></template>
      <button class="btn-primary" @click="openCreate"><Plus class="size-4" /> {{ t('accounts.add') }}</button>
    </EmptyState>
  </div>

  <section v-else class="panel">
    <div class="flex items-baseline justify-between px-5 py-4 border-b border-line">
      <p class="text-sm text-muted">{{ t('accounts.total') }}</p>
      <p class="text-xl font-semibold num">{{ formatIDR(total) }}</p>
    </div>
    <ul class="divide-y divide-line">
      <li v-for="account in accounts" :key="account.id" class="flex items-center gap-4 px-5 py-4">
        <AccountIcon :type="account.account_type" />
        <div class="min-w-0 flex-1">
          <p class="font-semibold truncate">{{ account.account_name }}</p>
          <p class="text-xs text-muted">
            {{ t(`accountTypes.${account.account_type}`) }}. {{ t('accounts.opening') }} <span class="num">{{ formatIDR(account.opening_balance) }}</span>
          </p>
        </div>
        <p class="font-semibold num text-right" :class="{ 'text-danger': Number(account.current_balance) < 0 }">
          {{ formatIDR(account.current_balance) }}
        </p>
        <div class="flex -mr-2">
          <button class="icon-btn" :aria-label="t('transactions.editItem', { name: account.account_name })" @click="openEdit(account)"><Pencil class="size-4" /></button>
          <button class="icon-btn hover:text-danger" :aria-label="t('transactions.deleteItem', { name: account.account_name })" @click="deleting = account">
            <Trash2 class="size-4" />
          </button>
        </div>
      </li>
    </ul>
  </section>

  <AccountForm :open="formOpen" :account="editing" @close="formOpen = false" @saved="onSaved" />
  <ConfirmDialog
    :open="!!deleting"
    :title="deleting ? t('accounts.deleteTitle', { name: deleting.account_name }) : ''"
    :message="t('accounts.deleteMessage')"
    :confirm-label="t('accounts.deleteConfirm')"
    :busy="deleteBusy"
    @cancel="deleting = null"
    @confirm="confirmDelete"
  />
</template>
