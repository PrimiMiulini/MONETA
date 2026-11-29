/**
 * Default (system) categories are stored in Indonesian. In English they're shown translated.
 * Categories people create themselves are always shown exactly as they typed them.
 */
import { locale } from './index'

const EN_NAMES = {
  Gaji: 'Salary',
  Bonus: 'Bonus',
  Investasi: 'Investment returns',
  Hadiah: 'Gifts received',
  'Pemasukan Lainnya': 'Other income',
  'Makanan & Minuman': 'Food & drinks',
  Transportasi: 'Transport',
  Belanja: 'Shopping',
  Tagihan: 'Bills & utilities',
  Hiburan: 'Entertainment',
  Kesehatan: 'Health',
  Pendidikan: 'Education',
  'Cicilan & Utang': 'Loans & installments',
  'Sosial & Donasi': 'Giving & charity',
  'Pengeluaran Lainnya': 'Other expenses',
}

/** Accepts a category object ({ name, is_system }) or a plain name with an explicit isSystem flag. */
export function categoryName(category, isSystem) {
  const name = typeof category === 'string' ? category : category?.name
  const system = typeof category === 'string' ? isSystem : category?.is_system
  if (locale.value === 'en' && system && EN_NAMES[name]) return EN_NAMES[name]
  return name ?? ''
}
