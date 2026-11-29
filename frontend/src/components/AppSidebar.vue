<script setup>
import { ArrowLeftRight, ChartColumn, LayoutDashboard, LogOut, Settings, Wallet } from 'lucide-vue-next'

import { session } from '@/services/auth'

import BrandMark from './BrandMark.vue'

const emit = defineEmits(['navigate', 'logout'])

const links = [
  { name: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { name: 'transactions', label: 'Transactions', icon: ArrowLeftRight },
  { name: 'accounts', label: 'Accounts', icon: Wallet },
  { name: 'reports', label: 'Reports', icon: ChartColumn },
  { name: 'settings', label: 'Settings', icon: Settings },
]
</script>

<template>
  <nav class="flex h-full flex-col px-4 py-6" aria-label="Main">
    <RouterLink :to="{ name: 'dashboard' }" class="px-2 mb-8 rounded-lg" @click="emit('navigate')">
      <BrandMark />
    </RouterLink>
    <ul class="space-y-1">
      <li v-for="link in links" :key="link.name">
        <RouterLink
          :to="{ name: link.name }"
          class="flex items-center gap-3 rounded-lg px-3 h-10 text-sm font-medium text-muted hover:text-ink hover:bg-surface-2 transition-colors"
          exact-active-class="!bg-accent-soft !text-accent"
          @click="emit('navigate')"
        >
          <component :is="link.icon" class="size-[18px]" />
          {{ link.label }}
        </RouterLink>
      </li>
    </ul>
    <div class="mt-auto border-t border-line pt-4 px-1">
      <p class="text-sm font-semibold truncate px-2">{{ session.user?.name }}</p>
      <p class="text-xs text-muted truncate px-2">{{ session.user?.email }}</p>
      <button class="btn-ghost w-full justify-start mt-3 px-2" @click="emit('logout')">
        <LogOut class="size-4" />
        Log out
      </button>
    </div>
  </nav>
</template>
