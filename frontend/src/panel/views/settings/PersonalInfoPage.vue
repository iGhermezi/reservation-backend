<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { dashboardApi } from '../../api/dashboardApi.js'
import { latin } from '../../data/schedule.js'
import { toast } from '../../composables/toast.js'
import { t } from '../../i18n.js'
import NavIcon from '../../components/layout/NavIcon.vue'
import OwnerInfoForm from '../../components/settings/OwnerInfoForm.vue'

const pick = (a) => ({ first: a.first, last: a.last, mobile: a.mobile, email: a.email })

const ready = ref(false)
const busy = ref(false)
const tried = ref(false)
const saved = ref(null)
const form = reactive({ first: '', last: '', mobile: '', email: '' })

onMounted(async () => {
  saved.value = await dashboardApi.getAccount()
  Object.assign(form, pick(saved.value))
  ready.value = true
})

const errors = computed(() => ({
  first: form.first.trim() ? '' : t('p.e.first'),
  last: form.last.trim() ? '' : t('p.e.last'),
  mobile: /^09\d{9}$/.test(latin(form.mobile).replace(/\s/g, '')) ? '' : t('p.e.mobile'),
  email: !form.email.trim() || /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(form.email.trim()) ? '' : t('p.e.email'),
}))
const invalid = computed(() => Object.values(errors.value).some(Boolean))
const dirty = computed(() => saved.value && Object.entries(pick(saved.value)).some(([k, v]) => String(form[k]).trim() !== String(v)))
const show = (key) => tried.value && errors.value[key]

function cancel() {
  Object.assign(form, pick(saved.value))
  tried.value = false
}

async function save() {
  tried.value = true
  if (invalid.value) return
  busy.value = true
  try {
    saved.value = await dashboardApi.saveAccount({ ...form })
    Object.assign(form, pick(saved.value))
    tried.value = false
    toast(t('p.saved'))
  } catch (e) {
    toast(e.message, 'err')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <p v-if="!ready" class="tm-load">{{ t('common.loading') }}</p>
  <section v-else class="tm-card tm-glass tm-glow tm-mg">
    <RouterLink to="/settings" class="tm-st__back"><NavIcon name="chevr" />{{ t('common.back') }}</RouterLink>
    <div class="tm-card__head"><h2 class="tm-card__title">{{ t('p.title') }}</h2></div>

    <div class="tm-fl2 tm-st__form">
      <label class="tm-in" :class="{ bad: show('first') }"><span>{{ t('p.first') }}</span><input v-model="form.first" autocomplete="given-name" /><small v-if="show('first')" class="tm-st__e">{{ errors.first }}</small></label>
      <label class="tm-in" :class="{ bad: show('last') }"><span>{{ t('p.last') }}</span><input v-model="form.last" autocomplete="family-name" /><small v-if="show('last')" class="tm-st__e">{{ errors.last }}</small></label>
      <label class="tm-in" :class="{ bad: show('mobile') }"><span>{{ t('p.mobile') }}</span><input v-model="form.mobile" dir="ltr" inputmode="tel" autocomplete="tel" /><small v-if="show('mobile')" class="tm-st__e">{{ errors.mobile }}</small></label>
      <label class="tm-in" :class="{ bad: show('email') }"><span>{{ t('p.emailOpt') }}</span><input v-model="form.email" type="email" dir="ltr" autocomplete="email" /><small v-if="show('email')" class="tm-st__e">{{ errors.email }}</small></label>
    </div>

    <div class="tm-savebar tm-savebar--page" role="region">
      <span :class="{ err: tried && invalid }">{{ tried && invalid ? Object.values(errors).find(Boolean) : '' }}</span>
      <button class="tm-md__no plain" :disabled="!dirty || busy" @click="cancel">{{ t('common.cancel') }}</button>
      <button class="tm-md__ok" :disabled="!dirty || busy" @click="save">{{ busy ? t('common.saving') : t('common.save') }}</button>
    </div>
  </section>
  <OwnerInfoForm v-if="ready" />
</template>
