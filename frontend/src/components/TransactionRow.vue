<script setup>
import { ArrowDownLeft, ArrowUpRight, Pencil, Trash2 } from 'lucide-vue-next'

import { t } from '@/i18n'
import { categoryName } from '@/i18n/categories'
import { formatDay, formatIDR } from '@/utils/format'

defineProps({
  transaction: { type: Object, required: true },
  actions: { type: Boolean, default: false },
})
const emit = defineEmits(['edit', 'delete'])
</script>

<template>
  <li class="flex items-center gap-3 py-3">
    <span
      class="size-9 shrink-0 rounded-lg grid place-items-center"
      :class="transaction.type === 'income' ? 'bg-income/12 text-income' : 'bg-expense/12 text-expense'"
    >
      <ArrowDownLeft v-if="transaction.type === 'income'" class="size-[18px]" aria-hidden="true" />
      <ArrowUpRight v-else class="size-[18px]" aria-hidden="true" />
    </span>
    <div class="min-w-0 flex-1">
      <p class="text-sm font-medium truncate">{{ transaction.description || categoryName(transaction.category) }}</p>
      <p class="text-xs text-muted truncate">
        {{ categoryName(transaction.category) }}, {{ transaction.account.account_name }}, {{ formatDay(transaction.transaction_date) }}
      </p>
    </div>
    <p class="text-sm font-semibold num text-right whitespace-nowrap">
      <span class="sr-only">{{ transaction.type === 'income' ? t('common.income') : t('common.expense') }}</span>
      {{ formatIDR(transaction.type === 'income' ? transaction.amount : -transaction.amount, { sign: true }) }}
    </p>
    <div v-if="actions" class="flex -mr-2">
      <button class="icon-btn" :aria-label="t('transactions.editItem', { name: transaction.description || categoryName(transaction.category) })" @click="emit('edit')">
        <Pencil class="size-4" />
      </button>
      <button class="icon-btn hover:text-danger" :aria-label="t('transactions.deleteItem', { name: transaction.description || categoryName(transaction.category) })" @click="emit('delete')">
        <Trash2 class="size-4" />
      </button>
    </div>
  </li>
</template>
