<script setup>
defineProps({ size: { type: String, default: 'md' } })
</script>

<template>
  <span class="inline-flex items-center gap-2.5">
    <svg :class="size === 'lg' ? 'size-9' : 'size-7'" viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="8" class="fill-ink" />
      <path d="M8 22V10l8 8 8-8v12" fill="none" class="stroke-bg" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />
    </svg>
    <span class="font-extrabold tracking-[0.14em]" :class="size === 'lg' ? 'text-xl' : 'text-base'">MONETA</span>
  </span>
</template>
