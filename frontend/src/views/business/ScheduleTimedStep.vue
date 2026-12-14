<script setup>
import { computed, watchEffect } from 'vue'
import { useRouter } from 'vue-router'
import SetupFrame from '../../components/business/setup/SetupFrame.vue'
import ScheduleEmpty from '../../components/business/schedule/ScheduleEmpty.vue'
import { draft, pruneSchedule } from '../../stores/setupDraft.js'
import { toMin, weekDays } from '../../data/scheduleRules.js'
import '../../components/business/schedule/schedule.css'

const router = useRouter()

pruneSchedule()
const t = draft.timed
const gaps = [0, 5, 10, 15]
const lengths = [15, 20, 30, 45, 60, 90]

draft.items.forEach((n) => { t.dur[n] ??= 30 })

const fa = (n) => Number(n).toLocaleString('fa-IR')
const mins = (v) => (v ? `${fa(v)} دقیقه` : 'ندارد')

const span = computed(() => toMin(t.end) - toMin(t.start))
const validSpan = computed(() => span.value > 0)
const perDay = (n) => (validSpan.value ? Math.floor((span.value + t.gap) / (t.dur[n] + t.gap)) : 0)
t.off ??= [6]
t.mode ??= ''
const durSet = computed(() => [...new Set(draft.items.map((n) => t.dur[n]))].sort((a, b) => a - b))
watchEffect(() => { if (!durSet.value.includes(t.slotDur)) t.slotDur = t.dur[draft.items[0]] ?? 30 })
const slotsPerDay = computed(() => (validSpan.value ? Math.floor((span.value + t.gap) / (t.slotDur + t.gap)) : 0))
const toggleOff = (j) => { const at = t.off.indexOf(j); if (at >= 0) t.off.splice(at, 1); else t.off.push(j) }
const MODES = [
  ['fixed', 'نوبت‌های از پیش تعیین‌شده', 'مناسب مطب، مشاور و روان‌شناس. ساعت‌های نوبت از قبل چیده می‌شود و هر نوبت پر یا خالی است؛ مشتری فقط نوبت‌های خالی را انتخاب می‌کند.'],
  ['duration', 'رزرو بر اساس مدت خدمت', 'مناسب آرایشگاه، سالن زیبایی و تعمیرگاه. فقط ساعت کاری را می‌دهید؛ سیستم با توجه به مدت هر خدمت، زمان‌های خالی را حساب می‌کند.'],
]
const ready = computed(() =>
  draft.items.length > 0 && validSpan.value && !!t.mode && t.off.length < 7 &&
  (t.mode === 'fixed' ? slotsPerDay.value > 0 : draft.items.every((n) => perDay(n) > 0)),
)
const issue = computed(() => {
  if (!t.mode) return 'نوع نوبت‌دهی را انتخاب کنید.'
  if (!validSpan.value) return 'ساعت پایان باید بعد از ساعت شروع باشد.'
  if (t.off.length >= 7) return 'حداقل یک روز هفته باید کاری باشد.'
  if (t.mode === 'fixed' && slotsPerDay.value < 1) return 'طول نوبت از ساعت کاری بیشتر است؛ کمترش کنید.'
  if (t.mode === 'duration' && !ready.value) return 'مدت یکی از خدمت‌ها از ساعت کاری بیشتر است؛ مدتش را کمتر کنید.'
  return ''
})
</script>

