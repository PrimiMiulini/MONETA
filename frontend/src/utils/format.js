/**
 * Formatting helpers. The API sends money as strings like "1500000.00"; we only convert to
 * Number for display (safe for amounts far beyond any personal balance) and keep sums in cents.
 */

const numberFormats = {
  0: new Intl.NumberFormat('id-ID', { minimumFractionDigits: 0, maximumFractionDigits: 0 }),
  2: new Intl.NumberFormat('id-ID', { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
}
const compactFormat = new Intl.NumberFormat('id-ID', { notation: 'compact', maximumFractionDigits: 1 })

/** "1500000.00" -> "Rp1.500.000", "25000.50" -> "Rp25.000,50", "-200000" -> "−Rp200.000" */
export function formatIDR(value, { sign = false } = {}) {
  const number = Number(value ?? 0)
  const abs = Math.abs(number)
  const hasCents = Math.round(abs * 100) % 100 !== 0
  const body = numberFormats[hasCents ? 2 : 0].format(abs)
  const prefix = number < 0 ? '−' : sign && number > 0 ? '+' : ''
  return `${prefix}Rp${body}`
}

/** Short axis labels: 5800000 -> "Rp5,8 jt" */
export function formatCompactIDR(value) {
  const number = Number(value ?? 0)
  return `${number < 0 ? '−' : ''}Rp${compactFormat.format(Math.abs(number))}`
}

/**
 * Parse what a person types into a money string the API accepts.
 * Accepts "25000", "25.000", "25.000,50", "25000,5", "25000.50", "Rp 25.000". Returns null if invalid.
 */
export function parseAmountInput(raw) {
  if (raw == null) return null
  let text = String(raw).replace(/rp/i, '').replace(/\s/g, '')
  if (text === '') return null

  if (text.includes(',')) {
    // Indonesian style: dots group thousands, comma marks decimals.
    if (!/^\d{1,3}(\.\d{3})*(,\d{1,2})?$|^\d+(,\d{1,2})?$/.test(text)) return null
    text = text.replace(/\./g, '').replace(',', '.')
  } else if (/^\d{1,3}(\.\d{3})+$/.test(text)) {
    text = text.replace(/\./g, '')
  } else if (!/^\d+(\.\d{1,2})?$/.test(text)) {
    return null
  }

  const [whole, fraction = ''] = text.split('.')
  const normalizedWhole = whole.replace(/^0+(?=\d)/, '')
  return fraction ? `${normalizedWhole}.${fraction.padEnd(2, '0')}` : normalizedWhole
}

/** Turn an API money string back into what we show in an input: "25000.50" -> "25000,50" */
export function amountToInput(value) {
  if (value == null) return ''
  const [whole, fraction] = String(value).split('.')
  return fraction && fraction !== '00' ? `${whole},${fraction}` : whole
}

/** Decimal-safe sum of API money strings, returned as a money string. */
export function sumMoney(values) {
  let cents = 0n
  for (const value of values) {
    const [whole, fraction = ''] = String(value ?? '0').replace('-', '').split('.')
    const amount = BigInt(whole || '0') * 100n + BigInt((fraction + '00').slice(0, 2))
    cents += String(value).startsWith('-') ? -amount : amount
  }
  const negative = cents < 0n
  const abs = negative ? -cents : cents
  return `${negative ? '-' : ''}${abs / 100n}.${String(abs % 100n).padStart(2, '0')}`
}

function parseISODate(iso) {
  const [year, month, day] = iso.split('-').map(Number)
  return new Date(year, month - 1, day || 1)
}

const dateFormat = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
const dayFormat = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short' })
const monthFormat = new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric' })

export const formatDate = (iso) => dateFormat.format(parseISODate(iso))
/** API timestamps are UTC ("2026-11-28T18:55:00Z"); show them in the viewer's local date. */
export const formatTimestamp = (timestamp) => dateFormat.format(new Date(timestamp))
export const formatDay = (iso) => dayFormat.format(parseISODate(iso))
export const monthLabel = (month) => monthFormat.format(parseISODate(month))
// Fixed labels: browsers disagree on short month names (e.g. "Sep" vs "Sept").
const SHORT_MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
export const shortMonthLabel = (month) => SHORT_MONTHS[Number(month.slice(5, 7)) - 1]

function pad(number) {
  return String(number).padStart(2, '0')
}

export function todayISO() {
  const now = new Date()
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

export function currentMonth() {
  return todayISO().slice(0, 7)
}

export function shiftMonth(month, delta) {
  const [year, m] = month.split('-').map(Number)
  const date = new Date(year, m - 1 + delta, 1)
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}`
}

export const ACCOUNT_TYPE_LABELS = {
  bank: 'Bank',
  cash: 'Cash',
  e_wallet: 'E-wallet',
  savings: 'Savings',
}
