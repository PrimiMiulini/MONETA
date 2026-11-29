/**
 * Chart colors for the black & white theme (surfaces: light #ffffff, dark #000000).
 *
 * - Income vs expense: ink vs gray, separated by lightness (checked: ΔE 37-48 incl. colorblind
 *   simulation, both >= 3:1 against the surface). Legends, tooltips and tables always name them.
 * - Categories / accounts keep a validated 8-hue palette: 6-8 slices can't be told apart in gray.
 *   Fixed slot order; color follows the entity, never its rank. Past slot 8 folds into "Other".
 */
import { computed } from 'vue'

import { useTheme } from './useTheme'

const PALETTE = {
  light: {
    income: '#0f1419',
    expense: '#71767b',
    categorical: ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'],
    other: '#aab8c2',
    grid: '#eff3f4',
    axis: '#536471',
    surface: '#ffffff',
    tooltipBg: '#0f1419',
    tooltipText: '#ffffff',
  },
  dark: {
    income: '#e7e9ea',
    expense: '#71767b',
    categorical: ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'],
    other: '#3e4144',
    grid: '#2f3336',
    axis: '#71767b',
    surface: '#000000',
    tooltipBg: '#e7e9ea',
    tooltipText: '#0f1419',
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
