<script setup>

import { ref, computed, watch, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AuthShell from '../../components/auth/AuthShell.vue'
import { requestOtp, login, logout } from '../../api/auth'
import { apiFetch } from '../../api/http'
import { normalizePhone } from '../../utils/phone'

const route = useRoute()
const router = useRouter()

const routeMode = () => (route.name === 'business-login' || route.query.mode === 'business' ? 'business' : 'user')
const mode = ref(routeMode())
const phone = ref('')
const password = ref('')
const showPassword = ref(false)
const loading = ref(false)
const error = ref('')

const isBusiness = computed(() => mode.value === 'business')

const dir = ref('fwd')
const moving = ref(false)
let movingTimer = 0
let heightTimer = 0
const wrapEl = ref(null)

function setMode(m) {
  if (m === mode.value) return
  dir.value = m === 'business' ? 'fwd' : 'back'
  mode.value = m
  error.value = ''
  moving.value = false
  clearTimeout(movingTimer)
  requestAnimationFrame(() => {
    moving.value = true
    movingTimer = setTimeout(() => (moving.value = false), 700)
  })
}

// هر دو آدرس /login و /business/login همین صفحه‌اند
watch(() => route.fullPath, () => setMode(routeMode()))

function onBeforeLeave(el) {
  clearTimeout(heightTimer)
  if (wrapEl.value) wrapEl.value.style.height = el.offsetHeight + 'px'
}

function onEnter(el) {
  requestAnimationFrame(() => {
    if (wrapEl.value) wrapEl.value.style.height = el.offsetHeight + 'px'
  })
}

function onAfterEnter() {
  heightTimer = setTimeout(() => {
    if (wrapEl.value) wrapEl.value.style.height = ''
  }, 560)
}

onBeforeUnmount(() => {
  clearTimeout(movingTimer)
  clearTimeout(heightTimer)
})

function onPhoneInput(e) {
  phone.value = normalizePhone(e.target.value)
  e.target.value = phone.value
}

async function submitUser() {
  if (!/^09\d{9}$/.test(phone.value)) {
    error.value = 'شماره موبایل معتبر نیست.'
    return
  }

  await requestOtp(phone.value)

  router.push({
    name: 'verify-code',
    query: { mode: 'user', phone: phone.value, redirect: route.query.redirect }
  })
}

async function submitBusiness() {
  if (!/^09\d{9}$/.test(phone.value) || !password.value) {
    error.value = 'شماره موبایل و رمز عبور را وارد کنید.'
    return
  }

  try {
    await login(phone.value, password.value)
  } catch (e) {
    if (e.status === 400 || e.status === 401) {
      throw new Error('حساب کاربری با این شماره و رمز پیدا نشد.')
    }
    throw e
  }

  if (route.query.redirect) {
    router.push(route.query.redirect)
    return
  }

  const r = await apiFetch('/v1/businesses/')
  if (!r.ok) throw new Error('دریافت اطلاعات کسب‌وکار ممکن نشد.')
  const data = await r.json()
  const list = data.results ?? data

  if (!list.length) {
    logout()
    throw new Error('شما حساب کاربری کسب‌وکار ندارید.')
  }

  localStorage.setItem('taima_business_id', String(list[0].id))
  // پنل یک اپ جداست، پس صفحه کامل عوض می‌شود
  window.location.assign(`${import.meta.env.BASE_URL}panel/`)
}

async function submit() {
  error.value = ''
  loading.value = true

  try {
    if (isBusiness.value) {
      await submitBusiness()
    } else {
      await submitUser()
    }
  } catch (e) {
    error.value = e.message || 'ارتباط با سرور برقرار نشد.'
  } finally {
    loading.value = false
  }
}

</script>

<template>
  <AuthShell>
    <div class="auth-head">
      <p class="auth-sub">برای ادامه وارد حساب خود شوید</p>
    </div>

    <div
      class="tabs"
      role="tablist"
      :class="{ moving, business: isBusiness }"
      :style="{ '--i': isBusiness ? 1 : 0 }"
    >
      <span class="trail" aria-hidden="true" />
      <span class="pill" aria-hidden="true" />

      <button
        type="button"
        role="tab"
        class="tab"
        :class="{ active: !isBusiness }"
        :aria-selected="!isBusiness"
        @click="setMode('user')"
      >
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" /><circle cx="12" cy="7" r="4" />
        </svg>
        <span>ورود</span>
      </button>
      <button
        type="button"
        role="tab"
        class="tab"
        :class="{ active: isBusiness }"
        :aria-selected="isBusiness"
        @click="setMode('business')"
      >
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M3 9l1.5-5h15L21 9" /><path d="M4 9v11h16V9" /><path d="M9 20v-6h6v6" />
        </svg>
        <span>ورود کسب‌وکار</span>
      </button>
    </div>

    <div ref="wrapEl" class="panel-wrap">
      <Transition
        :name="dir === 'fwd' ? 'slide-fwd' : 'slide-back'"
        mode="out-in"
        @before-leave="onBeforeLeave"
        @enter="onEnter"
        @after-enter="onAfterEnter"
      >
        <div v-if="isBusiness" key="business" class="panel">
          <form class="auth-form" novalidate @submit.prevent="submit">
            <div class="auth-field">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" /><circle cx="12" cy="7" r="4" />
              </svg>
              <input
                :value="phone"
                class="auth-input ltr"
                type="tel"
                inputmode="numeric"
                autocomplete="tel"
                placeholder="شماره موبایل"
                @input="onPhoneInput"
              />
            </div>

            <div class="auth-field">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <rect x="4" y="11" width="16" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4" />
              </svg>
              <input
                v-model="password"
                class="auth-input ltr pw"
                :type="showPassword ? 'text' : 'password'"
                autocomplete="current-password"
                placeholder="رمز عبور"
              />
              <button
                type="button"
                class="toggle"
                :aria-label="showPassword ? 'پنهان کردن رمز' : 'نمایش رمز'"
                @click="showPassword = !showPassword"
              >
                <svg v-if="!showPassword" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" />
                </svg>
                <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M17.94 17.94A10.9 10.9 0 0 1 12 19c-6.5 0-10-7-10-7a18.5 18.5 0 0 1 5.06-5.94M9.9 4.24A10.9 10.9 0 0 1 12 5c6.5 0 10 7 10 7a18.5 18.5 0 0 1-2.16 3.19M1 1l22 22" />
                </svg>
              </button>
            </div>

            <p v-if="error" class="auth-error">{{ error }}</p>

            <button class="auth-btn" type="submit" :disabled="loading">
              <span v-if="loading" class="auth-spinner" />
              <template v-else>ورود</template>
            </button>
          </form>

          <div class="auth-divider">یا</div>
          <p class="auth-hint">
            حساب کاربری ندارید؟
            <router-link :to="{ name: 'business-register' }">ثبت‌نام کسب‌وکار</router-link>
          </p>
        </div>

        <div v-else key="user" class="panel">
          <form class="auth-form" novalidate @submit.prevent="submit">
            <div class="auth-field">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <rect x="7" y="2" width="10" height="20" rx="2" /><path d="M11 18h2" />
              </svg>
              <input
                :value="phone"
                class="auth-input ltr"
                type="tel"
                inputmode="numeric"
                autocomplete="tel"
                placeholder="شماره موبایل"
                @input="onPhoneInput"
              />
            </div>

            <p v-if="error" class="auth-error">{{ error }}</p>

            <button class="auth-btn" type="submit" :disabled="loading">
              <span v-if="loading" class="auth-spinner" />
              <template v-else>ارسال کد تایید</template>
            </button>
          </form>
        </div>
      </Transition>
    </div>
  </AuthShell>
</template>

<style scoped>
.tabs {
  --gap: 0.3rem;
  position: relative;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--gap);
  padding: var(--gap);
  margin-bottom: 1.1rem;
  border-radius: 1.1rem;
  background: rgba(10, 14, 30, 0.42);
  border: 1px solid rgba(255, 236, 200, 0.14);
  box-shadow: inset 0 2px 8px rgba(0, 0, 0, 0.25);
}

