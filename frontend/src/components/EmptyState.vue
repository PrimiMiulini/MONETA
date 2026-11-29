<script setup>
defineProps({
  title: { type: String, required: true },
  text: { type: String, default: '' },
})
</script>

<template>
  <div class="flex flex-col items-center text-center py-12 px-6">
    <div class="size-11 rounded-xl bg-accent-soft text-accent grid place-items-center mb-4">
      <slot name="icon" />
    </div>
    <h3 class="font-semibold">{{ title }}</h3>
    <p v-if="text" class="text-sm text-muted mt-1 max-w-sm">{{ text }}</p>
    <div v-if="$slots.default" class="mt-5"><slot /></div>
  </div>
</template>
