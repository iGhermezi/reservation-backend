<script setup>
import { computed, ref } from 'vue'
import * as F from '../../data/financeModel.js'
import { fa, hhmm } from '../../data/bookingsModel.js'
import NavIcon from '../layout/NavIcon.vue'
import PaymentActions from './PaymentActions.vue'

const props = defineProps({ payments: Array, busyId: Number })
const emit = defineEmits(['open', 'approve', 'reject'])

const list = computed(() => props.payments.filter((p) => p.status === 'pending').sort((a, b) => F.stamp(a.at) - F.stamp(b.at)))
const when = (w) => `${F.dateFa(w.dn)}${w.start != null ? ` · ${hhmm(w.start)}` : ''}`
</script>

<template>
  <p v-if="!list.length" class="tm-bl__empty">پرداخت در انتظار تأییدی وجود ندارد.</p>
  <div v-else class="tm-fn__grid">
    <article v-for="p in list" :key="p.id" class="tm-fn__card">
      <button class="tm-fn__thumb" :aria-label="`مشاهده رسید ${p.client}`" @click="emit('open', p.id)">
        <img :src="F.receiptOf(p)" alt="" loading="lazy" />
        <span><NavIcon name="eye" />مشاهده‌ی رسید</span>
      </button>
      <div class="tm-fn__body">
        <div class="tm-fn__who">
          <i class="tm-md__av sm">{{ p.client[0] }}</i>
          <span><b>{{ p.client }}</b><small dir="ltr">{{ p.phone }}</small></span>
        </div>
        <div v-if="p.amount" class="tm-fn__amount"><span>مبلغ بیعانه</span><b>{{ F.toman(p.amount) }}<small>تومان</small></b></div>
        <dl class="tm-fn__kv">
          <div><dt>فعالیت</dt><dd>{{ p.item }}</dd></div>
          <div><dt>زمان رزرو</dt><dd>{{ when(p.when) }}</dd></div>
          <div><dt>ارسال رسید</dt><dd>{{ F.dateTimeFa(p.at) }}</dd></div>
        </dl>
        <PaymentActions :busy="busyId === p.id" @approve="(a) => emit('approve', p.id, a)" @reject="(r) => emit('reject', p.id, r)" />
      </div>
    </article>
  </div>
</template>