.pill,
.trail {
  position: absolute;
  top: var(--gap);
  bottom: var(--gap);
  inset-inline-start: var(--gap);
  width: calc((100% - 3 * var(--gap)) / 2);
  border-radius: 0.8rem;
  pointer-events: none;
  transform: translateX(calc(var(--i) * -1 * (100% + var(--gap))));
}
.pill {
  overflow: hidden;
  background: linear-gradient(135deg, #fbe9bd 0%, #f0c36a 55%, #e0a23a 100%);
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.7),
    0 6px 18px -4px rgba(232, 176, 75, 0.6);
  transition: transform 0.6s cubic-bezier(0.34, 1.5, 0.5, 1);
}
.trail {
  background: #e8b04b;
  filter: blur(14px);
  opacity: 0.45;
  transition: transform 0.95s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.pill::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(105deg, transparent 30%, rgba(255, 255, 255, 0.75) 50%, transparent 70%);
  transform: translateX(-130%);
}
.tabs.moving .pill {
  animation: squash 0.6s ease;
}
.tabs.moving .pill::after {
  animation: shine 0.7s ease;
}
@keyframes squash {
  0% { scale: 1 1; }
  35% { scale: 1.16 0.9; }
  70% { scale: 0.98 1.04; }
  100% { scale: 1 1; }
}
@keyframes shine {
  to { transform: translateX(130%); }
}

