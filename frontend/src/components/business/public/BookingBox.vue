<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createBooking, fetchBookings, fetchFreeSlots, createRealBooking, uploadReceipt } from '../../../services/businessApi.js'
import { getAccessToken } from '../../../api/auth.js'
import { monthNames, weekShort, monthLength, firstColumn, today, stamp, parse, pretty, toGregorian, toJalali } from '../../../data/jalali.js'
import { UNITS, toMin, weekDays } from '../../../data/scheduleRules.js'

const props = defineProps({ page: { type: Object, required: true }, slug: { type: String, default: '' } })
const pg = props.page
const model = pg.bookingModel
const items = pg.items
const router = useRouter()
const route = useRoute()
const sendError = ref('')
const created = ref(null)
const remoteSlots = ref([])
// فقط وقتی صفحه از بک‌اند آمده و مدل «زمانی» است، رزرو واقعی است
const realMode = model === 'timed' && !!pg.backend
const fa = (n) => Number(n).toLocaleString('fa-IR')
const fd = (v) => String(v).replace(/\d/g, (d) => '۰۱۲۳۴۵۶۷۸۹'[d])
const money = (n) => `${fa(n)} تومان`
const hm = (m) => fd(`${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`)
const UL = { hour: 'ساعت', day: 'روز', night: 'شب', week: 'هفته', month: 'ماه' }

const T = pg.timed ?? {}
const tMode = T.mode || 'duration'
const bookings = ref([])
onMounted(async () => {
  try { bookings.value = await fetchBookings(props.slug) } catch {  }
})
const durOf = (n) => (tMode === 'fixed' ? T.slotDur || T.dur?.[n] || 30 : T.dur?.[n] || 30)
const busyAt = (date, a, b) => {
  const g = T.gap || 0
  return bookings.value.some((x) => x.date === date && a < x.e + g && b > x.s - g)
}
const t0 = today()
const nowSt = stamp(t0.y, t0.m, t0.d)
const s = reactive({ item: items[0] ?? '', unit: '', date: '', slot: '', n: 1, name: '', phone: '', sent: false, vy: t0.y, vm: t0.m })
const svc = computed(() => pg.backend?.services?.[s.item])
const providerId = computed(() => svc.value?.providers?.[0])
const pad2 = (n) => String(n).padStart(2, '0')
const isoDate = () => {
  const p = parse(s.date)
  const g = toGregorian(p.y, p.m, p.d)
  return `${g.gy}-${pad2(g.gm)}-${pad2(g.gd)}`
}
const startIso = () => `${isoDate()}T${pad2(Math.floor(+s.slot / 60))}:${pad2(+s.slot % 60)}:00+03:30`

const slotsLoading = ref(false), slotsError = ref(false)
let slotsRequest = 0
watch(() => [s.item, s.date], async () => {
  const request = ++slotsRequest // جواب درخواست‌های قدیمی نادیده گرفته می‌شود
  remoteSlots.value = []
  slotsError.value = false
  slotsLoading.value = false
  if (!realMode || !s.date || !svc.value || !providerId.value) return
  slotsLoading.value = true
  try {
    const slots = await fetchFreeSlots({ date: isoDate(), provider: providerId.value, service: svc.value.id })
    if (request === slotsRequest) remoteSlots.value = slots
  } catch {
    if (request === slotsRequest) slotsError.value = true
  } finally {
    if (request === slotsRequest) slotsLoading.value = false
  }
})
const unitsOf = (n) => (model === 'range' ? UNITS.filter((u) => (pg.range.units[n] ?? []).includes(u.id)) : [])
const units = computed(() => unitsOf(s.item))
s.unit = unitsOf(s.item)[0]?.id ?? ''

const rule = computed(() => (model === 'range' ? pg.range.rules?.[s.item]?.[s.unit] ?? {} : {}))
const pr = computed(() => pg.pricing?.[s.item] ?? { prices: {}, free: true })
const unitPrice = computed(() => pr.value.prices?.[model === 'range' ? s.unit : 'one'] ?? 0)

