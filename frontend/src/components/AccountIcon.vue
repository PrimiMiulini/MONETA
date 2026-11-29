<script setup>
import { Banknote, Landmark, PiggyBank, Smartphone } from 'lucide-vue-next'

defineProps({ type: { type: String, required: true } })
const icons = { bank: Landmark, cash: Banknote, e_wallet: Smartphone, savings: PiggyBank }
</script>

<template>
  <span class="size-9 shrink-0 rounded-lg bg-surface-2 text-muted grid place-items-center">
    <component :is="icons[type] || Landmark" class="size-[18px]" />
  </span>
</template>
