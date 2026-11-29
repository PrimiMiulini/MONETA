<script setup>
defineProps({
  label: { type: String, required: true },
  for: { type: String, required: true },
  error: { type: String, default: '' },
  hint: { type: String, default: '' },
})
</script>

<template>
  <div>
    <label :for="$props.for" class="label">{{ label }}</label>
    <slot />
    <p v-if="error" :id="`${$props.for}-error`" class="text-xs text-danger mt-1.5">{{ error }}</p>
    <p v-else-if="hint" class="text-xs text-muted mt-1.5">{{ hint }}</p>
  </div>
</template>
