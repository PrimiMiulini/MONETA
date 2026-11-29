<script setup>
import { Check, Plus, Trash2 } from 'lucide-vue-next'
import { computed, reactive, ref } from 'vue'

import { CUSTOM_START, TEMPLATES, bucketsFromTemplate } from '@/budget/templates'
import { colorForSlot, useChartColors } from '@/composables/chartColors'
import { t } from '@/i18n'
import { categoryName } from '@/i18n/categories'
import { budgetApi } from '@/services/finance'
import { amountToInput, hundredthsToPercent, parseAmountInput, percentToHundredths } from '@/utils/format'

import AmountInput from './AmountInput.vue'
import FormField from './FormField.vue'

const MAX_POTS = 8

const props = defineProps({
  // { template, monthly_income, buckets: [{ name, kind, percentage, category_ids }] }
  initial: { type: Object, required: true },
  categories: { type: Array, required: true }, // expense categories
})
const emit = defineEmits(['saved', 'cancel'])

const colors = useChartColors()
let nextKey = 1
const withKeys = (buckets) =>
  buckets.map((b) => ({ ...b, key: nextKey++, percentage: String(Number(b.percentage)), category_ids: [...b.category_ids] }))

const draft = reactive({
  template: props.initial.template,
  monthlyIncome: props.initial.monthly_income ? amountToInput(props.initial.monthly_income) : '',
  buckets: withKeys(props.initial.buckets),
})
const errors = ref({})
const formError = ref('')
const saving = ref(false)

const templateOptions = computed(() => [
  ...TEMPLATES.map((tpl) => ({ value: tpl.key, label: t(`templates.${tpl.key}.name`) })),
  { value: 'custom', label: t('templates.custom.name') },
])

function applyTemplate(key) {
  draft.template = key
  if (key === 'custom') return // keep the current pots and let the user edit them
  const template = TEMPLATES.find((tpl) => tpl.key === key)
  draft.buckets = withKeys(bucketsFromTemplate(template, props.categories))
  errors.value = {}
}

function onEdited() {
  draft.template = matchingTemplate() ?? 'custom'
}

/** A split that still equals a template (same kinds and percentages, in order) keeps that template's name. */
function matchingTemplate() {
  const split = draft.buckets.map((b) => `${b.kind}:${percentToHundredths(b.percentage)}`).join('|')
  return TEMPLATES.find(
    (tpl) => tpl.buckets.map((b) => `${b.kind}:${b.percentage * 100}`).join('|') === split,
  )?.key
}

const totalHundredths = computed(() =>
  draft.buckets.reduce((sum, b) => sum + (percentToHundredths(b.percentage) ?? 0), 0),
)
const totalState = computed(() => {
  if (totalHundredths.value === 10000) return { ok: true, text: t('budget.totalOk') }
  if (totalHundredths.value < 10000)
    return { ok: false, text: t('budget.totalUnder', { left: hundredthsToPercent(10000 - totalHundredths.value) }) }
  return { ok: false, text: t('budget.totalOver', { over: hundredthsToPercent(totalHundredths.value - 10000) }) }
})

function addPot() {
  if (draft.buckets.length >= MAX_POTS) return
  draft.buckets.push({ key: nextKey++, name: '', kind: 'spend', percentage: '', category_ids: [] })
  onEdited()
}

function removePot(index) {
  draft.buckets.splice(index, 1)
  onEdited()
}

function setKind(bucket, kind) {
  bucket.kind = kind
  if (kind === 'save') bucket.category_ids = []
  onEdited()
}

const spendPots = computed(() => draft.buckets.filter((b) => b.kind === 'spend'))

function potOf(categoryId) {
  return draft.buckets.find((b) => b.category_ids.includes(categoryId))?.key ?? ''
}

function assign(categoryId, potKey) {
  for (const bucket of draft.buckets) bucket.category_ids = bucket.category_ids.filter((id) => id !== categoryId)
  const target = draft.buckets.find((b) => b.key === Number(potKey))
  if (target) target.category_ids.push(categoryId)
  onEdited()
}

