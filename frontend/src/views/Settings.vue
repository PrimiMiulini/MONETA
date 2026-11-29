<script setup>
import { LogOut, Monitor, Moon, Sun } from 'lucide-vue-next'
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

import FormField from '@/components/FormField.vue'
import PageHeader from '@/components/PageHeader.vue'
import { useTheme } from '@/composables/useTheme'
import { useToast } from '@/composables/useToast'
import { logout, session } from '@/services/auth'
import { categoriesApi } from '@/services/finance'
import { formatTimestamp } from '@/utils/format'

const router = useRouter()
const toast = useToast()
const { preference, setTheme } = useTheme()

const THEMES = [
  { value: 'light', label: 'Light', icon: Sun },
  { value: 'dark', label: 'Dark', icon: Moon },
  { value: 'system', label: 'Match device', icon: Monitor },
]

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
    toast.success(`Category "${category.name}" added.`)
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
  toast.success('You are logged out.')
  router.push({ name: 'login' })
}
</script>

<template>
  <PageHeader title="Settings" />

  <div class="space-y-6 max-w-3xl">
    <section class="panel p-5" aria-labelledby="profile-title">
      <h2 id="profile-title" class="font-semibold">Profile</h2>
      <dl class="mt-4 grid sm:grid-cols-3 gap-4 text-sm">
        <div><dt class="text-muted">Name</dt><dd class="font-medium mt-0.5">{{ session.user?.name }}</dd></div>
        <div><dt class="text-muted">Email</dt><dd class="font-medium mt-0.5 break-all">{{ session.user?.email }}</dd></div>
        <div>
          <dt class="text-muted">Member since</dt>
          <dd class="font-medium mt-0.5">{{ session.user ? formatTimestamp(session.user.created_at) : '' }}</dd>
        </div>
      </dl>
    </section>

    <section class="panel p-5" aria-labelledby="appearance-title">
      <h2 id="appearance-title" class="font-semibold">Appearance</h2>
      <p class="text-sm text-muted">Saved on this device.</p>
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

    <section class="panel p-5" aria-labelledby="categories-title">
      <h2 id="categories-title" class="font-semibold">Categories</h2>
      <p class="text-sm text-muted">Default categories are shared by everyone. Ones you add are only visible to you.</p>

      <form class="mt-4 flex flex-col sm:flex-row gap-3 sm:items-start" novalidate @submit.prevent="addCategory">
        <div class="flex-1">
          <FormField label="New category" for="cat-name" :error="formErrors.name">
            <input id="cat-name" v-model="form.name" class="input" maxlength="50" placeholder="e.g. Subscriptions" :class="{ 'input-error': formErrors.name }" />
          </FormField>
        </div>
        <FormField label="Type" for="cat-type" :error="formErrors.type">
          <select id="cat-type" v-model="form.type" class="input sm:w-36">
            <option value="expense">Expense</option>
            <option value="income">Income</option>
          </select>
        </FormField>
        <button type="submit" class="btn-primary sm:mt-[26px]" :disabled="saving || !form.name.trim()">
          {{ saving ? 'Adding…' : 'Add category' }}
        </button>
      </form>

      <p v-if="categoriesError" class="text-sm text-danger mt-4" role="alert">{{ categoriesError }}</p>
      <div class="mt-6 grid sm:grid-cols-2 gap-6">
        <div v-for="(list, type) in grouped" :key="type">
          <h3 class="text-sm font-semibold mb-2">{{ type === 'income' ? 'Income' : 'Expenses' }}</h3>
          <ul class="divide-y divide-line border border-line rounded-xl">
            <li v-for="c in list" :key="c.id" class="flex items-center justify-between px-3 py-2 text-sm">
              {{ c.name }}
              <span v-if="c.is_system" class="text-xs text-faint">Default</span>
              <span v-else class="text-xs text-accent">Yours</span>
            </li>
          </ul>
        </div>
      </div>
    </section>

    <section class="panel p-5" aria-labelledby="session-title">
      <h2 id="session-title" class="font-semibold">Session</h2>
      <p class="text-sm text-muted mt-1 max-w-prose">
        You stay logged in for 30 minutes at a time. Logging out ends the session on the server too, so a copied login
        can't be reused.
      </p>
      <button class="btn-secondary mt-4" @click="handleLogout"><LogOut class="size-4" /> Log out</button>
    </section>
  </div>
</template>
