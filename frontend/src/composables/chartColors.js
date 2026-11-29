/**
 * Chart colors. Validated with the dataviz palette checker against MONETA's surfaces
 * (light #ffffff, dark #131e33): lightness band, chroma, colorblind separation, contrast.
 *
 * - Income vs expense: emerald vs violet. Red/green was rejected: it fails deuteranopia checks.
 * - Categories / accounts: fixed 8-slot order. Color follows the entity (stable slot), never its rank.
 *   Anything past slot 8 is folded into neutral "Other".
 */
import { computed } from 'vue'

import { useTheme } from './useTheme'

const PALETTE = {
  light: {
    income: '#0e9f6e',
    expense: '#6a4ce2',
    categorical: ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'],
    other: '#9aa5b5',
    grid: '#e8ecf1',
    axis: '#5a677b',
    surface: '#ffffff',
    tooltipBg: '#111a2b',
    tooltipText: '#ffffff',
  },
  dark: {
    income: '#2fb27f',
    expense: '#9887ef',
    categorical: ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'],
    other: '#5f6e86',
    grid: '#1f2d47',
    axis: '#95a3b9',
    surface: '#131e33',
    tooltipBg: '#e7ecf3',
    tooltipText: '#0d1524',
  },
}

export function useChartColors() {
  const { isDark } = useTheme()
  return computed(() => PALETTE[isDark.value ? 'dark' : 'light'])
}

/** Stable slot per entity: position in the id-sorted list. */
export function slotMap(items) {
  const ids = [...new Set(items.map((item) => item.id))].sort((a, b) => a - b)
  return new Map(ids.map((id, index) => [id, index]))
}

export function colorForSlot(colors, slot) {
  return slot != null && slot < colors.categorical.length ? colors.categorical[slot] : colors.other
}
