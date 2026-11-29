<script setup>
import { Menu, X } from 'lucide-vue-next'
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AppSidebar from '@/components/AppSidebar.vue'
import BrandMark from '@/components/BrandMark.vue'
import LanguageSwitch from '@/components/LanguageSwitch.vue'
import ThemeToggle from '@/components/ThemeToggle.vue'
import { useToast } from '@/composables/useToast'
import { t } from '@/i18n'
import { logout } from '@/services/auth'

const router = useRouter()
const route = useRoute()
const toast = useToast()
const drawerOpen = ref(false)

watch(() => route.fullPath, () => (drawerOpen.value = false))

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
      <AppSidebar @logout="handleLogout" />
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
          <AppSidebar @navigate="drawerOpen = false" @logout="handleLogout" />
        </aside>
      </div>
    </Transition>

    <main class="mx-auto max-w-6xl px-4 sm:px-6 lg:px-10 py-6 lg:py-10">
      <div class="hidden lg:flex justify-end items-center gap-2 -mt-4 mb-2"><LanguageSwitch /><ThemeToggle /></div>
      <RouterView />
    </main>
  </div>
</template>
