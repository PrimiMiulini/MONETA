<script setup>
import BaseModal from './BaseModal.vue'

defineProps({
  open: { type: Boolean, default: false },
  title: { type: String, required: true },
  message: { type: String, required: true },
  confirmLabel: { type: String, default: 'Delete' },
  busy: { type: Boolean, default: false },
})
const emit = defineEmits(['confirm', 'cancel'])
</script>

<template>
  <BaseModal :open="open" :title="title" width="max-w-md" @close="emit('cancel')">
    <p class="text-sm text-muted">{{ message }}</p>
    <div class="flex justify-end gap-2 mt-6">
      <button class="btn-secondary" :disabled="busy" @click="emit('cancel')">Cancel</button>
      <button class="btn-danger" :disabled="busy" @click="emit('confirm')">
        {{ busy ? 'Deleting…' : confirmLabel }}
      </button>
    </div>
  </BaseModal>
</template>
