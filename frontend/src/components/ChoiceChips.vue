<script setup>
/** A row of tappable options that behaves like a radio group (arrow keys work via native buttons + Tab). */
defineProps({
  options: { type: Array, required: true }, // [{ value, label }]
  label: { type: String, required: true },
  labelId: { type: String, required: true },
  invalid: { type: Boolean, default: false },
})
const model = defineModel({ type: [String, Number], default: '' })
</script>

<template>
  <div role="radiogroup" :aria-labelledby="labelId" :aria-invalid="invalid" class="flex flex-wrap gap-2">
    <button
      v-for="option in options"
      :key="option.value"
      type="button"
      role="radio"
      :aria-checked="model === option.value"
      class="h-9 px-3.5 rounded-full border text-sm font-medium transition-colors cursor-pointer"
      :class="
        model === option.value
          ? 'bg-ink text-bg border-ink font-semibold'
          : invalid
            ? 'border-danger text-ink hover:bg-surface-2'
            : 'border-line-strong text-ink hover:bg-surface-2'
      "
      @click="model = option.value"
    >
      {{ option.label }}
    </button>
  </div>
</template>
