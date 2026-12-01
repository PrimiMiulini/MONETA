<script setup>
import { Pencil, Trash2 } from 'lucide-vue-next'
import { computed } from 'vue'

import { t } from '@/i18n'
import { categoryName } from '@/i18n/categories'
import { formatDay, formatIDR } from '@/utils/format'

const props = defineProps({
  transaction: { type: Object, required: true },
  actions: { type: Boolean, default: false },
  dot: { type: String, default: '' }, // the category's chart color
})
const emit = defineEmits(['edit', 'delete'])

const category = computed(() => categoryName(props.transaction.category))
const title = computed(() => props.transaction.description || category.value)
// Without a description the title already names the category, so the meta line doesn't repeat it.
const meta = computed(() =>
  [props.transaction.description ? category.value : '', props.transaction.account.account_name, formatDay(props.transaction.transaction_date)]
    .filter(Boolean)
    .join(', '),
)
</script>

<template>
  <li class="flex items-center gap-3 py-3">
    <span class="w-4 shrink-0 grid place-items-center" aria-hidden="true">
      <span
        class="size-2 rounded-full"
        :class="{ 'bg-income': !dot && transaction.type === 'income', 'bg-expense': !dot && transaction.type !== 'income' }"
        :style="dot ? { background: dot } : null"
      />
    </span>
    <div class="min-w-0 flex-1">
      <p class="text-sm font-medium truncate">{{ title }}</p>
      <p class="text-xs text-muted truncate">{{ meta }}</p>
    </div>
    <p class="text-sm font-medium num text-right whitespace-nowrap">
      <span class="sr-only">{{ transaction.type === 'income' ? t('common.income') : t('common.expense') }}</span>
      {{ formatIDR(transaction.type === 'income' ? transaction.amount : -transaction.amount, { sign: true }) }}
    </p>
    <div v-if="actions" class="flex -mr-2">
      <button class="icon-btn" :aria-label="t('transactions.editItem', { name: title })" @click="emit('edit')">
        <Pencil class="size-4" />
      </button>
      <button class="icon-btn hover:text-danger" :aria-label="t('transactions.deleteItem', { name: title })" @click="emit('delete')">
        <Trash2 class="size-4" />
      </button>
    </div>
  </li>
</template>
