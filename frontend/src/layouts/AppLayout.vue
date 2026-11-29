<script setup>
import { Menu, Plus, X } from 'lucide-vue-next'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AppSidebar from '@/components/AppSidebar.vue'
import BrandMark from '@/components/BrandMark.vue'
import LanguageSwitch from '@/components/LanguageSwitch.vue'
import ThemeToggle from '@/components/ThemeToggle.vue'
import TransactionForm from '@/components/TransactionForm.vue'
import { useQuickAdd } from '@/composables/useQuickAdd'
import { useToast } from '@/composables/useToast'
import { t } from '@/i18n'
import { logout } from '@/services/auth'

const router = useRouter()
const route = useRoute()
const toast = useToast()
const drawerOpen = ref(false)

watch(() => route.fullPath, () => (drawerOpen.value = false))

const quick = useQuickAdd()

function openQuickAdd() {
  drawerOpen.value = false
  quick.open()
}

function onQuickSaved(transaction, { another }) {
  quick.notifySaved()
  toast.success(another ? t('quickAdd.savedNext') : t('transactions.added'))
  if (!another) quick.close()
}

// "N" opens the form, unless the person is typing or another dialog is open.
function onKeydown(event) {
  if (event.key.toLowerCase() !== 'n' || event.ctrlKey || event.metaKey || event.altKey) return
  const target = event.target
  if (target.closest?.('input, textarea, select, [contenteditable="true"]')) return
  if (document.querySelector('[role="dialog"]')) return
  event.preventDefault()
  openQuickAdd()
}
onMounted(() => document.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => document.removeEventListener('keydown', onKeydown))

async function handleLogout() {
  await logout()
  toast.success(t('session.loggedOut'))
  router.push({ name: 'login' })
}
</script>

<template>
  <div class="min-h-dvh lg:pl-64">
    <!-- Desktop sidebar -->
    <aside class="hidden lg:block fixed inset-y-0 left-0 w-64 border-r border-line bg-surface">
      <AppSidebar @logout="handleLogout" @add="openQuickAdd" />
    </aside>

    <!-- Mobile top bar + drawer -->
    <header class="lg:hidden sticky top-0 z-30 flex items-center justify-between h-14 px-4 border-b border-line bg-surface/90 backdrop-blur">
      <button class="icon-btn -ml-2" :aria-label="t('nav.openMenu')" @click="drawerOpen = true"><Menu class="size-5" /></button>
      <BrandMark />
      <div class="flex items-center gap-1"><LanguageSwitch /><ThemeToggle /></div>
    </header>
    <Transition enter-from-class="opacity-0" enter-active-class="transition" leave-to-class="opacity-0" leave-active-class="transition">
      <div v-if="drawerOpen" class="lg:hidden fixed inset-0 z-40">
        <div class="absolute inset-0 bg-[#5b7083]/40" @click="drawerOpen = false" />
        <aside class="absolute inset-y-0 left-0 w-72 max-w-[85vw] bg-surface border-r border-line">
          <button class="icon-btn absolute right-3 top-5" :aria-label="t('nav.closeMenu')" @click="drawerOpen = false"><X class="size-5" /></button>
          <AppSidebar @navigate="drawerOpen = false" @logout="handleLogout" @add="openQuickAdd" />
        </aside>
      </div>
    </Transition>

    <main class="mx-auto max-w-6xl px-4 sm:px-6 lg:px-10 pt-6 pb-28 lg:py-10">
      <div class="hidden lg:flex justify-end items-center gap-2 -mt-4 mb-2"><LanguageSwitch /><ThemeToggle /></div>
      <RouterView />
    </main>

    <!-- Floating add button on phones and tablets (desktop uses the sidebar button and the N key) -->
    <button
      class="lg:hidden fixed bottom-5 right-5 z-30 size-14 rounded-full bg-ink text-bg grid place-items-center shadow-lg shadow-black/25 cursor-pointer active:scale-95 transition-transform"
      :aria-label="t('quickAdd.button')"
      :disabled="quick.state.loading"
      @click="openQuickAdd"
    >
      <Plus class="size-7" />
    </button>

    <TransactionForm
      :open="quick.state.open"
      :accounts="quick.state.accounts"
      :categories="quick.state.categories"
      @close="quick.close()"
      @saved="onQuickSaved"
    />
  </div>
</template>