function validateLocally() {
  const local = {}
  draft.buckets.forEach((bucket, index) => {
    if (!bucket.name.trim()) local[`buckets.${index}.name`] = t('budget.nameError')
    const value = percentToHundredths(bucket.percentage)
    if (value == null || value <= 0 || value > 10000) local[`buckets.${index}.percentage`] = t('budget.percentError')
  })
  if (draft.monthlyIncome.trim() && !parseAmountInput(draft.monthlyIncome)) local.monthly_income = t('amount.invalid')
  if (!Object.keys(local).length && totalHundredths.value !== 10000) local.buckets = totalState.value.text
  return local
}

async function submit() {
  formError.value = ''
  errors.value = validateLocally()
  if (Object.keys(errors.value).length) return

  saving.value = true
  try {
    const data = await budgetApi.save({
      template: draft.template,
      monthly_income: draft.monthlyIncome.trim() ? parseAmountInput(draft.monthlyIncome) : null,
      buckets: draft.buckets.map((b) => ({
        name: b.name.trim(),
        kind: b.kind,
        percentage: hundredthsToPercent(percentToHundredths(b.percentage)),
        category_ids: b.kind === 'spend' ? b.category_ids : [],
      })),
    })
    emit('saved', data.plan)
  } catch (error) {
    errors.value = error.details || {}
    if (!Object.keys(errors.value).length) formError.value = error.message
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <form class="space-y-6" novalidate @submit.prevent="submit">
    <section class="panel p-5 space-y-5">
      <h2 class="font-semibold text-lg">{{ t('budget.editorTitle') }}</h2>
      <div class="grid sm:grid-cols-2 gap-4">
        <FormField :label="t('budget.template')" for="budget-template" :hint="t('budget.templateNote')">
          <select id="budget-template" :value="draft.template" class="input" @change="applyTemplate($event.target.value)">
            <option v-for="option in templateOptions" :key="option.value" :value="option.value">{{ option.label }}</option>
          </select>
        </FormField>
        <FormField
          :label="t('budget.plannedIncome')"
          for="budget-income"
          :error="errors.monthly_income"
          :hint="t('budget.plannedIncomeHint')"
        >
          <AmountInput id="budget-income" v-model="draft.monthlyIncome" :invalid="!!errors.monthly_income" />
        </FormField>
      </div>
    </section>

    <section class="panel p-5" aria-labelledby="pots-title">
      <div class="flex items-center justify-between gap-4">
        <h2 id="pots-title" class="font-semibold">{{ t('budget.pots') }}</h2>
        <p class="text-sm num inline-flex items-center gap-1.5" :class="totalState.ok ? 'text-ink' : 'text-danger'" aria-live="polite">
          <Check v-if="totalState.ok" class="size-4" aria-hidden="true" />
          <span class="font-semibold">{{ t('budget.total', { total: hundredthsToPercent(totalHundredths) }) }}</span>
          <span v-if="!totalState.ok">{{ totalState.text }}</span>
        </p>
      </div>

      <div class="mt-3 flex h-2.5 gap-0.5 overflow-hidden rounded-full bg-surface-2" aria-hidden="true">
        <span
          v-for="(bucket, index) in draft.buckets"
          :key="bucket.key"
          class="h-full"
          :style="{
            width: `${Math.min((percentToHundredths(bucket.percentage) ?? 0) / 100, 100)}%`,
            background: colorForSlot(colors, index),
          }"
        />
      </div>

      <ul class="mt-5 space-y-3">
        <li
          v-for="(bucket, index) in draft.buckets"
          :key="bucket.key"
          class="grid grid-cols-[auto_1fr_auto] sm:grid-cols-[auto_1fr_9rem_7rem_auto] gap-3 items-start"
        >
          <span class="size-2.5 rounded-sm mt-4" :style="{ background: colorForSlot(colors, index) }" aria-hidden="true" />
          <div>
            <label :for="`pot-name-${bucket.key}`" class="sr-only">{{ t('budget.potName') }}</label>
            <input
              :id="`pot-name-${bucket.key}`"
              v-model="bucket.name"
              class="input"
              maxlength="50"
              :placeholder="t('budget.potName')"
              :class="{ 'input-error': errors[`buckets.${index}.name`] }"
              @input="onEdited"
            />
            <p v-if="errors[`buckets.${index}.name`]" class="text-xs text-danger mt-1">{{ errors[`buckets.${index}.name`] }}</p>
          </div>
          <button
            type="button"
            class="icon-btn hover:text-danger sm:order-last mt-0.5"
            :aria-label="t('budget.removePot', { name: bucket.name || t('budget.potName') })"
            :disabled="draft.buckets.length === 1"
            @click="removePot(index)"
          >
            <Trash2 class="size-4" />
          </button>
          <div class="col-start-2 sm:col-start-auto">
            <label :for="`pot-kind-${bucket.key}`" class="sr-only">{{ t('budget.potKind') }}</label>
            <select :id="`pot-kind-${bucket.key}`" :value="bucket.kind" class="input" @change="setKind(bucket, $event.target.value)">
              <option value="spend">{{ t('budget.spendKind') }}</option>
              <option value="save">{{ t('budget.saveKind') }}</option>
            </select>
          </div>
          <div class="col-start-2 sm:col-start-auto">
            <label :for="`pot-pct-${bucket.key}`" class="sr-only">{{ t('budget.percentage') }}</label>
            <div class="relative">
              <input
                :id="`pot-pct-${bucket.key}`"
                v-model="bucket.percentage"
                inputmode="decimal"
                class="input pr-8 text-right num"
                :class="{ 'input-error': errors[`buckets.${index}.percentage`] }"
                @input="onEdited"
              />
              <span class="absolute right-3 top-1/2 -translate-y-1/2 text-sm text-muted pointer-events-none">%</span>
            </div>
            <p v-if="errors[`buckets.${index}.percentage`]" class="text-xs text-danger mt-1">
              {{ errors[`buckets.${index}.percentage`] }}
            </p>
          </div>
        </li>
      </ul>

      <div class="mt-4 flex items-center gap-3">
        <button type="button" class="btn-secondary" :disabled="draft.buckets.length >= MAX_POTS" @click="addPot">
          <Plus class="size-4" /> {{ t('budget.addPot') }}
        </button>
        <span class="text-xs text-muted">{{ t('budget.maxPots', { count: MAX_POTS }) }}</span>
      </div>
      <p v-if="errors.buckets" class="text-sm text-danger mt-3" role="alert">{{ errors.buckets }}</p>
    </section>

    <section class="panel p-5" aria-labelledby="map-title">
      <h2 id="map-title" class="font-semibold">{{ t('budget.mapTitle') }}</h2>
      <p class="text-sm text-muted mt-0.5 max-w-prose">{{ t('budget.mapText') }}</p>
      <ul class="mt-4 divide-y divide-line">
        <li v-for="category in categories" :key="category.id" class="flex items-center justify-between gap-4 py-2.5">
          <label :for="`map-${category.id}`" class="text-sm">{{ categoryName(category) }}</label>
          <select
            :id="`map-${category.id}`"
            :value="potOf(category.id)"
            class="input w-48 sm:w-60"
            @change="assign(category.id, $event.target.value)"
          >
            <option value="">{{ t('budget.notTracked') }}</option>
            <option v-for="pot in spendPots" :key="pot.key" :value="pot.key">{{ pot.name || t('budget.potName') }}</option>
          </select>
        </li>
      </ul>
    </section>

    <p v-if="formError" class="text-sm text-danger" role="alert">{{ formError }}</p>
    <div class="flex justify-end gap-2">
      <button type="button" class="btn-secondary" @click="emit('cancel')">{{ t('common.cancel') }}</button>
      <button type="submit" class="btn-primary" :disabled="saving">
        {{ saving ? t('common.saving') : t('budget.saveBudget') }}
      </button>
    </div>
  </form>
</template>
