<script setup>
import { ArrowLeftRight, ChartColumn, ChartPie, LayoutDashboard, LogOut, Plus, Settings, Wallet } from 'lucide-vue-next'

import { t } from '@/i18n'
import { session } from '@/services/auth'

import BrandMark from './BrandMark.vue'
import LanguageSwitch from './LanguageSwitch.vue'
import ThemeToggle from './ThemeToggle.vue'

const emit = defineEmits(['navigate', 'logout', 'add'])

const links = [
  { name: 'dashboard', icon: LayoutDashboard },
  { name: 'transactions', icon: ArrowLeftRight },
  { name: 'accounts', icon: Wallet },
  { name: 'budget', icon: ChartPie },
  { name: 'reports', icon: ChartColumn },
  { name: 'settings', icon: Settings },
]
</script>

<template>
  <nav class="flex h-full flex-col px-3 py-6" :aria-label="t('nav.main')">
    <RouterLink :to="{ name: 'dashboard' }" class="self-start px-3 mb-6 rounded-lg" @click="emit('navigate')">
      <BrandMark />
    </RouterLink>
    <ul class="space-y-0.5">
      <li v-for="link in links" :key="link.name">
        <RouterLink
          :to="{ name: link.name }"
          class="flex items-center gap-3 rounded-lg px-3 h-9 text-sm text-muted hover:text-ink hover:bg-surface-2 transition-colors"
          exact-active-class="!text-ink bg-surface-2 font-medium"
          @click="emit('navigate')"
        >
          <component :is="link.icon" class="size-4.5 shrink-0" />
          {{ t(`nav.${link.name}`) }}
        </RouterLink>
      </li>
    </ul>
    <button class="btn-secondary h-9 w-full mt-6 px-3 justify-start gap-3 whitespace-nowrap" @click="emit('add')">
      <Plus class="size-4.5 shrink-0" /> {{ t('quickAdd.button') }}
      <kbd class="hidden lg:inline-grid place-items-center ml-auto h-5 min-w-5 rounded-md border border-line-strong px-1 font-sans text-[11px] text-muted" :title="t('quickAdd.shortcut')">N</kbd>
    </button>
    <div class="mt-auto border-t border-line pt-4">
      <p class="text-sm font-medium truncate px-3">{{ session.user?.name }}</p>
      <p class="text-xs text-muted truncate px-3">{{ session.user?.email }}</p>
      <div class="mt-3 flex items-center gap-1">
        <button class="btn-ghost h-9 flex-1 justify-start gap-3 px-3" @click="emit('logout')">
          <LogOut class="size-4.5 shrink-0" />
          {{ t('nav.logout') }}
        </button>
        <div class="hidden lg:flex items-center gap-1"><LanguageSwitch /><ThemeToggle /></div>
      </div>
    </div>
  </nav>
</template>
