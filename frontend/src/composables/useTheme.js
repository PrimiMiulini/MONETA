/** Light / dark / system theme, persisted in localStorage. Shared by the whole app. */
import { computed, ref, watchEffect } from 'vue'

const STORAGE_KEY = 'moneta-theme'
const media = window.matchMedia('(prefers-color-scheme: dark)')

function readPreference() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    return ['light', 'dark', 'system'].includes(saved) ? saved : 'system'
  } catch {
    return 'system'
  }
}

const preference = ref(readPreference())
const systemDark = ref(media.matches)
media.addEventListener('change', (event) => {
  systemDark.value = event.matches
})

const isDark = computed(() => preference.value === 'dark' || (preference.value === 'system' && systemDark.value))

watchEffect(() => {
  document.documentElement.classList.toggle('dark', isDark.value)
})

function setTheme(value) {
  preference.value = value
  try {
    localStorage.setItem(STORAGE_KEY, value)
  } catch {
    // Storage can be unavailable (private mode); the theme still applies for this visit.
  }
}

export function useTheme() {
  return {
    preference,
    isDark,
    setTheme,
    toggle: () => setTheme(isDark.value ? 'light' : 'dark'),
  }
}
