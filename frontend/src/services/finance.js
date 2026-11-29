/** Thin wrappers around the MONETA resource endpoints. */
import api, { unwrap } from './api'

export const accountsApi = {
  list: () => api.get('/accounts').then(unwrap),
  create: (body) => api.post('/accounts', body).then(unwrap),
  update: (id, body) => api.put(`/accounts/${id}`, body).then(unwrap),
  remove: (id) => api.delete(`/accounts/${id}`).then(unwrap),
}

export const categoriesApi = {
  list: (type) => api.get('/categories', { params: type ? { type } : {} }).then(unwrap),
  create: (body) => api.post('/categories', body).then(unwrap),
}

export const transactionsApi = {
  list: (params) => api.get('/transactions', { params }).then(unwrap),
  create: (body) => api.post('/transactions', body).then(unwrap),
  update: (id, body) => api.put(`/transactions/${id}`, body).then(unwrap),
  remove: (id) => api.delete(`/transactions/${id}`).then(unwrap),
}

export const budgetApi = {
  get: () => api.get('/budget').then(unwrap),
  save: (body) => api.put('/budget', body).then(unwrap),
  remove: () => api.delete('/budget').then(unwrap),
  summary: (params) => api.get('/budget/summary', { params }).then(unwrap),
}

export const dashboardApi = {
  summary: (params) => api.get('/dashboard/summary', { params }).then(unwrap),
  categories: (params) => api.get('/dashboard/categories', { params }).then(unwrap),
  monthly: (params) => api.get('/dashboard/monthly', { params }).then(unwrap),
}
