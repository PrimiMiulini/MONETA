import { createApp } from 'vue'

import App from './App.vue'
import router from './router'
import { onUnauthorized } from './services/api'
import { clearSession } from './services/auth'
import { useToast } from './composables/useToast'
import { t } from './i18n'
import './style.css'

// Any API call that finds the session gone (expired, logged out elsewhere) sends the user to login.
onUnauthorized(() => {
  const current = router.currentRoute.value
  if (!current.meta.requiresAuth) return
  clearSession()
  useToast().error(t('session.ended'))
  router.push({ name: 'login', query: { redirect: current.fullPath } })
})

createApp(App).use(router).mount('#app')