const addDays = (st, n) => {
  const p = parse(st)
  const g = toGregorian(p.y, p.m, p.d)
  const d = new Date(g.gy, g.gm - 1, g.gd + n)
  const j = toJalali(d.getFullYear(), d.getMonth() + 1, d.getDate())
  return stamp(j.jy, j.jm, j.jd)
}
const wdOf = (st) => {
  const p = parse(st)
  const g = toGregorian(p.y, p.m, p.d)
  return (new Date(g.gy, g.gm - 1, g.gd).getDay() + 1) % 7
}

const useCal = computed(() => model === 'timed' || (model === 'range' && ['hour', 'day', 'night'].includes(s.unit)))
const cells = computed(() => [
  ...Array.from({ length: firstColumn(s.vy, s.vm) }, () => null),
  ...Array.from({ length: monthLength(s.vy, s.vm) }, (_, i) => i + 1),
])
const holiday = (d) => model === 'timed' && (T.off ?? []).includes((firstColumn(s.vy, s.vm) + d - 1) % 7)
const isOff = (d) => stamp(s.vy, s.vm, d) < nowSt || holiday(d)
const atStart = computed(() => s.vy === t0.y && s.vm === t0.m)
function go(k) {
  let m = s.vm + k, y = s.vy
  if (m > 12) { m = 1; y++ }
  if (m < 1) { m = 12; y-- }
  s.vy = y; s.vm = m
}

const slotList = computed(() => {
  if (realMode) return remoteSlots.value.map((t) => ({ m: toMin(t), busy: false }))
  if (model === 'timed') {
    const dur = durOf(s.item), end = toMin(T.end), g = T.gap || 0
    const step = tMode === 'fixed' ? dur + g : Math.min(30, dur)
    const n = new Date(), nowMin = n.getHours() * 60 + n.getMinutes()
    const out = []
    for (let m = toMin(T.start); m + dur <= end; m += step) {
      if (s.date === nowSt && m <= nowMin) continue
      const busy = !!s.date && busyAt(s.date, m, m + dur)
      if (busy && tMode !== 'fixed') continue
      out.push({ m, busy })
    }
    return out
  }
  if (model === 'range' && s.unit === 'hour') {
    const out = []
    for (let m = toMin(rule.value.from); m + 60 <= toMin(rule.value.to); m += 60) out.push({ m, busy: false })
    return out
  }
  return []
})
const slotOk = (m) => model !== 'range' || m + s.n * 60 <= toMin(rule.value.to)

const sessions = computed(() => {
  if (model !== 'capacity') return []
  const c = pg.capacity.classes[s.item]
  const out = []
  for (let i = 0; i < 42 && out.length < 8; i++) {
    const d = addDays(nowSt, i)
    if (c?.d.includes(wdOf(d))) out.push({ d, t: `${fd(c.s)} تا ${fd(c.e)}` })
  }
  return out
})

const periods = computed(() => {
  if (model !== 'range' || !['week', 'month'].includes(s.unit)) return []
  const r = rule.value, end = r.end || addDays(nowSt, 400)
  let from = r.start && r.start > nowSt ? r.start : nowSt
  const out = []
  if (s.unit === 'week') {
    for (let d = from; d <= end && out.length < 8; d = addDays(d, 7)) out.push({ v: d, l: `از ${pretty(d)}` })
  } else {
    let { y, m } = parse(from)
    for (let i = 0; i < 8; i++) {
      const st = i === 0 ? from : stamp(y, m, 1)
      if (st > end) break
      out.push({ v: st, l: `${monthNames[m - 1]} ${fa(y).replace(/٬/g, '')}` })
      if (++m > 12) { m = 1; y++ }
    }
  }
  return out
})

const countable = computed(() => model === 'range' && (s.unit !== 'day' || rule.value.multi))
const lo = computed(() => Math.max(1, rule.value.min || 1))
const hi = computed(() => rule.value.max || { hour: 12, day: 30, night: 30, week: 12, month: 12 }[s.unit] || 1)
const bump = (k) => { s.n = Math.min(hi.value, Math.max(lo.value, s.n + k)) }

