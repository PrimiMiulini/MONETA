<script setup>
import { ArrowLeftRight, ChartColumn, ChartPie, LayoutDashboard, LogOut, Settings, Wallet } from 'lucide-vue-next'

import { t } from '@/i18n'
import { session } from '@/services/auth'

import BrandMark from './BrandMark.vue'

const emit = defineEmits(['navigate', 'logout'])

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
  <nav class="flex h-full flex-col px-4 py-6" :aria-label="t('nav.main')">
    <RouterLink :to="{ name: 'dashboard' }" class="px-2 mb-8 rounded-lg" @click="emit('navigate')">
      <BrandMark />
    </RouterLink>
    <ul class="space-y-1">
      <li v-for="link in links" :key="link.name">
        <RouterLink
          :to="{ name: link.name }"
          class="flex items-center gap-4 rounded-full px-4 h-11 text-[15px] text-muted hover:text-ink hover:bg-surface-2 transition-colors"
          exact-active-class="!text-ink font-bold"
          @click="emit('navigate')"
        >
          <component :is="link.icon" class="size-[18px]" />
          {{ t(`nav.${link.name}`) }}
        </RouterLink>
      </li>
    </ul>
    <div class="mt-auto border-t border-line pt-4 px-1">
      <p class="text-sm font-semibold truncate px-2">{{ session.user?.name }}</p>
      <p class="text-xs text-muted truncate px-2">{{ session.user?.email }}</p>
      <button class="btn-ghost w-full justify-start mt-3 px-2" @click="emit('logout')">
        <LogOut class="size-4" />
        {{ t('nav.logout') }}
      </button>
    </div>
  </nav>
</template>
