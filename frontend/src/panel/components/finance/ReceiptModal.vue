<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import * as M from '../../data/financeModel.js'
import { fa } from '../../data/bookingsModel.js'
import PaymentActions from './PaymentActions.vue'

const props = defineProps({ p: { type: Object, required: true }, busy: Boolean })
const emit = defineEmits(['close', 'approve', 'reject'])

const dlg = ref(null)
const onKey = (e) => { if (e.key === 'Escape') emit('close') }
onMounted(async () => { window.addEventListener('keydown', onKey); await nextTick(); dlg.value?.focus() })
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
const when = (w) => `${M.dateFa(w.dn)}${w.start != null ? ` · ${fa(String(Math.floor(w.start / 60)).padStart(2, '0'))}:${fa(String(w.start % 60).padStart(2, '0'))}` : ''}`
</script>

<template>
  <Teleport to="body">
    <div class="tm-md-back" @click.self="emit('close')">
      <section ref="dlg" class="tm-md tm-fn__md" role="dialog" aria-modal="true" tabindex="-1">
        <div class="tm-md__head">
          <h2>رسید کارت‌به‌کارت</h2>
          <button class="tm-md__x" aria-label="بستن" @click="emit('close')">×</button>
        </div>

        <div class="tm-fn__shot"><img :src="M.receiptOf(p)" alt="عکس رسید کارت‌به‌کارت" /></div>

        <div class="tm-md__person">
          <i class="tm-md__av">{{ p.client[0] }}</i>
          <div><b>{{ p.client }}</b><small dir="ltr">{{ p.phone }}</small></div>
          <i class="tm-md__pill" :class="M.PAY_PILL[p.status]">{{ M.PAY_STATUS[p.status] }}</i>
        </div>
        <div class="tm-md__grid">
          <div v-if="p.amount"><span>مبلغ تأییدشده</span><b class="tm-fn__amt">{{ M.toman(p.amount) }} تومان</b></div>
          <div v-if="p.status === 'pending'"><span>مبلغ رسید</span><b>باید حداقل به اندازه‌ی بیعانه باشد</b></div>
          <div><span>فعالیت</span><b>{{ p.item }}</b></div>
          <div><span>زمان رزرو</span><b>{{ when(p.when) }}</b></div>
          <div><span>ارسال رسید</span><b>{{ M.dateTimeFa(p.at) }}</b></div>
        </div>

        <PaymentActions v-if="p.status === 'pending'" :busy="busy" @approve="(a) => emit('approve', p.id, a)" @reject="(r) => emit('reject', p.id, r)" />
        <p v-else-if="p.status === 'rejected'" class="tm-err">دلیل رد: {{ p.reason }}</p>
      </section>
    </div>
  </Teleport>
</template>
