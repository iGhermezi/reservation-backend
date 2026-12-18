<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AuthShell from '../../components/auth/AuthShell.vue'
import SigilOtpField from '../../components/auth/SigilOtpField.vue'
import { verifyOtp, requestOtp } from '../../api/auth.js'

const CODE_LENGTH = 6
const RESEND_SECONDS = 60

const route = useRoute()
const router = useRouter()

const phone = computed(() => String(route.query.phone ?? ''))
const mode = computed(() => String(route.query.mode ?? 'user'))

const otp = ref(null)
const seconds = ref(RESEND_SECONDS)
const resendError = ref('')
let timer = null
let redirectTimer = null

function startTimer() {
  seconds.value = RESEND_SECONDS
  clearInterval(timer)
  timer = setInterval(() => {
    if (--seconds.value <= 0) clearInterval(timer)
  }, 1000)
}

onMounted(() => {
  if (!phone.value) router.replace({ name: 'login' })
  else startTimer()
})

onUnmounted(() => {
  clearInterval(timer)
  clearTimeout(redirectTimer)
})

async function verify(code) {
  try {
    await verifyOtp(phone.value, code)
  } catch (e) {
    throw new Error(
      e.status === 400 || e.status === 401
        ? 'کد وارد شده اشتباه است.'
        : 'ارتباط با سرور برقرار نشد، دوباره تلاش کنید.',
    )
  }
}

function onVerified() {
  clearInterval(timer)
  redirectTimer = setTimeout(() => {
    router.push(
      route.query.redirect ||
        (mode.value === 'business'
          ? { name: 'set-password' }
          : '/'),
    )
  }, 2200)
}

async function resend() {
  if (seconds.value > 0) return

  resendError.value = ''

  try {
    await requestOtp(phone.value)
    startTimer()
    otp.value?.reset(true)
  } catch {
    resendError.value = 'ارسال مجدد انجام نشد.'
  }
}
</script>

<template>
  <AuthShell>
    <SigilOtpField
      ref="otp"
      :length="CODE_LENGTH"
      :destination="phone"
      :verify="verify"
      @verified="onVerified"
    >
      <template #footer>
        <p class="auth-hint">
          <button v-if="seconds <= 0" type="button" @click="resend">
            ارسال مجدد کد
          </button>
          <template v-else>
            ارسال مجدد کد تا {{ seconds }} ثانیه دیگر
          </template>
          ·
          <router-link :to="{ name: 'login' }">تغییر شماره</router-link>
          <template v-if="resendError">
            <br />{{ resendError }}
          </template>
        </p>
      </template>
    </SigilOtpField>
  </AuthShell>
</template>