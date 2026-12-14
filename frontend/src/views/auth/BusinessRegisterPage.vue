<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AuthShell from '../../components/auth/AuthShell.vue'
import { registerBusiness } from '../../api/auth'
import { normalizePhone } from '../../utils/phone.js'

const route = useRoute()
const router = useRouter()

const ownerName = ref('')
const businessName = ref('')
const phone = ref(normalizePhone(route.query.phone ?? ''))
const loading = ref(false)
const error = ref('')

function onPhoneInput(e) {
  phone.value = normalizePhone(e.target.value)
  e.target.value = phone.value
}

async function submit() {
  error.value = ''

  if (!ownerName.value.trim()) return (error.value = 'نام و نام خانوادگی صاحب کسب‌وکار را وارد کنید.')
  if (!businessName.value.trim()) return (error.value = 'نام تجاری کسب‌وکار را وارد کنید.')
  if (!/^09\d{9}$/.test(phone.value)) return (error.value = 'شماره تلفن معتبر نیست (مثال: 09123456789).')

  loading.value = true
  try {
    await registerBusiness({
      owner_name: ownerName.value.trim(),
      business_name: businessName.value.trim(),
      phone: phone.value,
      username: route.query.username || undefined,
    })
    router.push({ name: 'verify-code', query: { mode: 'business', phone: phone.value } })
  } catch {
    error.value = 'ثبت‌نام انجام نشد، دوباره تلاش کنید.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthShell>
    <div class="auth-head">
      <h1 class="auth-title">ثبت‌نام کسب‌وکار</h1>
      <p class="auth-sub">اطلاعات خود را وارد کنید تا حساب شما ساخته شود</p>
    </div>

    <form class="auth-form" novalidate @submit.prevent="submit">
      <div class="auth-field">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" /><circle cx="12" cy="7" r="4" />
        </svg>
        <input v-model="ownerName" class="auth-input" type="text" autocomplete="name" placeholder="نام و نام خانوادگی صاحب کسب‌وکار" />
      </div>

      <div class="auth-field">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M3 21h18M5 21V7l7-4 7 4v14M9 21v-6h6v6" />
        </svg>
        <input v-model="businessName" class="auth-input" type="text" autocomplete="organization" placeholder="نام تجاری کسب‌وکار" />
      </div>

      <div class="auth-field">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <rect x="7" y="2" width="10" height="20" rx="2" /><path d="M11 18h2" />
        </svg>
        <input :value="phone" class="auth-input ltr" type="tel" inputmode="numeric" autocomplete="tel" placeholder="شماره تلفن" @input="onPhoneInput" />
      </div>

      <p v-if="error" class="auth-error">{{ error }}</p>

      <button class="auth-btn" type="submit" :disabled="loading">
        <span v-if="loading" class="auth-spinner" />
        <template v-else>ارسال کد تایید</template>
      </button>
    </form>

    <div class="auth-divider">یا</div>

    <p class="auth-hint">
      قبلاً ثبت‌نام کرده‌اید؟
      <router-link :to="{ name: 'login' }">ورود</router-link>
    </p>
  </AuthShell>
</template>
