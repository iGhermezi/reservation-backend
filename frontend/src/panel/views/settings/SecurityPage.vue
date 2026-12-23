<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { dashboardApi } from '../../api/dashboardApi.js'
import { toast } from '../../composables/toast.js'
import { t } from '../../i18n.js'
import NavIcon from '../../components/layout/NavIcon.vue'

const f = reactive({ cur: '', next: '', rep: '' })
const showPass = ref(false), busy = ref(false), tried = ref(false), serverErr = ref('')
const two = ref(false), twoReady = ref(false)
onMounted(async () => { two.value = (await dashboardApi.getAccount()).twoStep; twoReady.value = true })

const score = computed(() => {
  const p = f.next
  let s = 0
  if (p.length >= 8) s++
  if (p.length >= 12) s++
  if (/[A-Za-z\u0600-\u06FF]/.test(p) && /\d/.test(p)) s++
  if (/[^A-Za-z0-9\u0600-\u06FF]/.test(p) || (/[a-z]/.test(p) && /[A-Z]/.test(p))) s++
  return Math.min(s, 3)
})
const level = computed(() => (f.next ? ['s.weak', 's.weak', 's.mid', 's.strong'][score.value] : ''))

const err = computed(() => {
  if (!f.cur) return ['cur', t('s.e.cur')]
  if (f.next.length < 8) return ['next', t('s.e.len')]
  if (!/[A-Za-z\u0600-\u06FF]/.test(f.next) || !/\d/.test(f.next.replace(/[۰-۹]/g, (d) => '0'))) return ['next', t('s.e.mix')]
  if (f.next === f.cur) return ['next', t('s.e.same')]
  if (f.rep !== f.next) return ['rep', t('s.e.rep')]
  return null
})
const on = (k) => tried.value && err.value?.[0] === k

async function change() {
  tried.value = true; serverErr.value = ''
  if (err.value) return
  busy.value = true
  try { await dashboardApi.changePassword({ current: f.cur, next: f.next }); Object.assign(f, { cur: '', next: '', rep: '' }); tried.value = false; toast(t('s.done')) }
  catch (e) { serverErr.value = t(`s.e.${e.message === 'same' ? 'same' : 'cur'}`) } finally { busy.value = false }
}
async function toggleTwo() {
  const next = !two.value
  two.value = next
  try { await dashboardApi.setTwoStep(next); toast(t(next ? 's.two.on' : 's.two.off')) } catch (e) { two.value = !next; toast(e.message, 'err') }
}
</script>

<template>
  <section class="tm-card tm-glass tm-glow tm-mg">
    <RouterLink to="/settings" class="tm-st__back"><NavIcon name="chevr" />{{ t('common.back') }}</RouterLink>
    <div class="tm-card__head"><h2 class="tm-card__title">{{ t('s.title') }}</h2></div>

    <div class="tm-sec">
      <h3 class="tm-st__h">{{ t('s.pass') }}</h3>
      <div class="tm-st__pw">
        <label class="tm-in" :class="{ bad: on('cur') }"><span>{{ t('s.cur') }}</span><input v-model="f.cur" :type="showPass ? 'text' : 'password'" dir="ltr" autocomplete="current-password" /><small v-if="on('cur')" class="tm-st__e">{{ err[1] }}</small></label>
        <label class="tm-in" :class="{ bad: on('next') }"><span>{{ t('s.new') }}</span><input v-model="f.next" :type="showPass ? 'text' : 'password'" dir="ltr" autocomplete="new-password" /><small v-if="on('next')" class="tm-st__e">{{ err[1] }}</small><small v-else class="tm-st__h">{{ t('s.rule') }}</small></label>
        <div v-if="f.next" class="tm-st__meter" :data-l="score" role="img" :aria-label="t(level)"><i /><i /><i /><em>{{ t(level) }}</em></div>
        <label class="tm-in" :class="{ bad: on('rep') }"><span>{{ t('s.rep') }}</span><input v-model="f.rep" :type="showPass ? 'text' : 'password'" dir="ltr" autocomplete="new-password" /><small v-if="on('rep')" class="tm-st__e">{{ err[1] }}</small></label>
      </div>
      <p v-if="serverErr" class="tm-err">{{ serverErr }}</p>
      <div class="tm-st__row">
        <button class="tm-md__mini" type="button" @click="showPass = !showPass"><NavIcon name="eye" />{{ showPass ? t('s.hide') : t('s.show') }}</button>
        <button class="tm-md__ok tm-st__btn" :disabled="busy" @click="change">{{ busy ? t('common.saving') : t('s.change') }}</button>
      </div>
    </div>

    <div class="tm-sec tm-st__switch">
      <div><h3 class="tm-st__h">{{ t('s.two') }}</h3><p class="tm-st__p">{{ t('s.two.d') }}</p></div>
      <button class="tm-toggle" :class="{ on: two }" role="switch" :aria-checked="two" :aria-label="t('s.two')" :disabled="!twoReady" @click="toggleTwo"><i /></button>
    </div>
  </section>
</template>
