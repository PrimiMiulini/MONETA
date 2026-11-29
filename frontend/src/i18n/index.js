/**
 * Minimal i18n: English + Bahasa Indonesia, no extra dependency.
 * t('key.path', { name: 'x', count: 2 }) — {name} is interpolated; an array value is [one, other] by count.
 * The choice is saved per browser; the first visit follows the browser language.
 */
import { ref, watchEffect } from 'vue'

import en from './en'
import id from './id'

const messages = { en, id }
const STORAGE_KEY = 'moneta-locale'

export const LOCALES = [
  { value: 'en', label: 'English' },
  { value: 'id', label: 'Bahasa Indonesia' },
]

function initialLocale() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved in messages) return saved
  } catch {
    // Storage unavailable: fall through to the browser language.
  }
  return navigator.language?.toLowerCase().startsWith('id') ? 'id' : 'en'
}

export const locale = ref(initialLocale())

watchEffect(() => {
  document.documentElement.lang = locale.value
})

function lookup(source, key) {
  return key.split('.').reduce((node, part) => (node == null ? undefined : node[part]), source)
}

export function t(key, params = {}) {
  let message = lookup(messages[locale.value], key) ?? lookup(messages.en, key) ?? key
  if (Array.isArray(message)) message = message[params.count === 1 ? 0 : 1]
  return String(message).replace(/\{(\w+)\}/g, (match, name) => (name in params ? params[name] : match))
}

export function setLocale(value) {
  if (!(value in messages)) return
  locale.value = value
  try {
    localStorage.setItem(STORAGE_KEY, value)
  } catch {
    // Not saved; still applies for this visit.
  }
}