.tab {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.4rem;
  height: 2.6rem;
  border: 0;
  border-radius: 0.8rem;
  cursor: pointer;
  font: inherit;
  font-size: 0.85rem;
  font-weight: 700;
  background: transparent;
  text-shadow: none;
  color: rgba(255, 255, 255, 0.5);
  transition: color 0.35s ease;
}
.tab svg {
  width: 1.05rem;
  height: 1.05rem;
  transition: transform 0.5s cubic-bezier(0.34, 1.6, 0.5, 1);
}
.tab:hover:not(.active) {
  color: rgba(255, 255, 255, 0.85);
}
.tab.active {
  color: #1a2036;
}
.tab.active svg {
  transform: scale(1.15) rotate(-6deg);
}

.panel-wrap {
  overflow: hidden;
  margin: -6px;
  box-sizing: border-box;
  transition: height 0.5s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.panel {
  padding: 6px;
}

.slide-fwd-leave-active,
.slide-back-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease, filter 0.18s ease;
}
.slide-fwd-enter-active,
.slide-back-enter-active {
  transition: opacity 0.4s ease, transform 0.55s cubic-bezier(0.2, 0.9, 0.25, 1), filter 0.4s ease;
}
.slide-fwd-leave-to { opacity: 0; transform: translateX(28px); filter: blur(5px); }
.slide-fwd-enter-from { opacity: 0; transform: translateX(-28px); filter: blur(5px); }
.slide-back-leave-to { opacity: 0; transform: translateX(-28px); filter: blur(5px); }
.slide-back-enter-from { opacity: 0; transform: translateX(28px); filter: blur(5px); }

.slide-fwd-enter-active .auth-form > *,
.slide-back-enter-active .auth-form > * {
  animation: field-in 0.55s cubic-bezier(0.2, 0.9, 0.25, 1) both;
}
.slide-fwd-enter-active .auth-form > :nth-child(2),
.slide-back-enter-active .auth-form > :nth-child(2) { animation-delay: 0.06s; }
.slide-fwd-enter-active .auth-form > :nth-child(3),
.slide-back-enter-active .auth-form > :nth-child(3) { animation-delay: 0.12s; }
.slide-fwd-enter-active .auth-form > :nth-child(4),
.slide-back-enter-active .auth-form > :nth-child(4) { animation-delay: 0.18s; }
@keyframes field-in {
  from { opacity: 0; transform: translateY(10px); }
}

.auth-input.pw {
  padding-left: 2.8rem;
}
.toggle {
  position: absolute;
  left: 0.8rem;
  display: flex;
  padding: 0.2rem;
  border: 0;
  background: none;
  cursor: pointer;
  color: rgba(255, 255, 255, 0.5);
  transition: color 0.3s;
}
.toggle:hover {
  color: #f3cf86;
}
.toggle svg {
  position: static;
  transform: none;
  width: 1.1rem;
  height: 1.1rem;
  color: inherit;
}

@media (min-width: 900px) {
  .tabs {
    background: linear-gradient(180deg, rgba(255, 255, 255, 0.55), rgba(255, 248, 236, 0.3));
    border-color: rgba(255, 255, 255, 0.9);
    backdrop-filter: blur(16px) saturate(1.6);
    -webkit-backdrop-filter: blur(16px) saturate(1.6);
    box-shadow:
      inset 0 1px 0 #fff,
      inset 0 -10px 16px -14px rgba(201, 154, 85, 0.45),
      inset 0 0 0 1px rgba(201, 154, 85, 0.14),
      0 12px 24px -18px rgba(70, 48, 16, 0.4);
  }
  .tab { color: rgba(26, 32, 54, 0.5); }
  .tab:hover:not(.active) { color: rgba(26, 32, 54, 0.85); }
  .toggle { color: rgba(26, 32, 54, 0.4); z-index: 3; }
  .toggle:hover { color: #a87420; }
}

@media (prefers-reduced-motion: reduce) {
  .pill, .trail, .tab svg, .panel-wrap { transition: none; }
  .tabs.moving .pill, .tabs.moving .pill::after { animation: none; }
  .slide-fwd-enter-active .auth-form > *,
  .slide-back-enter-active .auth-form > * { animation: none; }
}
</style>