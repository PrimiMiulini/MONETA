<script setup>
import { computed } from 'vue'

import { formatIDR, parseAmountInput } from '@/utils/format'

defineProps({
  id: { type: String, required: true },
  invalid: { type: Boolean, default: false },
  autofocus: { type: Boolean, default: false },
})
const model = defineModel({ type: String, default: '' })
const parsed = computed(() => parseAmountInput(model.value))
</script>

<template>
  <div>
    <div class="relative">
      <span class="absolute left-3 top-1/2 -translate-y-1/2 text-sm text-muted pointer-events-none">Rp</span>
      <input
        :id="id"
        v-model="model"
        type="text"
        inputmode="decimal"
        autocomplete="off"
        placeholder="0"
        class="input pl-9 num"
        :class="{ 'input-error': invalid }"
        :aria-invalid="invalid"
        :aria-describedby="invalid ? `${id}-error` : undefined"
        :data-autofocus="autofocus || undefined"
      />
    </div>
    <p v-if="model && parsed" class="text-xs text-muted mt-1.5 num">{{ formatIDR(parsed) }}</p>
  </div>
</template>
