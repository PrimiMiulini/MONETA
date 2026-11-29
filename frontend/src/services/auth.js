/** Session state. No token is kept in JS: the browser holds it in an HttpOnly cookie. */
import { reactive, readonly } from 'vue'

import api, { unwrap } from './api'

const state = reactive({ user: null, checked: false })

export const session = readonly(state)

export async function fetchCurrentUser() {
  try {
    const data = await api.get('/auth/me', { skipAuthRedirect: true }).then(unwrap)
    state.user = data.user
  } catch {
    state.user = null
  } finally {
    state.checked = true
  }
  return state.user
}

export async function login(email, password) {
  const data = await api.post('/auth/login', { email, password }).then(unwrap)
  state.user = data.user
  state.checked = true
  return data.user
}

export async function register({ name, email, password }) {
  await api.post('/auth/register', { name, email, password })
  return login(email, password)
}

export async function logout() {
  try {
    // Revokes the token on the server and clears the cookies.
    await api.post('/auth/logout', null, { skipAuthRedirect: true })
  } finally {
    clearSession()
  }
}

export function clearSession() {
  state.user = null
}