function reset() { s.date = ''; s.slot = ''; s.n = lo.value }
function pickItem(n) { s.item = n; s.unit = unitsOf(n)[0]?.id ?? ''; reset() }
function pickUnit(u) { s.unit = u; reset() }
reset()

const chosen = computed(() => {
  if (model === 'timed') return !!s.date && s.slot !== ''
  if (model === 'capacity') return s.slot !== ''
  if (['week', 'month'].includes(s.unit)) return !!s.date
  if (s.unit === 'hour') return !!s.date && s.slot !== '' && slotOk(+s.slot)
  return !!s.date
})
const total = computed(() => unitPrice.value * (countable.value ? s.n : 1))
const summary = computed(() => {
  const o = []
  if (s.date) o.push(['تاریخ', pretty(s.date)])
  if (model === 'timed' && s.slot !== '') o.push(['ساعت', `${hm(+s.slot)} تا ${hm(+s.slot + durOf(s.item))}`])
  if (model === 'capacity' && s.slot !== '') o.push(['جلسه', `${pretty(sessions.value[s.slot].d)} · ${sessions.value[s.slot].t}`])
  if (model === 'range' && s.date) {
    const r = rule.value
    if (s.unit === 'hour' && s.slot !== '') o.push(['بازه', `${hm(+s.slot)} تا ${hm(+s.slot + s.n * 60)}`])
    if (s.unit === 'day') o.push(['تحویل تا بازگشت', `${fd(r.pick)} · ${pretty(addDays(s.date, (countable.value ? s.n : 1) - 1))} ${fd(r.ret)}`])
    if (s.unit === 'night') o.push(['ورود تا خروج', `${fd(r.in)} · ${pretty(addDays(s.date, s.n))} ${fd(r.out)}`])
    if (s.unit === 'week' || s.unit === 'month') o.push(['مدت', `${fa(s.n)} ${UL[s.unit]}`])
  }
  return o
})

const digits = (v) => String(v).replace(/[۰-۹]/g, (c) => '۰۱۲۳۴۵۶۷۸۹'.indexOf(c)).replace(/[٠-٩]/g, (c) => '٠١٢٣٤٥٦٧٨٩'.indexOf(c))
const phoneOk = computed(() => /^(\+98|0)?9\d{9}$/.test(digits(s.phone).replace(/\s/g, '')))
const canSend = computed(() => chosen.value && (realMode || (s.name.trim().length > 2 && phoneOk.value)))
const modelLabel = { timed: tMode === 'fixed' ? 'نوبت‌های از پیش تعیین‌شده' : 'رزرو بر اساس مدت خدمت', range: 'رزرو بازه‌ای', capacity: 'رزرو ظرفیت‌محور' }[model]

const confirming = ref(false)
const sending = ref(false)
const receipt = ref('')

watch(() => [s.item, s.date, s.slot], () => (confirming.value = false))

async function sendReceipt(e) {
  const file = e.target.files?.[0]
  e.target.value = ''
  if (!file) return
  receipt.value = 'در حال ارسال…'
  try {
    const r = await uploadReceipt(created.value.public_id, file)
    receipt.value = r.ok ? 'رسید ارسال شد و در انتظار بررسی است.' : 'ارسال رسید ناموفق بود.'
  } catch {
    receipt.value = 'ارتباط با سرور برقرار نشد.'
  }
}

