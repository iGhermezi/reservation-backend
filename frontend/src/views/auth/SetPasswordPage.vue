<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import AuthShell from '../../components/auth/AuthShell.vue'
import { setPassword } from '../../api/auth'

const router = useRouter()

const password = ref('')
const passwordConfirm = ref('')
const loading = ref(false)
const error = ref('')

async function submit() {
  error.value = ''

  if (password.value.length < 8) return (error.value = 'رمز عبور باید حداقل ۸ کاراکتر باشد.')
  if (password.value !== passwordConfirm.value) return (error.value = 'رمز عبور و تکرار آن یکسان نیست.')

  loading.value = true
  try {
    await setPassword(password.value, passwordConfirm.value)
     router.push({ name: 'business-steps', params: { step: 1 } })
  } catch (e) {
    error.value = e.message || 'تعیین رمز انجام نشد، دوباره تلاش کنید.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthShell>
    <div class="auth-head">
      <h1 class="auth-title">تعیین رمز عبور</h1>
      <p class="auth-sub">برای ورودهای بعدی یک رمز عبور انتخاب کنید</p>
    </div>

    <form class="auth-form" novalidate @submit.prevent="submit">
      <div class="auth-field">
        <input v-model="password" class="auth-input ltr" type="password" autocomplete="new-password" placeholder="رمز عبور" />
      </div>

      <div class="auth-field">
        <input v-model="passwordConfirm" class="auth-input ltr" type="password" autocomplete="new-password" placeholder="تکرار رمز عبور" />
      </div>

      <p v-if="error" class="auth-error">{{ error }}</p>

      <button class="auth-btn" type="submit" :disabled="loading">
        <span v-if="loading" class="auth-spinner" />
        <template v-else>ثبت رمز عبور</template>
      </button>
    </form>
  </AuthShell>
</template>