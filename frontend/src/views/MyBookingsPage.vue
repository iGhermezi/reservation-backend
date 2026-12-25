<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import JalaliDateField from '../components/business/schedule/JalaliDateField.vue'
import '../components/business/schedule/schedule.css'
import { parse, toGregorian, today, stamp } from '../data/jalali.js'
import { fetchMyBookings, fetchReceipts, uploadReceipt, cancelBooking, rescheduleBooking } from '../services/businessApi.js'

const router = useRouter()
const list = ref([])
const loading = ref(true)
const error = ref('')
const busy = ref('')
const notes = ref({}) // public_id -> پیام
const reasons = ref({}) // public_id -> دلیل رد رسید
const moving = ref('')
const date = ref('')
const time = ref('')
const t = today()
const minDate = stamp(t.y, t.m, t.d)

const STATUS = {
  held: 'منتظر پرداخت بیعانه',
  pending_review: 'رسید در انتظار بررسی',
  awaiting_reupload: 'رسید را دوباره بفرستید',
  confirmed: 'تأیید شده',
  cancelled: 'لغو شده',
  expired: 'منقضی شده',
  completed: 'انجام شده',
  no_show: 'عدم حضور',
}
const active = (b) => ['held', 'pending_review', 'awaiting_reupload', 'confirmed'].includes(b.status)
const needsReceipt = (b) => ['held', 'awaiting_reupload'].includes(b.status) && Number(b.deposit_amount) > 0
const money = (n) => `${Number(n).toLocaleString('fa-IR')} تومان`
const when = (iso) =>
  new Date(iso).toLocaleString('fa-IR', { dateStyle: 'full', timeStyle: 'short', timeZone: 'Asia/Tehran' })

async function load() {
  error.value = ''
  try {
    const all = []
    for (let page = 1; ; page++) {
      const data = await fetchMyBookings(page)
      if (data.login) return router.replace({ name: 'login', query: { redirect: '/my-bookings' } })
      all.push(...data.results)
      if (!data.next) break
    }
    list.value = all
    for (const b of all.filter((x) => x.status === 'awaiting_reupload')) {
      const receipts = await fetchReceipts(b.public_id)
      reasons.value[b.public_id] = receipts.filter((r) => r.rejection_reason).at(-1)?.rejection_reason ?? ''
    }
  } catch {
    error.value = 'دریافت رزروها ناموفق بود.'
  } finally {
    loading.value = false
  }
}
onMounted(load)

async function run(id, request, done, fail) {
  if (busy.value) return
  busy.value = id
  notes.value[id] = ''
  try {
    const r = await request()
    notes.value[id] = r.ok ? done : r.status === 409 ? 'این نوبت خالی نیست.' : fail
    if (r.ok) {
      moving.value = ''
      await load()
    }
  } catch {
    notes.value[id] = 'ارتباط با سرور برقرار نشد.'
  } finally {
    busy.value = ''
  }
}

function sendReceipt(b, e) {
  const file = e.target.files?.[0]
  e.target.value = ''
  if (file) run(b.public_id, () => uploadReceipt(b.public_id, file), 'رسید ارسال شد.', 'ارسال رسید ناموفق بود.')
}

function cancel(b) {
  const rule = 'بازپرداخت بیعانه: بالای ۲۴ ساعت مانده ۸۵٪، بین ۶ تا ۲۴ ساعت ۵۰٪، کمتر از ۶ ساعت صفر.'
  if (!confirm(`این رزرو لغو شود؟\n${rule}`)) return
  run(b.public_id, () => cancelBooking(b.public_id), 'رزرو لغو شد.', 'لغو این رزرو ممکن نیست.')
}

function openMove(id) {
  moving.value = moving.value === id ? '' : id
  date.value = ''
  time.value = ''
}

function move(b) {
  const p = parse(date.value)
  const g = toGregorian(p.y, p.m, p.d)
  const pad = (n) => String(n).padStart(2, '0')
  const startAt = `${g.gy}-${pad(g.gm)}-${pad(g.gd)}T${time.value}:00+03:30`
  run(b.public_id, () => rescheduleBooking(b.public_id, startAt), 'زمان رزرو تغییر کرد.', 'این زمان قابل انتخاب نیست.')
}
</script>

<template>
  <section class="mb">
    <h1>رزروهای من</h1>
    <p v-if="loading">در حال بارگذاری…</p>
    <p v-else-if="error">{{ error }}</p>
    <p v-else-if="!list.length">هنوز رزروی ندارید.</p>

    <article v-for="b in list" :key="b.public_id" class="mb-card">
      <header>
        <h2>{{ b.business_name }}</h2>
        <span class="mb-status">{{ STATUS[b.status] ?? b.status }}</span>
      </header>
      <p>{{ b.service_name }} · {{ b.provider_display_name }}</p>
      <p>{{ when(b.start_at) }}</p>
      <p v-if="Number(b.deposit_amount) > 0">بیعانه: {{ money(b.deposit_amount) }}</p>
      <p v-if="b.refund_amount != null">مبلغ بازپرداخت: {{ money(b.refund_amount) }}</p>
      <p v-if="reasons[b.public_id]">دلیل رد رسید: {{ reasons[b.public_id] }}</p>

      <label v-if="needsReceipt(b)">عکس رسید
        <input type="file" accept="image/*" :disabled="!!busy" @change="sendReceipt(b, $event)" />
      </label>

      <div v-if="active(b)" class="mb-actions">
        <button type="button" :disabled="!!busy" @click="openMove(b.public_id)">تغییر زمان</button>
        <button type="button" :disabled="!!busy" @click="cancel(b)">لغو رزرو</button>
      </div>

      <div v-if="moving === b.public_id" class="mb-move">
        <JalaliDateField v-model="date" label="تاریخ جدید" :min="minDate" />
        <label>ساعت جدید<input v-model="time" type="time" /></label>
        <button type="button" :disabled="!date || !time || !!busy" @click="move(b)">ثبت زمان جدید</button>
      </div>

      <p v-if="notes[b.public_id]" role="status">{{ notes[b.public_id] }}</p>
    </article>
  </section>
</template>

<style scoped>
.mb { max-width: 640px; margin: 0 auto; padding: 120px 16px 64px; color: var(--text-main); --gold-2: var(--gold-soft); --ink: var(--bg-deep); }
.mb-card { margin-top: 16px; padding: 18px; border: 1px solid var(--line); border-radius: var(--radius-md); display: grid; gap: 8px; }
.mb-card header { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
.mb-card h2 { font-size: 18px; }
.mb-status { color: var(--gold); font-size: 13px; }
.mb-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.mb-move { display: grid; gap: 8px; }
button { padding: 8px 16px; border: 1px solid var(--line); border-radius: var(--radius-pill); background: transparent; color: inherit; font: inherit; cursor: pointer; }
button:disabled { opacity: 0.5; cursor: default; }
input[type='time'] { margin-inline-start: 8px; }
</style>
