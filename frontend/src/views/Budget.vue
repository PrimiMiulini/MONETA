<script setup>
import { Pencil, Trash2 } from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'

import BudgetEditor from '@/components/BudgetEditor.vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import ErrorState from '@/components/ErrorState.vue'
import LoadingState from '@/components/LoadingState.vue'
import MonthSwitcher from '@/components/MonthSwitcher.vue'
import PageHeader from '@/components/PageHeader.vue'
import { CUSTOM_START, TEMPLATES, bucketsFromTemplate } from '@/budget/templates'
import { colorForSlot, useChartColors } from '@/composables/chartColors'
import { useToast } from '@/composables/useToast'
import { useQuickAdd } from '@/composables/useQuickAdd'
import { t } from '@/i18n'
import { categoryName } from '@/i18n/categories'
import { budgetApi, categoriesApi } from '@/services/finance'
import { currentMonth, formatIDR, monthLabel } from '@/utils/format'

const toast = useToast()
const colors = useChartColors()
const { savedCount } = useQuickAdd()

const month = ref(currentMonth())
const plan = ref(null)
const summary = ref(null)
const categories = ref([])
const loading = ref(true)
const error = ref('')
const editing = ref(null) // initial data for the editor, or null
const removing = ref(false)
const removeBusy = ref(false)

const categoriesById = computed(() => new Map(categories.value.map((c) => [c.id, c])))

