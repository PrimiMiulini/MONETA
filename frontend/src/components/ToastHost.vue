<script setup>
import { CircleAlert, CircleCheck, X } from 'lucide-vue-next'

import { useToast } from '@/composables/useToast'
import { t } from '@/i18n'

const { toasts, dismiss } = useToast()
</script>

<template>
  <div class="fixed bottom-24 lg:bottom-4 right-4 left-4 sm:left-auto z-[60] flex flex-col gap-2 sm:w-96" aria-live="polite">
    <TransitionGroup
      enter-from-class="opacity-0 translate-y-2"
      enter-active-class="transition duration-200"
      leave-to-class="opacity-0"
      leave-active-class="transition duration-150"
    >
      <div
        v-for="toast in toasts"
        :key="toast.id"
        class="panel flex items-start gap-3 px-4 py-3 shadow-lg shadow-black/10"
        :role="toast.type === 'error' ? 'alert' : 'status'"
      >
        <CircleCheck v-if="toast.type === 'success'" class="size-5 shrink-0 text-accent mt-0.5" />
        <CircleAlert v-else class="size-5 shrink-0 text-danger mt-0.5" />
        <p class="text-sm flex-1">{{ toast.message }}</p>
        <button class="text-faint hover:text-ink cursor-pointer" :aria-label="t('common.dismiss')" @click="dismiss(toast.id)">
          <X class="size-4" />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>
