<script setup>
import { computed , ref } from 'vue'
import { useRouter } from 'vue-router'
import SetupFrame from '../../components/business/setup/SetupFrame.vue'
import ScheduleEmpty from '../../components/business/schedule/ScheduleEmpty.vue'
import { draft, pruneSchedule } from '../../stores/setupDraft.js'
import { UNITS } from '../../data/scheduleRules.js'
import '../../components/business/schedule/schedule.css'

const router = useRouter()
pruneSchedule()

const model = draft.bookingModel
const capLabel = { timed: 'ظرفیت هم‌زمان (نفر)', capacity: 'ظرفیت کلاس (نفر)' }[model] ?? 'ظرفیت هم‌زمان (تعداد)'
const priceHint = { timed: 'برای هر نوبت', capacity: 'برای هر نفر' }

const keysOf = (name) =>
  model === 'range'
    ? UNITS.filter((u) => (draft.range.units[name] ?? []).includes(u.id)).map((u) => ({ id: u.id, l: `قیمت هر ${u.label === 'ساعتی' ? 'ساعت' : u.label === 'روزانه' ? 'روز' : u.label === 'شبانه' ? 'شب' : u.label === 'هفتگی' ? 'هفته' : 'ماه'}` }))
    : [{ id: 'one', l: `قیمت (${priceHint[model] ?? 'هر مورد'})` }]

for (const n of draft.items) {
  const p = (draft.pricing[n] ??= { prices: {}, cap: 1, free: null, fee: null })
  for (const k of keysOf(n)) p.prices[k.id] ??= null
}

const fa = (n) => Number(n).toLocaleString('fa-IR')
const show = (v) => (v ? fa(v) : '')
const parse = (raw) => {
  const d = String(raw).replace(/[۰-۹]/g, (c) => '۰۱۲۳۴۵۶۷۸۹'.indexOf(c)).replace(/[٠-٩]/g, (c) => '٠١٢٣٤٥٦٧٨٩'.indexOf(c)).replace(/\D/g, '')
  return d ? Number(d) : null
}
const warn = ref('')
function money(obj, k, e) {
  if (/[-−]/.test(e.target.value)) {
    warn.value = 'قیمت نمی‌تواند منفی باشد.'
    e.target.value = show(obj[k])
    return
  }
  warn.value = ''
  obj[k] = parse(e.target.value)
  e.target.value = show(obj[k])
}
const bump = (p, d) => { p.cap = Math.max(1, (p.cap || 0) + d) }

function issueOf(n) {
  const p = draft.pricing[n]
  if (!p) return ''
  const prices = Object.values(p.prices)
  if (prices.some((v) => !(v >= 1))) return 'قیمت را وارد کنید'
  if (!(p.cap >= 1)) return 'ظرفیت را وارد کنید'
  if (p.free === null) return 'نوع رزرو (رایگان یا بیعانه) را انتخاب کنید'
  if (p.free === false) {
    if (!(p.fee >= 1)) return 'مبلغ بیعانه را وارد کنید'
    if (p.fee > Math.min(...prices)) return 'بیعانه نباید از کمترین قیمت بیشتر باشد'
  }
  return ''
}
const firstIssue = computed(() => {
  for (const n of draft.items) { const e = issueOf(n); if (e) return `${n}: ${e}.` }
  return ''
})
const ready = computed(() => draft.items.length > 0 && !firstIssue.value)
const back = () => router.push({ name: model === 'timed' ? 'business-schedule-timed' : model === 'capacity' ? 'business-schedule-capacity' : 'business-schedule-rules' })
</script>

<template>
  <SetupFrame :current="4" title="قیمت و ظرفیت" sub="برای هر مورد قیمت، ظرفیت، هزینه‌ی رزرو را مشخص کنید.">
    <div class="sc-head">
      <h2>قیمت‌گذاری و ظرفیت</h2>
      <span>هر مورد جدا</span>
    </div>

    <ScheduleEmpty v-if="!draft.items.length" />

    <template v-else>
      <div class="sc-items">
        <div v-for="(n, i) in draft.items" :key="n" class="sc-item" :class="{ bad: issueOf(n) }">
          <div class="sc-ih">
            <span class="sc-num">{{ fa(i + 1) }}</span>
            <b>{{ n }}</b>
            <em :class="{ warn: issueOf(n) }">{{ issueOf(n) ? 'ناقص' : 'کامل' }}</em>
          </div>

          <div class="sc-fg">
            <div v-for="k in keysOf(n)" :key="k.id" class="sc-fld">
              <span class="sc-fl">{{ k.l }}</span>
              <label class="pr-money">
                <input type="text" inputmode="numeric" :value="show(draft.pricing[n].prices[k.id])" placeholder="۰" @input="money(draft.pricing[n].prices, k.id, $event)" />
                <small>تومان</small>
              </label>
            </div>

            <div class="sc-fld">
              <span class="sc-fl">{{ capLabel }}</span>
              <div class="sc-nm">
                <button type="button" aria-label="بیشتر" @click="bump(draft.pricing[n], 1)">+</button>
                <input type="number" inputmode="numeric" min="1" dir="ltr" :value="draft.pricing[n].cap ?? ''" @input="draft.pricing[n].cap = $event.target.value === '' ? null : Number($event.target.value)" />
                <button type="button" aria-label="کمتر" @click="bump(draft.pricing[n], -1)">−</button>
              </div>
            </div>
          </div>

          <div class="pr-sec">
            <span class="sc-fl">رزرو کردن این مورد</span>
            <div class="sc-chips" role="radiogroup">
              <button type="button" role="radio" class="sc-chip" :class="{ on: draft.pricing[n].free === true }" :aria-checked="draft.pricing[n].free === true" @click="draft.pricing[n].free = true">رزرو رایگان است</button>
              <button type="button" role="radio" class="sc-chip" :class="{ on: draft.pricing[n].free === false }" :aria-checked="draft.pricing[n].free === false" @click="draft.pricing[n].free = false">بیعانه می‌گیرم</button>
            </div>
          </div>

          <template v-if="draft.pricing[n].free === false">
            <div class="pr-sec">
              <span class="sc-fl">مبلغ بیعانه</span>
              <label class="pr-money">
                <input type="text" inputmode="numeric" :value="show(draft.pricing[n].fee)" placeholder="۰" @input="money(draft.pricing[n], 'fee', $event)" />
                <small>تومان</small>
              </label>
            </div>
            <p class="pr-note">قانون بازپرداخت برای همه یکسان است: اگر مشتری بیش از ۲۴ ساعت مانده لغو کند ۸۵٪ بیعانه، بین ۶ تا ۲۴ ساعت ۵۰٪ و کمتر از ۶ ساعت هیچ مبلغی برنمی‌گردد.</p>
          </template>
          <p v-else-if="draft.pricing[n].free === true" class="pr-note">رزرو بدون پرداخت انجام می‌شود.</p>
        </div>
      </div>

      <p class="sc-hint" :class="{ err: warn || firstIssue }">{{ warn || firstIssue || 'قیمت و ظرفیت همه‌ی موردها کامل است.' }}</p>
    </template>

    <div class="sc-foot">
      <button type="button" class="sc-back" @click="back">بازگشت</button>
      <button type="button" class="sc-next" :disabled="!ready" @click="router.push({ name: 'business-profile' })">ادامه</button>
    </div>
  </SetupFrame>
</template>