<template>
  <SetupFrame
    :current="3"
    title="نوبت‌هایتان را بچینید"
    sub="ساعت کاری و فاصله‌ی نوبت‌ها را بگویید، بعد برای هر خدمت جدا مدتش را مشخص کنید."
  >
    <div class="sc-head">
      <h2>نوبت‌دهی زمانی</h2>
      <span>ساعت کاری و طول نوبت</span>
    </div>

    <ScheduleEmpty v-if="!draft.items.length" />

    <template v-else>
      <div class="sc-field">
        <span class="sc-lab">نوع نوبت‌دهی</span>
        <div class="pr-opts" role="radiogroup" aria-label="نوع نوبت‌دهی">
          <button v-for="[id, ti, d] in MODES" :key="id" type="button" role="radio" class="pr-opt" :class="{ on: t.mode === id }" :aria-checked="t.mode === id" @click="t.mode = id">
            <b>{{ ti }}</b><span>{{ d }}</span>
          </button>
        </div>
      </div>

      <div class="sc-pair">
        <label class="sc-tin">
          <span>ساعت شروع</span>
          <input v-model="t.start" type="time" dir="ltr" />
        </label>
        <label class="sc-tin" :class="{ bad: !validSpan }">
          <span>ساعت پایان</span>
          <input v-model="t.end" type="time" dir="ltr" />
        </label>
      </div>

      <div class="sc-field">
        <span class="sc-lab">فاصله بین نوبت‌ها</span>
        <div class="sc-chips" role="radiogroup" aria-label="فاصله بین نوبت‌ها">
          <button
            v-for="g in gaps" :key="g" type="button" role="radio"
            class="sc-chip" :class="{ on: t.gap === g }" :aria-checked="t.gap === g"
            @click="t.gap = g"
          >{{ g ? mins(g) : 'بدون فاصله' }}</button>
        </div>
      </div>

      <div class="sc-field">
        <span class="sc-lab">روزهای تعطیل هفته</span>
        <div class="sc-days" role="group" aria-label="روزهای تعطیل">
          <button v-for="(d, j) in weekDays" :key="d" type="button" class="sc-day" :class="{ on: t.off.includes(j) }" :aria-pressed="t.off.includes(j)" @click="toggleOff(j)">{{ d }}</button>
        </div>
        <p class="pr-note">روزهای انتخاب‌شده برای مشتری بسته نمایش داده می‌شود.</p>
      </div>

      <div class="sc-field">
        <span class="sc-lab">{{ t.mode === 'fixed' ? 'مدت زمان هر خدمت' : 'مدت زمان هر نوبت، به تفکیک خدمت' }}</span>
        <div class="sc-items">
          <div v-for="(n, i) in draft.items" :key="n" class="sc-item">
            <div class="sc-ih">
              <span class="sc-num">{{ fa(i + 1) }}</span>
              <b>{{ n }}</b>
              <em v-if="validSpan && t.mode !== 'fixed'" :class="{ warn: perDay(n) < 1 }">
                {{ perDay(n) > 0 ? `حدود ${fa(perDay(n))} نوبت در روز` : 'در ساعت کاری جا نمی‌شود' }}
              </em>
            </div>
            <div class="sc-chips" role="radiogroup" :aria-label="`مدت ${n}`">
              <button
                v-for="v in lengths" :key="v" type="button" role="radio"
                class="sc-chip" :class="{ on: t.dur[n] === v }" :aria-checked="t.dur[n] === v"
                @click="t.dur[n] = v"
              >{{ mins(v) }}</button>
            </div>
          </div>
        </div>
      </div>

      <div v-if="t.mode === 'fixed'" class="sc-field">
        <span class="sc-lab">طول هر نوبت (پیش‌فرض)</span>
        <div class="sc-chips" role="radiogroup" aria-label="طول هر نوبت">
          <button v-for="v in durSet" :key="v" type="button" role="radio" class="sc-chip" :class="{ on: t.slotDur === v }" :aria-checked="t.slotDur === v" @click="t.slotDur = v">{{ mins(v) }}</button>
        </div>
        <p class="pr-note">ساعت کاری با همین طول به نوبت تقسیم می‌شود. اگر خدمتی نوبت متفاوتی داشت، بعداً از پنل تنظیمش می‌کنید.</p>
      </div>

      <p class="sc-hint" :class="{ err: issue }">
        <template v-if="issue">{{ issue }}</template>
        <template v-else-if="t.mode === 'fixed'">ساعت کاری به <b>{{ fa(slotsPerDay) }} نوبت {{ fa(t.slotDur) }} دقیقه‌ای</b> در هر روز تقسیم می‌شود.</template>
        <template v-else>مشتری فقط زمان‌های <b>خالی</b> را می‌بیند؛ هر خدمت با مدت خودش در ساعت کاری چیده می‌شود.</template>
      </p>
    </template>

    <div class="sc-foot">
      <button type="button" class="sc-back" @click="router.push({ name: 'business-schedule' })">بازگشت</button>
      <button type="button" class="sc-next" :disabled="!ready" @click="router.push({ name: 'business-pricing' })">ادامه</button>
    </div>
  </SetupFrame>
</template>
