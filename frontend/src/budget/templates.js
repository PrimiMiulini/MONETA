/**
 * Budget templates. Percentages follow widely published budgeting rules:
 * 50/30/20, 60/20/20, 70/20/10, 80/20 (pay yourself first), 40/30/20/10 (common in Indonesian
 * money advice) and T. Harv Eker's 6 Jars. Default category choices use the system categories,
 * which are stored by their Indonesian names.
 */
import { t } from '@/i18n'

const FOOD = 'Makanan & Minuman'
const TRANSPORT = 'Transportasi'
const SHOPPING = 'Belanja'
const BILLS = 'Tagihan'
const FUN = 'Hiburan'
const HEALTH = 'Kesehatan'
const EDUCATION = 'Pendidikan'
const DEBT = 'Cicilan & Utang'
const GIVING = 'Sosial & Donasi'
const OTHER = 'Pengeluaran Lainnya'

const NEEDS = [FOOD, TRANSPORT, BILLS, HEALTH, EDUCATION, DEBT]
const WANTS = [SHOPPING, FUN, OTHER, GIVING]
const EVERYTHING = [...NEEDS, ...WANTS]

const spend = (pot, percentage, categories) => ({ pot, kind: 'spend', percentage, categories })
const save = (pot, percentage) => ({ pot, kind: 'save', percentage, categories: [] })

export const TEMPLATES = [
  { key: '50_30_20', buckets: [spend('needs', 50, NEEDS), spend('wants', 30, WANTS), save('savings', 20)] },
  { key: '60_20_20', buckets: [spend('needs', 60, NEEDS), spend('wants', 20, WANTS), save('savings', 20)] },
  {
    key: '70_20_10',
    buckets: [
      spend('living', 70, [FOOD, TRANSPORT, BILLS, HEALTH, EDUCATION, SHOPPING, FUN, OTHER]),
      save('savings', 20),
      spend('debtGiving', 10, [DEBT, GIVING]),
    ],
  },
  { key: '80_20', buckets: [spend('spending', 80, EVERYTHING), save('savings', 20)] },
  {
    key: '40_30_20_10',
    buckets: [
      spend('living', 40, [FOOD, TRANSPORT, BILLS, HEALTH, EDUCATION, OTHER]),
      spend('installments', 30, [DEBT, SHOPPING, FUN]),
      save('savings', 20),
      spend('giving', 10, [GIVING]),
    ],
  },
  {
    key: 'six_jars',
    buckets: [
      spend('necessities', 55, [FOOD, TRANSPORT, BILLS, HEALTH, DEBT, OTHER]),
      save('freedom', 10),
      save('longTerm', 10),
      spend('education', 10, [EDUCATION]),
      spend('play', 10, [SHOPPING, FUN]),
      spend('giving', 5, [GIVING]),
    ],
  },
]

export const CUSTOM_START = { key: 'custom', buckets: [spend('spending', 80, EVERYTHING), save('savings', 20)] }

/** Turn a template into editable buckets in the current language, matching categories by name. */
export function bucketsFromTemplate(template, expenseCategories) {
  const idByName = new Map(expenseCategories.filter((c) => c.is_system).map((c) => [c.name, c.id]))
  return template.buckets.map((bucket) => ({
    name: t(`pots.${bucket.pot}`),
    kind: bucket.kind,
    percentage: String(bucket.percentage),
    category_ids: bucket.categories.map((name) => idByName.get(name)).filter(Boolean),
  }))
}
