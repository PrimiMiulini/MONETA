<script setup>
import { computed } from 'vue'

import { colorForSlot, slotMap, useChartColors } from '@/composables/chartColors'
import { t } from '@/i18n'
import { formatIDR } from '@/utils/format'

const props = defineProps({
  accounts: { type: Array, required: true }, // with current_balance
  total: { type: String, required: true },
})

const colors = useChartColors()
const slots = computed(() => slotMap(props.accounts))

// The bar shows how the money is split across accounts. Negative balances can't be a share, so they're left out of the bar.
const rows = computed(() => {
  const positiveTotal = props.accounts.reduce((sum, a) => sum + Math.max(Number(a.current_balance), 0), 0)
  return props.accounts.map((account) => ({
    ...account,
    color: colorForSlot(colors.value, slots.value.get(account.id)),
    share: positiveTotal > 0 ? (Math.max(Number(account.current_balance), 0) / positiveTotal) * 100 : 0,
  }))
})
</script>

<template>
  <section class="panel p-6 sm:p-8" aria-labelledby="liquid-title">
    <p id="liquid-title" class="text-sm text-muted">{{ t('dashboard.liquid') }}</p>
    <p class="mt-1 text-4xl sm:text-5xl font-extrabold tracking-tight num">{{ formatIDR(total) }}</p>
    <p class="text-sm text-muted mt-1">
      {{ t('dashboard.across', { count: accounts.length, accounts: t('common.account', { count: accounts.length }) }) }}
    </p>

    <div class="mt-6 flex h-3 w-full gap-0.5 overflow-hidden rounded-full bg-surface-2" role="img" :aria-label="t('dashboard.shareLabel')">
      <span
        v-for="row in rows.filter((r) => r.share > 0)"
        :key="row.id"
        class="h-full first:rounded-l-full last:rounded-r-full"
        :style="{ width: `${row.share}%`, background: row.color }"
        :title="`${row.account_name}: ${row.share.toFixed(1)}%`"
      />
    </div>

    <ul class="mt-5 grid gap-x-8 gap-y-3 sm:grid-cols-2">
      <li v-for="row in rows" :key="row.id" class="flex items-center gap-3 min-w-0">
        <span class="size-2.5 rounded-sm shrink-0" :style="{ background: row.color }" aria-hidden="true" />
        <span class="min-w-0 flex-1">
          <span class="block text-sm font-medium truncate">{{ row.account_name }}</span>
          <span class="block text-xs text-muted">{{ t(`accountTypes.${row.account_type}`) }}</span>
        </span>
        <span class="text-sm font-semibold num" :class="{ 'text-danger': Number(row.current_balance) < 0 }">
          {{ formatIDR(row.current_balance) }}
        </span>
      </li>
    </ul>
  </section>
</template>
