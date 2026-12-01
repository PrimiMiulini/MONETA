<script setup>
import { LogOut, Monitor, Moon, Sun } from 'lucide-vue-next'
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

import FormField from '@/components/FormField.vue'
import PageHeader from '@/components/PageHeader.vue'
import { useTheme } from '@/composables/useTheme'
import { useToast } from '@/composables/useToast'
import { logout, session } from '@/services/auth'
import { LOCALES, locale, setLocale, t } from '@/i18n'
import { categoryName } from '@/i18n/categories'
import { categoriesApi } from '@/services/finance'
import { formatTimestamp } from '@/utils/format'

const router = useRouter()
const toast = useToast()
const { preference, setTheme } = useTheme()

const THEMES = computed(() => [
  { value: 'light', label: t('settings.light'), icon: Sun },
  { value: 'dark', label: t('settings.dark'), icon: Moon },
  { value: 'system', label: t('settings.system'), icon: Monitor },
])

const categories = ref([])
const categoriesError = ref('')
const form = reactive({ name: '', type: 'expense' })
const formErrors = ref({})
const saving = ref(false)

const grouped = computed(() => ({
  income: categories.value.filter((c) => c.type === 'income'),
  expense: categories.value.filter((c) => c.type === 'expense'),
}))

async function loadCategories() {
  categoriesError.value = ''
  try {
    categories.value = (await categoriesApi.list()).categories
  } catch (e) {
    categoriesError.value = e.message
  }
}
onMounted(loadCategories)

async function addCategory() {
  formErrors.value = {}
  saving.value = true
  try {
    const { category } = await categoriesApi.create({ ...form })
    toast.success(t('settings.categoryAdded', { name: category.name }))
    form.name = ''
    loadCategories()
  } catch (e) {
    formErrors.value = e.code === 'CATEGORY_EXISTS' ? { name: e.message } : e.details || {}
    if (!Object.keys(formErrors.value).length) toast.error(e.message)
  } finally {
    saving.value = false
  }
}

async function handleLogout() {
  await logout()
  toast.success(t('session.loggedOut'))
  router.push({ name: 'login' })
}
</script>

<template>
  <PageHeader :title="t('settings.title')" />

  <div class="space-y-6 max-w-3xl">
    <section class="panel p-5" aria-labelledby="profile-title">
      <h2 id="profile-title" class="font-semibold">{{ t('settings.profile') }}</h2>
      <dl class="mt-4 grid sm:grid-cols-3 gap-4 text-sm">
        <div><dt class="text-muted">{{ t('settings.name') }}</dt><dd class="font-medium mt-0.5">{{ session.user?.name }}</dd></div>
        <div><dt class="text-muted">{{ t('settings.email') }}</dt><dd class="font-medium mt-0.5 break-all">{{ session.user?.email }}</dd></div>
        <div>
          <dt class="text-muted">{{ t('settings.memberSince') }}</dt>
          <dd class="font-medium mt-0.5">{{ session.user ? formatTimestamp(session.user.created_at) : '' }}</dd>
        </div>
      </dl>
    </section>

    <section class="panel p-5" aria-labelledby="appearance-title">
      <h2 id="appearance-title" class="font-semibold">{{ t('settings.appearance') }}</h2>
      <p class="text-sm text-muted">{{ t('settings.savedHere') }}</p>
      <div class="mt-4 grid grid-cols-3 gap-3" role="radiogroup" aria-labelledby="appearance-title">
        <button
          v-for="theme in THEMES"
          :key="theme.value"
          type="button"
          role="radio"
          :aria-checked="preference === theme.value"
          class="flex flex-col items-center gap-2 rounded-xl border p-4 text-sm font-medium transition-colors cursor-pointer"
          :class="preference === theme.value ? 'border-accent bg-accent-soft text-accent' : 'border-line hover:bg-surface-2'"
          @click="setTheme(theme.value)"
        >
          <component :is="theme.icon" class="size-5" />
          {{ theme.label }}
        </button>
      </div>
    </section>

    <section class="panel p-5" aria-labelledby="language-title">
      <h2 id="language-title" class="font-semibold">{{ t('settings.language') }}</h2>
      <p class="text-sm text-muted">{{ t('settings.savedHere') }}</p>
      <div class="mt-4 grid grid-cols-2 gap-3" role="radiogroup" aria-labelledby="language-title">
        <button
          v-for="option in LOCALES"
          :key="option.value"
          type="button"
          role="radio"
          :aria-checked="locale === option.value"
          class="rounded-xl border p-4 text-sm font-medium transition-colors cursor-pointer"
          :class="locale === option.value ? 'border-accent bg-accent-soft text-accent font-semibold' : 'border-line hover:bg-surface-2'"
          @click="setLocale(option.value)"
        >
          {{ option.label }}
        </button>
      </div>
    </section>

    <section class="panel p-5" aria-labelledby="categories-title">
      <h2 id="categories-title" class="font-semibold">{{ t('settings.categories') }}</h2>
      <p class="text-sm text-muted">{{ t('settings.categoriesHint') }}</p>

      <form class="mt-4 flex flex-col sm:flex-row gap-3 sm:items-start" novalidate @submit.prevent="addCategory">
        <div class="flex-1">
          <FormField :label="t('settings.newCategory')" for="cat-name" :error="formErrors.name">
            <input id="cat-name" v-model="form.name" class="input" maxlength="50" :placeholder="t('settings.newCategoryPlaceholder')" :class="{ 'input-error': formErrors.name }" />
          </FormField>
        </div>
        <FormField :label="t('settings.type')" for="cat-type" :error="formErrors.type">
          <select id="cat-type" v-model="form.type" class="input sm:w-36">
            <option value="expense">{{ t('common.expense') }}</option>
            <option value="income">{{ t('common.income') }}</option>
          </select>
        </FormField>
        <button type="submit" class="btn-primary sm:mt-[26px]" :disabled="saving || !form.name.trim()">
          {{ saving ? t('settings.adding') : t('settings.addCategory') }}
        </button>
      </form>

      <p v-if="categoriesError" class="text-sm text-danger mt-4" role="alert">{{ categoriesError }}</p>
      <div class="mt-6 grid sm:grid-cols-2 gap-6">
        <div v-for="(list, type) in grouped" :key="type">
          <h3 class="text-sm font-semibold mb-2">{{ type === 'income' ? t('common.income') : t('common.expenses') }}</h3>
          <ul class="divide-y divide-line border border-line rounded-xl">
            <li v-for="c in list" :key="c.id" class="flex items-center justify-between px-3 py-2 text-sm">
              {{ categoryName(c) }}
              <span v-if="c.is_system" class="text-xs text-faint">{{ t('settings.default') }}</span>
              <span v-else class="text-xs text-accent">{{ t('settings.yours') }}</span>
            </li>
          </ul>
        </div>
      </div>
    </section>

    <section class="panel p-5" aria-labelledby="session-title">
      <h2 id="session-title" class="font-semibold">{{ t('settings.session') }}</h2>
      <p class="text-sm text-muted mt-1 max-w-prose">{{ t('settings.sessionText') }}</p>
      <button class="btn-secondary mt-4" @click="handleLogout"><LogOut class="size-4" /> {{ t('nav.logout') }}</button>
    </section>
  </div>
</template>
