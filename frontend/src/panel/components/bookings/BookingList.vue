<script setup>
import { computed, ref, watch } from 'vue'
import * as M from '../../data/bookingsModel.js'
import { weekDays, toMin } from '../../data/scheduleRules.js'
import { monthNames } from '../../data/jalali.js'
import { latin } from '../../data/schedule.js'
import NavIcon from '../layout/NavIcon.vue'

const props = defineProps({ cfg: Object, bookings: Array, today: Number })
const emit = defineEmits(['open', 'approve', 'reject', 'approveChange', 'rejectChange'])
const { fa, hhmm, jOf, wdOf } = M

const q = ref('')
const status = ref('all')
const service = ref('')
const period = ref('upcoming')
const limit = ref(60)
const askId = ref(0)
watch([q, status, service, period], () => { limit.value = 60; askId.value = 0 })

const label = (st, item) => M.statusLabel(st, M.depositOf(props.cfg, item))
const expired = (b) => b.status === 'pending' && b.dn < props.today
const sk = (b) => (expired(b) ? 'expired' : M.statusKey(b))
const labelOf = (b) => (expired(b) ? 'منسوخ شده' : label(M.statusKey(b), b.item))
const dm = computed(() => M.depositMode(props.cfg))
const chip = (st) => (dm.value === 'mixed' ? { pending: 'در انتظار تأیید / پرداخت', confirmed: 'تأیید / تکمیل شده' }[st] : M.statusLabel(st, dm.value === 'all'))
const STATUS = computed(() => [['all', 'همه'], ['pending', chip('pending')], ['confirmed', chip('confirmed')], ['expired', 'منسوخ شده'], ...(props.cfg.deposit ? [['cancelled', M.statusLabel('cancelled')]] : [])])
const PERIODS = [['upcoming', 'از امروز به بعد'], ['today', 'امروز'], ['week', '۷ روز آینده'], ['past', 'گذشته']]
const noun = computed(() => (props.cfg.model === 'capacity' ? 'ثبت‌نام' : 'رزرو'))

const startOf = (b) => (b.start ?? (props.cfg.capacity?.classes?.[b.item] ? toMin(props.cfg.capacity.classes[b.item].s) : 0))
const timeOf = (b) => {
  if (b.start != null) return `${hhmm(b.start)} تا ${hhmm(b.end)}`
  const cl = props.cfg.capacity?.classes?.[b.item]
  return cl ? `${hhmm(toMin(cl.s))} تا ${hhmm(toMin(cl.e))}` : '—'
}
const colorOf = (name) => props.cfg.items.find((i) => i.name === name)?.color

const filtered = computed(() => {
  const t = props.today, text = latin(q.value).trim().replace(/\s/g, '')
  const list = props.bookings.filter((b) => {
    if (status.value !== 'all' && sk(b) !== status.value) return false
    if (service.value && b.item !== service.value) return false
    if (period.value === 'upcoming' && b.dn < t) return false
    if (period.value === 'today' && b.dn !== t) return false
    if (period.value === 'week' && (b.dn < t || b.dn >= t + 7)) return false
    if (period.value === 'past' && b.dn >= t) return false
    if (text && !(latin(b.client).replace(/\s/g, '').includes(text) || latin(b.phone).replace(/\s/g, '').includes(text))) return false
    return true
  })
  const dir = period.value === 'past' ? -1 : 1
  return list.sort((a, b) => dir * (a.dn - b.dn || startOf(a) - startOf(b) || a.id - b.id))
})

const groups = computed(() => {
  const out = []
  for (const b of filtered.value.slice(0, limit.value)) {
    let g = out[out.length - 1]
    if (!g || g.dn !== b.dn) { const j = jOf(b.dn); g = { dn: b.dn, title: `${weekDays[wdOf(b.dn)]} ${fa(j.jd)} ${monthNames[j.jm - 1]} ${fa(j.jy)}`, rows: [] }; out.push(g) }
    g.rows.push(b)
  }
  return out
})
const fmtReq = (r) => { const j = jOf(r.dn); return `${weekDays[wdOf(r.dn)]} ${fa(j.jd)} ${monthNames[j.jm - 1]} · ${hhmm(r.start)} تا ${hhmm(r.end)}` }
const dayTag = (dn) => (dn === props.today ? 'امروز' : dn === props.today + 1 ? 'فردا' : '')
const askDel = (id) => { if (askId.value === id) { emit('reject', id); askId.value = 0 } else askId.value = id }
</script>

<template>
  <div class="tm-bl">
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
        <button v-for="it in cfg.items" :key="it.name" class="tm-chip" :class="{ on: service === it.name }" @click="service = service === it.name ? '' : it.name">{{ it.name }}<i :style="{ background: it.color }" /></button>
      </div>
    </div>

    <p class="tm-bl__count">{{ fa(filtered.length) }} {{ noun }}</p>

    <p v-if="!filtered.length" class="tm-bl__empty">موردی با این فیلترها پیدا نشد.</p>

    <section v-for="g in groups" :key="g.dn" class="tm-grp">
      <h3><span>{{ g.title }}</span><em v-if="dayTag(g.dn)">{{ dayTag(g.dn) }}</em><small>{{ fa(g.rows.length) }}</small></h3>
      <article v-for="b in g.rows" :key="b.id" class="tm-row" :class="{ past: b.dn < today, cancel: b.status === 'cancelled', expired: expired(b) }">
        <button class="tm-row__main" @click="emit('open', b.id)">
          <i class="tm-md__pill" :class="sk(b)">{{ labelOf(b) }}</i>
          <span class="tm-row__who"><b>{{ b.client }}<em v-if="b.manual" class="tm-row__tag">دستی</em></b><small dir="ltr">{{ b.phone }}</small></span>
          <span class="tm-row__svc"><i :style="{ background: colorOf(b.item) }" />{{ b.item }}</span>
          <span class="tm-row__time">{{ timeOf(b) }}</span>
          <span class="tm-row__st"><small>وضعیت</small><i class="tm-md__pill" :class="M.statusKey(b)">{{ label(M.statusKey(b), b.item) }}</i></span>
        </button>
        <div class="tm-row__act">
          <button v-if="b.status === 'pending' && !expired(b)" class="tm-md__mini ok" @click="emit('approve', b.id)">{{ M.depositOf(cfg, b.item) ? 'ثبت پرداخت' : 'تأیید' }}</button>
          <button v-if="b.status !== 'cancelled'" class="tm-md__mini no" :class="{ sure: askId === b.id }" :aria-label="M.depositOf(cfg, b.item) ? `لغو ${noun}` : `حذف ${noun}`" @click="askDel(b.id)">
            <NavIcon v-if="askId !== b.id" name="trash" /><template v-else>مطمئنم؟</template>
          </button>
        </div>
        <div v-if="b.changeRequest" class="tm-row__chg">
          <span><b>درخواست تغییر زمان:</b> {{ fmtReq(b.changeRequest) }}<small>این ساعت در حال حاضر خالی است.</small></span>
          <button class="tm-md__mini ok" @click="emit('approveChange', b.id)">تأیید تغییر</button>
          <button class="tm-md__mini no" @click="emit('rejectChange', b.id)">رد</button>
        </div>
      </article>
    </section>

    <button v-if="filtered.length > limit" class="tm-more" @click="limit += 60">نمایش بیشتر ({{ fa(filtered.length - limit) }} مورد دیگر)</button>
  </div>
</template>