async function send() {
  sendError.value = ''
  if (realMode) {
    if (!getAccessToken()) {
      router.push({ name: 'login', query: { redirect: route.fullPath } })
      return
    }
    if (!confirming.value) {
      confirming.value = true
      return
    }
    if (sending.value) return
    sending.value = true
    try {
      const res = await createRealBooking({
        provider: providerId.value,
        service: svc.value.id,
        startAt: startIso(),
      })
      if (res.login) {
        router.push({ name: 'login', query: { redirect: route.fullPath } })
        return
      }
      if (!res.ok) { sendError.value = res.message; return }
      created.value = res.booking
      receipt.value = ''
      s.sent = true
    } catch {
      sendError.value = 'ارتباط با سرور برقرار نشد.'
    } finally {
      sending.value = false
    }
    return
  }
  const d = model === 'timed' ? durOf(s.item) : 0
  const b = { item: s.item, date: s.date, s: model === 'timed' ? +s.slot : 0, e: model === 'timed' ? +s.slot + d : 0, name: s.name.trim(), phone: s.phone.trim() }
  try { await createBooking(props.slug, b) } catch (e) { sendError.value = e.message; return }
  bookings.value.push(b)
  s.sent = true
}
</script>

<template>
  <section class="pp-card bk" id="booking">
    <div class="pp-ch"><h3>رزرو</h3><span class="pp-pill">{{ modelLabel }}</span></div>

    <div v-if="items.length > 1" class="pp-chips" role="tablist" aria-label="انتخاب مورد">
      <button v-for="n in items" :key="n" type="button" role="tab" class="pp-chip" :class="{ on: s.item === n }" :aria-selected="s.item === n" @click="pickItem(n)">{{ n }}</button>
    </div>
    <div v-if="units.length > 1" class="pp-chips" role="tablist" aria-label="نوع رزرو">
      <button v-for="u in units" :key="u.id" type="button" role="tab" class="pp-chip sm" :class="{ on: s.unit === u.id }" :aria-selected="s.unit === u.id" @click="pickUnit(u.id)">{{ u.label }}</button>
    </div>

    <div v-if="s.sent" class="bk-done">
      <svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>
      <b>درخواست رزرو {{ s.item }} ثبت شد</b>
      <template v-if="created && Number(created.deposit_amount) > 0">
        <p>برای قطعی شدن، بیعانه‌ی {{ money(Number(created.deposit_amount)) }} را واریز و عکس رسید را بفرستید.</p>
        <label class="bk-f">عکس رسید<input type="file" accept="image/*" @change="sendReceipt" /></label>
        <p v-if="receipt">{{ receipt }}</p>
      </template>
      <p v-else>رزرو شما ثبت شد.</p>
      <RouterLink v-if="created" to="/my-bookings">رزروهای من</RouterLink>
      <button type="button" class="pp-btn ghost" @click="s.sent = false; reset()">رزرو جدید</button>
    </div>

    <div v-else class="bk-grid">
      <div class="bk-l">
        <div v-if="useCal" class="bk-cal">
          <div class="bk-top">
            <button type="button" class="bk-ar" aria-label="ماه قبل" :disabled="atStart" @click="go(-1)">›</button>
            <strong>{{ monthNames[s.vm - 1] }} {{ fa(s.vy).replace(/٬/g, '') }}</strong>
            <button type="button" class="bk-ar" aria-label="ماه بعد" @click="go(1)">‹</button>
          </div>
          <div class="bk-wd"><span v-for="w in weekShort" :key="w">{{ w }}</span></div>
          <p v-if="model === 'timed' && (T.off ?? []).length" class="pp-note bk-off">تعطیل: {{ (T.off ?? []).map((j) => weekDays[j]).join('، ') }}</p>
          <div class="bk-days">
            <template v-for="(d, i) in cells" :key="i">
              <span v-if="!d" />
              <button v-else type="button" class="bk-day" :class="{ on: s.date === stamp(s.vy, s.vm, d), now: stamp(s.vy, s.vm, d) === nowSt }" :disabled="isOff(d)" @click="s.date = stamp(s.vy, s.vm, d); s.slot = ''">{{ fa(d) }}</button>
            </template>
          </div>
        </div>

        <div v-else-if="model === 'capacity'" class="bk-list">
          <p v-if="!sessions.length" class="pp-note">جلسه‌ی پیش‌رویی ثبت نشده است.</p>
          <button v-for="(x, i) in sessions" :key="x.d" type="button" class="bk-ses" :class="{ on: s.slot === i }" @click="s.slot = i">
            <span><b>{{ weekDays[wdOf(x.d)] }} {{ pretty(x.d) }}</b><small>{{ x.t }}</small></span>
            <em>{{ fa(pr.cap) }} ظرفیت خالی</em>
          </button>
        </div>

        <div v-else class="bk-list">
          <button v-for="x in periods" :key="x.v" type="button" class="bk-ses" :class="{ on: s.date === x.v }" @click="s.date = x.v">
            <span><b>{{ x.l }}</b></span><em>دارای ظرفیت</em>
          </button>
          <p v-if="!periods.length" class="pp-note">بازه‌ی قابل رزروی وجود ندارد.</p>
        </div>
      </div>

      <div class="bk-r">
        <template v-if="slotList.length || (model === 'timed' && s.date)">
          <p class="bk-t">{{ model === 'timed' ? 'نوبت‌های خالی' : 'ساعت شروع' }}</p>
          <div class="bk-slots">
            <button v-for="x in slotList" :key="x.m" type="button" class="bk-slot" :class="{ on: s.slot === x.m, busy: x.busy }" :disabled="!s.date || x.busy || !slotOk(x.m)" :title="x.busy ? 'پر شده' : ''" @click="s.slot = x.m">{{ hm(x.m) }}</button>
          </div>
          <p v-if="!s.date" class="pp-note">اول یک روز را انتخاب کنید.</p>
          <p v-else-if="slotsLoading" class="pp-note" role="status">در حال بارگذاری ساعت‌ها…</p>
          <p v-else-if="slotsError" class="pp-note" role="alert">دریافت ساعت‌ها ناموفق بود؛ صفحه را تازه کنید.</p>
          <p v-else-if="model === 'timed' && !slotList.length" class="pp-note">برای این روز نوبت خالی باقی نمانده است.</p>
          <p v-else-if="model === 'timed' && tMode === 'fixed' && slotList.some((x) => x.busy)" class="pp-note">نوبت‌های خط‌خورده پر شده‌اند.</p>
        </template>

        <div v-if="countable" class="bk-cnt">
          <span>مدت رزرو ({{ UL[s.unit] }})</span>
          <div><button type="button" aria-label="بیشتر" @click="bump(1)">+</button><b>{{ fa(s.n) }}</b><button type="button" aria-label="کمتر" @click="bump(-1)">−</button></div>
        </div>
        <p v-if="model === 'range' && s.unit === 'night' && rule.cap" class="pp-note">ظرفیت: {{ fa(rule.cap) }} نفر</p>

        <div class="bk-sum">
          <div v-for="[k, v] in summary" :key="k"><span>{{ k }}</span><b>{{ v }}</b></div>
          <div><span>هزینه</span><b>{{ unitPrice ? money(total) : '—' }}</b></div>
          <div v-if="!pr.free"><span>بیعانه</span><b>{{ money(pr.fee) }}</b></div>
          <p v-if="!pr.free" class="pp-note">بازپرداخت بیعانه در صورت لغو: بیش از ۲۴ ساعت مانده ۸۵٪، بین ۶ تا ۲۴ ساعت ۵۰٪، کمتر از ۶ ساعت هیچ.</p>
          <p v-else class="pp-note">رزرو این مورد رایگان است.</p>
        </div>
       
        <label v-if="!realMode" class="bk-f">نام و نام‌خانوادگی<input v-model="s.name" type="text" placeholder="نام شما" autocomplete="name" /></label>
        <label v-if="!realMode" class="bk-f">شماره تماس<input v-model="s.phone" type="tel" inputmode="tel" dir="ltr" placeholder="۰۹۱۲۱۲۳۴۵۶۷" autocomplete="tel" /></label>
        <p v-if="sendError" class="pp-note">{{ sendError }}</p>
        <p v-if="confirming" class="pp-note">اطلاعات بالا را بررسی کنید و دوباره دکمه را بزنید.</p>
        <button type="button" class="pp-btn" :disabled="!canSend || sending" @click="send">{{ confirming ? 'تأیید نهایی' : 'ثبت درخواست رزرو' }}</button>
      </div>
    </div>
  </section>
</template>
