import { watch } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'

import AppLayout from '@/layouts/AppLayout.vue'
import { locale, t } from '@/i18n'
import { fetchCurrentUser, session } from '@/services/auth'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/Login.vue'),
    meta: { guestOnly: true, title: 'titles.login' },
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/Register.vue'),
    meta: { guestOnly: true, title: 'titles.register' },
  },
  {
    path: '/',
    component: AppLayout,
    meta: { requiresAuth: true },
    children: [
      { path: '', name: 'dashboard', component: () => import('@/views/Dashboard.vue'), meta: { title: 'nav.dashboard' } },
      { path: 'transactions', name: 'transactions', component: () => import('@/views/Transactions.vue'), meta: { title: 'nav.transactions' } },
      { path: 'accounts', name: 'accounts', component: () => import('@/views/Accounts.vue'), meta: { title: 'nav.accounts' } },
      { path: 'budget', name: 'budget', component: () => import('@/views/Budget.vue'), meta: { title: 'nav.budget' } },
      { path: 'reports', name: 'reports', component: () => import('@/views/Reports.vue'), meta: { title: 'nav.reports' } },
      { path: 'settings', name: 'settings', component: () => import('@/views/Settings.vue'), meta: { title: 'nav.settings' } },
    ],
  },
  { path: '/:pathMatch(.*)*', name: 'not-found', component: () => import('@/views/NotFound.vue'), meta: { title: 'titles.notFound' } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach(async (to) => {
  if (!session.checked) await fetchCurrentUser()

  if (to.matched.some((record) => record.meta.requiresAuth) && !session.user) {
    return { name: 'login', query: to.fullPath !== '/' ? { redirect: to.fullPath } : {} }
  }
  if (to.meta.guestOnly && session.user) return { name: 'dashboard' }
  return true
})

function updateTitle(route) {
  document.title = route.meta.title ? `${t(route.meta.title)} | MONETA` : 'MONETA'
}
router.afterEach(updateTitle)
watch(locale, () => updateTitle(router.currentRoute.value))

/** Only allow redirects to paths inside this app (prevents open-redirect tricks). */
export function safeRedirect(value) {
  return typeof value === 'string' && value.startsWith('/') && !value.startsWith('//') ? value : '/'
}

export default router
