<script setup>
import { computed, ref, watch } from 'vue'
import * as F from '../../data/financeModel.js'
import { fa } from '../../data/bookingsModel.js'
import { latin } from '../../data/schedule.js'
import NavIcon from '../layout/NavIcon.vue'
import CountUp from '../dashboard/CountUp.vue'

const props = defineProps({ cfg: Object, payments: Array, today: Number })
const emit = defineEmits(['open'])

const q = ref('')
const status = ref('all')
const service = ref('')
const period = ref('all')
const limit = ref(60)
watch([q, status, service, period], () => { limit.value = 60 })

const STATUS = [['all', 'همه'], ['approved', F.PAY_STATUS.approved], ['pending', F.PAY_STATUS.pending], ['rejected', F.PAY_STATUS.rejected]]
const PERIODS = [['all', 'همه'], ['today', 'امروز'], ['week', '۷ روز اخیر'], ['month', '۳۰ روز اخیر']]
const items = computed(() => props.cfg.items.filter((i) => i.deposit))

const sum = (l) => l.reduce((t, p) => t + p.amount, 0)
const done = computed(() => props.payments.filter((p) => p.status === 'approved'))
const cnt = (s) => props.payments.filter((p) => p.status === s).length

const filtered = computed(() => {
  const t = props.today, text = latin(q.value).trim().replace(/\s/g, '')
  return props.payments
    .filter((p) => {
      if (status.value !== 'all' && p.status !== status.value) return false
      if (service.value && p.item !== service.value) return false
      const d = p.at.dn
      if (period.value === 'today' && d !== t) return false
      if (period.value === 'week' && d < t - 6) return false
      if (period.value === 'month' && d < t - 29) return false
      if (text && !(latin(p.client).replace(/\s/g, '').includes(text) || latin(p.phone).replace(/\s/g, '').includes(text))) return false
      return true
    })
    .sort((a, b) => F.stamp(b.at) - F.stamp(a.at))
})
const total = computed(() => sum(filtered.value.filter((p) => p.status === 'approved')))

function exportCsv() {
  const head = ['نام', 'موبایل', 'فعالیت', 'مبلغ (تومان)', 'تاریخ ارسال رسید', 'ساعت', 'وضعیت', 'دلیل رد']
  const rows = filtered.value.map((p) => [p.client, latin(p.phone), p.item, p.amount, F.dateLatin(p.at.dn), latin(F.dateTimeFa(p.at).split('·')[1].trim()), F.PAY_STATUS[p.status], p.reason ?? ''])
  const csv = [head, ...rows].map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(',')).join('\r\n')
  const url = URL.createObjectURL(new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8' }))
  const a = Object.assign(document.createElement('a'), { href: url, download: 'taima-transactions.csv' })
  document.body.append(a); a.click(); a.remove(); URL.revokeObjectURL(url)
}
</script>

<template>
  <div class="tm-bl">
    <div class="tm-stats tm-fn__kpi">
      <div class="tm-stat tm-glass tm-glow" :style="{ '--i': 0 }">
        <i class="tm-stat__ic"><NavIcon name="card" /></i>
        <div><span>جمع بیعانه‌های دریافت‌شده</span><b>{{ F.toman(sum(done)) }}<small>تومان</small></b></div>
      </div>
      <div class="tm-stat tm-glass tm-glow" :style="{ '--i': 1 }">
        <i class="tm-stat__ic"><NavIcon name="checkcircle" /></i>
        <div><span>تراکنش تأییدشده</span><b><CountUp :value="cnt('approved')" /></b></div>
      </div>
      <div class="tm-stat tm-glass tm-glow" :style="{ '--i': 2 }">
        <i class="tm-stat__ic"><NavIcon name="clock" /></i>
        <div><span>در انتظار تأیید</span><b><CountUp :value="cnt('pending')" /></b></div>
      </div>
      <div class="tm-stat tm-glass tm-glow" :style="{ '--i': 3 }">
        <i class="tm-stat__ic"><NavIcon name="ban" /></i>
        <div><span>رسید ردشده</span><b><CountUp :value="cnt('rejected')" /></b></div>
      </div>
    </div>

    <div class="tm-bl__bar">
      <label class="tm-search"><NavIcon name="search" /><input v-model="q" type="search" placeholder="جستجوی نام یا شماره موبایل" /></label>
      <div class="tm-chips" role="group" aria-label="وضعیت">
        <button v-for="[k, l] in STATUS" :key="k" class="tm-chip" :class="{ on: status === k }" @click="status = k">{{ l }}</button>
      </div>
    </div>
    <div class="tm-bl__bar">
      <div class="tm-chips" role="group" aria-label="بازه">
        <button v-for="[k, l] in PERIODS" :key="k" class="tm-chip" :class="{ on: period === k }" @click="period = k">{{ l }}</button>
      </div>
      <div class="tm-chips" role="group" aria-label="فعالیت">
        <button class="tm-chip" :class="{ on: !service }" @click="service = ''">همه‌ی فعالیت‌ها</button>
        <button v-for="it in items" :key="it.name" class="tm-chip" :class="{ on: service === it.name }" @click="service = service === it.name ? '' : it.name">{{ it.name }}<i :style="{ background: it.color }" /></button>
      </div>
    </div>

    <div class="tm-fn__sum">
      <span>{{ fa(filtered.length) }} تراکنش · جمع تأییدشده‌ها: <b>{{ F.toman(total) }} تومان</b></span>
      <button class="tm-md__mini" :disabled="!filtered.length" @click="exportCsv"><NavIcon name="download" />خروجی CSV</button>
    </div>

    <p v-if="!filtered.length" class="tm-bl__empty">تراکنشی با این فیلترها پیدا نشد.</p>

    <div v-else class="tm-fn__list">
      <article v-for="p in filtered.slice(0, limit)" :key="p.id" class="tm-row tm-fn__row">
        <button class="tm-fn__main" @click="emit('open', p.id)">
          <i class="tm-md__av sm">{{ p.client[0] }}</i>
          <span class="tm-row__who"><b>{{ p.client }}</b><small dir="ltr">{{ p.phone }}</small></span>
          <span class="tm-row__svc"><i :style="{ background: cfg.items.find((i) => i.name === p.item)?.color }" />{{ p.item }}</span>
          <span class="tm-fn__money">{{ F.toman(p.amount) }}<small>تومان</small></span>
          <span class="tm-row__time">{{ F.dateTimeFa(p.at) }}</span>
          <span class="tm-row__st"><i class="tm-md__pill" :class="F.PAY_PILL[p.status]">{{ F.PAY_STATUS[p.status] }}</i></span>
        </button>
      </article>
    </div>

    <button v-if="filtered.length > limit" class="tm-more" @click="limit += 60">نمایش بیشتر ({{ fa(filtered.length - limit) }} مورد دیگر)</button>
  </div>
</template>
