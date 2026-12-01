/**
 * Chart colors for the graphite theme (card surfaces: light #ffffff, dark #141415).
 *
 * - Income vs expense: ink vs gray, separated by lightness (checked: ΔE 37-48 incl. colorblind
 *   simulation, both >= 3:1 against the surface). Legends, tooltips and tables always name them.
 * - Accounts and budget pots are drawn in neutral steps (largest balance in full ink): the category breakdown is
 *   the only place on a screen that carries hue, so one hue always means one category.
 * - Categories keep a validated 8-hue palette: 6-8 slices can't be told apart in gray.
 *   Fixed slot order; color follows the entity, never its rank. Past slot 8 folds into "Other".
 */
import { computed } from 'vue'

import { useTheme } from './useTheme'

const PALETTE = {
  light: {
    income: '#141415',
    expense: '#77777e',
    steps: ['#141415', '#45454b', '#6e6e75', '#94949b', '#b6b6bc', '#cfcfd4'],
    categorical: ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'],
    other: '#b4b4ba',
    grid: '#ececee',
    axis: '#5c5c63',
    surface: '#ffffff',
    tooltipBg: '#141415',
    tooltipText: '#ffffff',
  },
  dark: {
    income: '#ececed',
    expense: '#77777e',
    steps: ['#ececed', '#b8b8be', '#8a8a91', '#66666c', '#4a4a4f', '#36363a'],
    categorical: ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'],
    other: '#46464b',
    grid: '#262629',
    axis: '#909097',
    surface: '#141415',
    tooltipBg: '#ececed',
    tooltipText: '#141415',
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

/** Neutral step for things that aren't categories (accounts, budget pots): first is full ink. */
export function colorForStep(colors, index) {
  return colors.steps[Math.min(index, colors.steps.length - 1)]
}

export function colorForSlot(colors, slot) {
  return slot != null && slot < colors.categorical.length ? colors.categorical[slot] : colors.other
}
