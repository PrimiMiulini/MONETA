/**
 * One "add transaction" form for the whole app: opened by the floating button, the sidebar button
 * or the N key. Pages watch `savedCount` to reload their data after something is added.
 */
import { reactive, ref } from 'vue'

import { accountsApi, categoriesApi } from '@/services/finance'

import { useToast } from './useToast'

const state = reactive({ open: false, loading: false, accounts: [], categories: [] })
const savedCount = ref(0)

async function open() {
  if (state.open || state.loading) return
  state.loading = true
  try {
    // Fresh lists every time, so new accounts/categories show up and balances stay current.
    const [a, c] = await Promise.all([accountsApi.list(), categoriesApi.list()])
    state.accounts = a.accounts
    state.categories = c.categories
    state.open = true
  } catch (error) {
    useToast().error(error.message)
  } finally {
    state.loading = false
  }
}

export function useQuickAdd() {
  return {
    state,
    savedCount,
    open,
    close: () => (state.open = false),
    notifySaved: () => savedCount.value++,
  }
}
