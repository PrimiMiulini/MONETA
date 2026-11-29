<script setup>
import { X } from 'lucide-vue-next'
import { nextTick, onBeforeUnmount, ref, useId, watch } from 'vue'

import { t } from '@/i18n'

const props = defineProps({
  open: { type: Boolean, default: false },
  title: { type: String, required: true },
  description: { type: String, default: '' },
  width: { type: String, default: 'max-w-lg' },
})
const emit = defineEmits(['close'])

const titleId = useId()
const dialog = ref(null)
let previouslyFocused = null

function onKeydown(event) {
  if (event.key === 'Escape') emit('close')
}

watch(
  () => props.open,
  async (open) => {
    if (open) {
      previouslyFocused = document.activeElement
      document.addEventListener('keydown', onKeydown)
      document.body.style.overflow = 'hidden'
      await nextTick()
      const first =
        dialog.value?.querySelector('[data-autofocus]') ??
        dialog.value?.querySelector('input, select, textarea, button:not([data-close])')
      first?.focus()
    } else {
      document.removeEventListener('keydown', onKeydown)
      document.body.style.overflow = ''
      previouslyFocused?.focus?.()
    }
  },
)

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})
</script>

<template>
  <Teleport to="body">
    <Transition
      enter-from-class="opacity-0"
      enter-active-class="transition duration-150"
      leave-to-class="opacity-0"
      leave-active-class="transition duration-100"
    >
      <div v-if="open" class="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-6">
        <div class="absolute inset-0 bg-[#5b7083]/40 backdrop-blur-[2px]" @click="emit('close')" />
        <div
          ref="dialog"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="titleId"
          class="relative w-full bg-surface border border-line rounded-t-2xl sm:rounded-2xl shadow-2xl shadow-black/20 max-h-[92vh] overflow-y-auto"
          :class="width"
        >
          <header class="flex items-start justify-between gap-4 px-5 pt-5 pb-3">
            <div>
              <h2 :id="titleId" class="text-lg font-semibold">{{ title }}</h2>
              <p v-if="description" class="text-sm text-muted mt-0.5">{{ description }}</p>
            </div>
            <button data-close class="icon-btn -mr-2 -mt-1" :aria-label="t('common.close')" @click="emit('close')">
              <X class="size-5" />
            </button>
          </header>
          <div class="px-5 pb-5">
            <slot />
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
