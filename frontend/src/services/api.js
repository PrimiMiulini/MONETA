/**
 * Axios client for the MONETA API.
 *
 * Auth: the JWT lives in an HttpOnly cookie the browser sends automatically, so this code never
 * sees or stores the token. For POST/PUT/PATCH/DELETE we copy the readable `csrf_access_token`
 * cookie into the X-CSRF-TOKEN header (double-submit CSRF protection).
 */
import axios from 'axios'

import { t } from '@/i18n'
import { translateApiMessage } from '@/i18n/apiMessages'

const MUTATING = new Set(['POST', 'PUT', 'PATCH', 'DELETE'])
const SESSION_ENDED = new Set(['AUTHENTICATION_REQUIRED', 'INVALID_TOKEN', 'TOKEN_EXPIRED', 'TOKEN_REVOKED'])

export class ApiError extends Error {
  constructor({ status, code, message, details }) {
    super(translateApiMessage(message))
    this.status = status
    this.code = code
    this.details = Object.fromEntries(
      Object.entries(details || {}).map(([field, text]) => [field, translateApiMessage(text)]),
    )
  }
}

const api = axios.create({
  baseURL: '/api',
  withCredentials: true,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
})

function readCookie(name) {
  const match = document.cookie.split('; ').find((row) => row.startsWith(`${name}=`))
  return match ? decodeURIComponent(match.slice(name.length + 1)) : null
}

api.interceptors.request.use((config) => {
  if (MUTATING.has((config.method || 'get').toUpperCase())) {
    const token = readCookie('csrf_access_token')
    if (token) config.headers['X-CSRF-TOKEN'] = token
  }
  return config
})

let unauthorizedHandler = null
export function onUnauthorized(handler) {
  unauthorizedHandler = handler
}

function toApiError(error) {
  const response = error.response
  if (response) {
    const body = response.data?.error
    if (body) return new ApiError({ status: response.status, ...body })
    if (response.status >= 500) {
      return new ApiError({
        status: response.status,
        code: 'SERVER_UNAVAILABLE',
        message: t('errors.serverDown'),
      })
    }
    return new ApiError({ status: response.status, code: 'HTTP_ERROR', message: t('errors.requestFailed', { status: response.status }) })
  }
  if (error.code === 'ECONNABORTED') {
    return new ApiError({ status: 0, code: 'TIMEOUT', message: t('errors.timeout') })
  }
  return new ApiError({
    status: 0,
    code: 'NETWORK_ERROR',
    message: t('errors.network'),
  })
}

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const apiError = toApiError(error)
    if (
      apiError.status === 401 &&
      SESSION_ENDED.has(apiError.code) &&
      !error.config?.skipAuthRedirect &&
      unauthorizedHandler
    ) {
      unauthorizedHandler(apiError)
    }
    return Promise.reject(apiError)
  },
)

export const unwrap = (response) => response.data.data

export default api
