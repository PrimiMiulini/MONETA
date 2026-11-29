<script setup>
defineProps({
  options: { type: Array, required: true }, // [{ value, label }]
  label: { type: String, required: true },
})
const model = defineModel({ type: [String, Number, null], default: null })
</script>

<template>
  <div role="radiogroup" :aria-label="label" class="inline-flex p-1 rounded-lg bg-surface-2 border border-line">
    <button
      v-for="option in options"
      :key="String(option.value)"
      type="button"
      role="radio"
      :aria-checked="model === option.value"
      class="h-8 px-3 rounded-md text-sm font-medium transition-colors cursor-pointer"
      :class="model === option.value ? 'bg-surface text-ink shadow-sm' : 'text-muted hover:text-ink'"
      @click="model = option.value"
    >
      {{ option.label }}
    </button>
  </div>
</template>
