/**
 * Remembers, per user and per browser, the last account/category used for income and for expenses,
 * and how often each category is used (to put favourites first). Nothing here is sent to the server.
 */
import { session } from '@/services/auth'

const key = () => `moneta-tx-memory-${session.user?.id ?? 'anon'}`

function read() {
  try {
    return JSON.parse(localStorage.getItem(key())) || {}
  } catch {
    return {}
  }
}

function write(data) {
  try {
    localStorage.setItem(key(), JSON.stringify(data))
  } catch {
    // Storage unavailable: the form simply won't remember.
  }
}

export function lastChoice(type) {
  return read().last?.[type] ?? {}
}

export function categoryUsage() {
  return read().usage ?? {}
}

export function remember({ type, account_id, category_id }) {
  const data = read()
  data.last = { ...(data.last ?? {}), [type]: { account_id, category_id } }
  data.usage = { ...(data.usage ?? {}), [category_id]: (data.usage?.[category_id] ?? 0) + 1 }
  write(data)
}