async function load() {
  error.value = ''
  try {
    const [budget, cats] = await Promise.all([
      budgetApi.summary({ month: month.value }),
      categories.value.length ? Promise.resolve({ categories: categories.value }) : categoriesApi.list('expense'),
    ])
    plan.value = budget.plan
    summary.value = budget.summary
    categories.value = cats.categories
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
watch(month, load, { immediate: true })
watch(savedCount, load)

function startFromTemplate(template) {
  editing.value = { template: template.key, monthly_income: null, buckets: bucketsFromTemplate(template, categories.value) }
}
function startEdit() {
  editing.value = plan.value
}
function onSaved() {
  editing.value = null
  toast.success(t('budget.saved'))
  load()
}
async function confirmRemove() {
  removeBusy.value = true
  try {
    await budgetApi.remove()
    toast.success(t('budget.removed'))
    removing.value = false
    plan.value = null
    summary.value = null
  } catch (e) {
    toast.error(e.message)
  } finally {
    removeBusy.value = false
  }
}

const n = (value) => Number(value)
function spentShare(bucket) {
  return n(bucket.allocated) > 0 ? Math.min((n(bucket.spent) / n(bucket.allocated)) * 100, 100) : n(bucket.spent) > 0 ? 100 : 0
}
const savingShare = computed(() => {
  if (!summary.value || n(summary.value.save_target) <= 0) return 0
  return Math.max(0, Math.min((n(summary.value.left_over) / n(summary.value.save_target)) * 100, 100))
})
const savingGap = computed(() => (summary.value ? n(summary.value.save_target) - n(summary.value.left_over) : 0))
</script>

<template>
  <PageHeader :title="t('budget.title')" :subtitle="t('budget.subtitle')">
    <template v-if="plan && !editing">
      <MonthSwitcher v-model="month" />
      <button class="btn-secondary" @click="startEdit"><Pencil class="size-4" /> {{ t('budget.editBudget') }}</button>
    </template>
  </PageHeader>

  <LoadingState v-if="loading" />
  <ErrorState v-else-if="error && !plan && !editing" :message="error" @retry="load" />

  <BudgetEditor v-else-if="editing" :initial="editing" :categories="categories" @saved="onSaved" @cancel="editing = null" />

  <!-- No plan yet: choose a template -->
  <section v-else-if="!plan" aria-labelledby="choose-title">
    <h2 id="choose-title" class="text-lg font-semibold">{{ t('budget.chooseTitle') }}</h2>
    <p class="text-muted mt-1 max-w-2xl">{{ t('budget.chooseText') }}</p>
    <ul class="mt-6 grid md:grid-cols-2 xl:grid-cols-3 gap-4">
      <li v-for="template in TEMPLATES" :key="template.key" class="panel p-5 flex flex-col">
        <h3 class="text-xl font-extrabold tracking-tight">{{ t(`templates.${template.key}.name`) }}</h3>
        <p class="text-sm text-muted mt-1">{{ t(`templates.${template.key}.description`) }}</p>
        <div class="mt-4 flex h-2.5 gap-0.5 overflow-hidden rounded-full" aria-hidden="true">
          <span
            v-for="(bucket, index) in template.buckets"
            :key="bucket.pot"
            class="h-full"
            :style="{ width: `${bucket.percentage}%`, background: colorForSlot(colors, index) }"
          />
        </div>
        <ul class="mt-3 space-y-1.5 text-sm">
          <li v-for="(bucket, index) in template.buckets" :key="bucket.pot" class="flex items-center gap-2">
            <span class="size-2 rounded-sm shrink-0" :style="{ background: colorForSlot(colors, index) }" aria-hidden="true" />
            <span class="flex-1">{{ t(`pots.${bucket.pot}`) }}</span>
            <span class="num font-semibold">{{ bucket.percentage }}%</span>
          </li>
        </ul>
        <p class="text-xs text-muted mt-4">{{ t('budget.bestFor', { text: t(`templates.${template.key}.bestFor`) }) }}</p>
        <button class="btn-primary mt-4 self-start" @click="startFromTemplate(template)">{{ t('budget.useTemplate') }}</button>
      </li>
      <li class="panel p-5 flex flex-col border-dashed">
        <h3 class="text-xl font-extrabold tracking-tight">{{ t('budget.buildOwn') }}</h3>
        <p class="text-sm text-muted mt-1 flex-1">{{ t('budget.buildOwnText') }}</p>
        <button class="btn-secondary mt-4 self-start" @click="startFromTemplate(CUSTOM_START)">{{ t('budget.buildOwn') }}</button>
      </li>
    </ul>
    <p class="text-xs text-muted mt-6 max-w-2xl">{{ t('budget.sourcesNote') }}</p>
  </section>

  <!-- Plan exists: how the month is going -->
  <div v-else-if="summary" class="space-y-6">
    <ErrorState v-if="error" :message="error" @retry="load" />

    <section class="panel p-6 sm:p-8" aria-labelledby="base-title">
      <div class="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
        <div>
          <p id="base-title" class="text-sm text-muted">{{ t('budget.incomeBase') }}</p>
          <p class="mt-1 text-4xl font-extrabold tracking-tight num">{{ formatIDR(summary.income_base) }}</p>
          <p class="text-sm text-muted mt-1">
            <template v-if="summary.income_source === 'planned'">{{ t('budget.fromPlanned') }}</template>
            <template v-else-if="n(summary.income_base) > 0">{{ t('budget.fromRecorded', { month: monthLabel(month) }) }}</template>
            <template v-else>{{ t('budget.noIncomeYet', { month: monthLabel(month) }) }}</template>
          </p>
        </div>
        <p class="text-sm font-semibold">{{ t(`templates.${plan.template}.name`) }}</p>
      </div>

      <div class="mt-6 flex h-3 gap-0.5 overflow-hidden rounded-full" role="img" :aria-label="t('budget.allocationLabel')">
        <span
          v-for="(bucket, index) in summary.buckets"
          :key="bucket.id"
          class="h-full first:rounded-l-full last:rounded-r-full"
          :style="{ width: `${bucket.percentage}%`, background: colorForSlot(colors, index) }"
        />
      </div>
      <ul class="mt-4 flex flex-wrap gap-x-6 gap-y-2 text-sm">
        <li v-for="(bucket, index) in summary.buckets" :key="bucket.id" class="inline-flex items-center gap-2">
          <span class="size-2.5 rounded-sm" :style="{ background: colorForSlot(colors, index) }" aria-hidden="true" />
          {{ bucket.name }} <span class="num text-muted">{{ n(bucket.percentage) }}%</span>
        </li>
      </ul>
    </section>

    <section class="panel divide-y divide-line" :aria-label="t('budget.pots')">
      <article v-for="(bucket, index) in summary.buckets" :key="bucket.id" class="p-5">
        <div class="flex items-start justify-between gap-4">
          <div class="min-w-0">
            <h3 class="font-semibold flex items-center gap-2">
              <span class="size-2.5 rounded-sm shrink-0" :style="{ background: colorForSlot(colors, index) }" aria-hidden="true" />
              {{ bucket.name }}
            </h3>
            <p class="text-xs text-muted mt-0.5">
              {{ bucket.kind === 'spend' ? t('budget.spendKind') : t('budget.saveKind') }}, <span class="num">{{ n(bucket.percentage) }}%</span>
            </p>
          </div>
          <p class="text-right text-lg font-bold num">{{ formatIDR(bucket.allocated) }}</p>
        </div>

        <template v-if="bucket.kind === 'spend'">
          <div class="mt-3 h-2 rounded-full bg-surface-2 overflow-hidden" aria-hidden="true">
            <div
              class="h-full rounded-full"
              :class="n(bucket.remaining) < 0 ? 'bg-danger' : 'bg-ink'"
              :style="{ width: `${spentShare(bucket)}%` }"
            />
          </div>
          <div class="mt-2 flex flex-wrap justify-between gap-2 text-sm">
            <span class="text-muted num">{{ t('budget.of', { spent: formatIDR(bucket.spent), allocated: formatIDR(bucket.allocated) }) }}</span>
            <span class="font-semibold num" :class="{ 'text-danger': n(bucket.remaining) < 0 }">
              {{
                n(bucket.remaining) < 0
                  ? t('budget.over', { amount: formatIDR(-n(bucket.remaining)) })
                  : t('budget.left', { amount: formatIDR(bucket.remaining) })
              }}
            </span>
          </div>
          <p v-if="bucket.category_ids.length" class="text-xs text-muted mt-2">
            {{ bucket.category_ids.map((id) => categoryName(categoriesById.get(id))).filter(Boolean).join(', ') }}
          </p>
          <p v-else class="text-xs text-muted mt-2">{{ t('budget.noCategories') }}</p>
        </template>
        <p v-else class="mt-2 text-sm text-muted">{{ t('budget.target', { amount: formatIDR(bucket.allocated) }) }}</p>
      </article>
    </section>

    <section v-if="n(summary.save_target) > 0" class="panel p-5" aria-labelledby="saving-title">
      <div class="flex items-start justify-between gap-4">
        <div>
          <h2 id="saving-title" class="font-semibold">{{ t('budget.savingsTitle') }}</h2>
          <p class="text-sm text-muted mt-0.5 max-w-prose">
            {{ t('budget.savingsText', { leftOver: formatIDR(summary.left_over), target: formatIDR(summary.save_target) }) }}
          </p>
        </div>
        <p class="font-semibold text-sm whitespace-nowrap num" :class="{ 'text-danger': savingGap > 0 }">
          {{ savingGap > 0 ? t('budget.savingsShort', { amount: formatIDR(savingGap) }) : t('budget.savingsOnTrack') }}
        </p>
      </div>
      <div class="mt-3 h-2 rounded-full bg-surface-2 overflow-hidden" aria-hidden="true">
        <div class="h-full rounded-full bg-ink" :style="{ width: `${savingShare}%` }" />
      </div>
    </section>

    <p v-if="n(summary.unassigned_expense) > 0" class="text-sm text-muted">
      {{ t('budget.unassigned', { amount: formatIDR(summary.unassigned_expense) }) }}
      <button class="font-semibold text-ink hover:underline cursor-pointer" @click="startEdit">{{ t('budget.assignThem') }}</button>
    </p>

    <div class="flex justify-end">
      <button class="btn-ghost hover:text-danger" @click="removing = true"><Trash2 class="size-4" /> {{ t('budget.removeBudget') }}</button>
    </div>
  </div>

  <ConfirmDialog
    :open="removing"
    :title="t('budget.removeTitle')"
    :message="t('budget.removeMessage')"
    :confirm-label="t('budget.removeBudget')"
    :busy="removeBusy"
    @cancel="removing = false"
    @confirm="confirmRemove"
  />
</template>
