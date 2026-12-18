<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import AuthShell from '../../components/auth/AuthShell.vue'
import { createBusiness, getPendingBusiness } from '../../api/auth'

const router = useRouter()

const pending = getPendingBusiness()
const name = ref(pending?.name ?? '')
const city = ref('')
const slug = ref('biz-' + Date.now().toString(36))
const loading = ref(false)
const error = ref('')

async function submit() {
  error.value = ''

  if (!name.value.trim()) return (error.value = 'نام کسب‌وکار را وارد کنید.')
  if (!city.value.trim()) return (error.value = 'شهر را وارد کنید.')
  if (!/^[-a-zA-Z0-9_]+$/.test(slug.value)) {
    return (error.value = 'آدرس صفحه فقط می‌تواند حروف انگلیسی، عدد، - و _ باشد.')
  }

  loading.value = true
  try {
    await createBusiness({
      name: name.value.trim(),
      slug: slug.value.trim(),
      city: city.value.trim(),
    })
    sessionStorage.removeItem('taima_pending_business')
    router.push({ name: 'home' })
  } catch (e) {
    error.value = e.message || 'ساخت کسب‌وکار انجام نشد، دوباره تلاش کنید.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthShell>
    <div class="auth-head">
      <h1 class="auth-title">اطلاعات کسب‌وکار</h1>
      <p class="auth-sub">آخرین قدم برای ساخت صفحهٔ کسب‌وکار شما</p>
    </div>

    <form class="auth-form" novalidate @submit.prevent="submit">
      <div class="auth-field">
        <input v-model="name" class="auth-input" type="text" placeholder="نام کسب‌وکار" />
      </div>

      <div class="auth-field">
        <input v-model="city" class="auth-input" type="text" placeholder="شهر" />
      </div>

      <div class="auth-field">
        <input v-model="slug" class="auth-input ltr" type="text" placeholder="آدرس صفحه (انگلیسی)" />
      </div>

      <p v-if="error" class="auth-error">{{ error }}</p>

      <button class="auth-btn" type="submit" :disabled="loading">
        <span v-if="loading" class="auth-spinner" />
        <template v-else>ساخت کسب‌وکار</template>
      </button>
    </form>
  </AuthShell>
</template>