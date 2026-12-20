<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { weekDays, toMin } from '../../data/scheduleRules.js'
import { fa } from '../../data/bookingsModel.js'
import { BREAKS, GAPS, LENGTHS } from '../../data/schedule.js'
import { dashboardApi } from '../../api/dashboardApi.js'
import { toast } from '../../composables/toast.js'

const props = defineProps({ draft: { type: Object, required: true } })
const emit = defineEmits(['saved'])

const clone = (x) => JSON.parse(JSON.stringify(x))
const model = computed(() => props.draft.bookingModel)
const items = computed(() => props.draft.items)
const mins = (v) => (v ? `${fa(v)} دقیقه` : 'ندارد')

function pick(d) {
  const o = clone({ timed: d.timed, capacity: d.capacity, rules: d.rules })
  if (o.timed) { o.timed.off ??= []; o.timed.dur ??= {}; o.timed.gap ??= 0; o.timed.slotDur ||= 30; d.items.forEach((n) => { o.timed.dur[n] ??= 30 }) }
  if (d.bookingModel === 'capacity') { o.capacity.caps ??= {}; d.items.forEach((n) => { o.capacity.caps[n] ??= 10 }) }
  return o
}
const form = reactive(pick(props.draft))
const base = ref(JSON.stringify(form))
watch(() => props.draft, (d) => { Object.assign(form, pick(d)); base.value = JSON.stringify(form) })
const dirty = computed(() => JSON.stringify(form) !== base.value)

const t = computed(() => form.timed)
const span = computed(() => (t.value ? toMin(t.value.end) - toMin(t.value.start) : 0))
const validSpan = computed(() => span.value > 0)
const per = (dur) => (validSpan.value ? Math.floor((span.value + t.value.gap) / (dur + t.value.gap)) : 0)
const toggleOff = (j) => { const o = t.value.off, i = o.indexOf(j); if (i >= 0) o.splice(i, 1); else o.push(j) }
const toggleDay = (n, j) => { const d = form.capacity.classes[n].d, i = d.indexOf(j); if (i >= 0) d.splice(i, 1); else d.push(j) }
const capStep = (n, v) => { form.capacity.caps[n] = Math.min(200, Math.max(1, (form.capacity.caps[n] ?? 10) + v)) }
const MODES = [
  ['fixed', 'نوبت‌های از پیش تعیین‌شده', 'ساعت‌ها از قبل چیده می‌شوند؛ هر نوبت پر یا خالی است.'],
  ['duration', 'رزرو بر اساس مدت فعالیت', 'فقط ساعت کاری مشخص است؛ زمان‌های خالی با مدت هر فعالیت حساب می‌شود.'],
]

const issue = computed(() => {
  if (model.value === 'timed') {
    if (!validSpan.value) return 'ساعت پایان باید بعد از ساعت شروع باشد.'
    if (t.value.off.length >= 7) return 'حداقل یک روز هفته باید کاری باشد.'
    if (t.value.mode === 'fixed' && per(t.value.slotDur) < 1) return 'طول نوبت از ساعت کاری بیشتر است.'
    if (t.value.mode !== 'fixed' && items.value.some((n) => per(t.value.dur[n]) < 1)) return 'مدت یکی از فعالیت‌ها از ساعت کاری بیشتر است.'
  } else if (model.value === 'capacity') {
    for (const n of items.value) {
      const c = form.capacity.classes[n]
      if (toMin(c.e) <= toMin(c.s)) return `ساعت پایان «${n}» باید بعد از شروعش باشد.`
      if (!c.d.length) return `برای «${n}» حداقل یک روز انتخاب کنید.`
    }
  }
  return ''
})

const busy = ref(false)
async function save() {
  if (issue.value || busy.value) return
  busy.value = true
  try {
    const r = await dashboardApi.saveSettings(clone(form))
    toast(r.outside ? `ذخیره شد؛ ${fa(r.outside)} رزرو آینده بیرون از برنامه‌ی جدید مانده، بررسی‌شان کنید.` : 'تنظیمات ذخیره شد', r.outside ? 'warn' : 'ok')
    emit('saved')
  } catch (e) { toast(e.message, 'err') } finally { busy.value = false }
}
const reset = () => { Object.assign(form, pick(props.draft)) }

const RULE_OPTS = {
  minNoticeH: [[0, 'بدون محدودیت'], [1, '۱ ساعت'], [2, '۲ ساعت'], [6, '۶ ساعت'], [12, '۱۲ ساعت'], [24, '۱ روز']],
  windowDays: [[7, '۷ روز'], [14, '۱۴ روز'], [30, '۳۰ روز'], [60, '۶۰ روز'], [90, '۹۰ روز']],
  maxPerDay: [[0, 'نامحدود'], [5, '۵'], [10, '۱۰'], [20, '۲۰'], [40, '۴۰']],
  cancelUntilH: [[0, 'لغو ممکن نیست'], [2, '۲ ساعت'], [6, '۶ ساعت'], [12, '۱۲ ساعت'], [24, '۱ روز'], [48, '۲ روز']],
}
</script>

<template>
  <div class="tm-ss">
    <p v-if="model === 'range'" class="tm-note-box">رزرو بازه‌ای (روزانه، هفتگی، ماهانه) تنظیمات زمانی ندارد. قوانین عمومی رزرو را همین‌جا می‌شود تنظیم کرد.</p>

    <section v-if="model === 'timed'" class="tm-sec">
      <h3>ساعت کاری و نوبت‌ها</h3>
      <div class="tm-opts">
        <button v-for="[id, ti, d] in MODES" :key="id" class="tm-opt" :class="{ on: t.mode === id }" :aria-pressed="t.mode === id" @click="t.mode = id"><b>{{ ti }}</b><span>{{ d }}</span></button>
      </div>
      <div class="tm-fl2">
        <label class="tm-in"><span>ساعت شروع</span><input v-model="t.start" type="time" dir="ltr" /></label>
        <label class="tm-in" :class="{ bad: !validSpan }"><span>ساعت پایان</span><input v-model="t.end" type="time" dir="ltr" /></label>
      </div>
      <div class="tm-fl"><span class="tm-fl__lab">فاصله بین نوبت‌ها</span>
        <div class="tm-chips"><button v-for="g in GAPS" :key="g" class="tm-chip" :class="{ on: t.gap === g }" @click="t.gap = g">{{ g ? mins(g) : 'بدون فاصله' }}</button></div>
      </div>
      <div v-if="t.mode === 'fixed'" class="tm-fl"><span class="tm-fl__lab">طول هر نوبت</span>
        <div class="tm-chips"><button v-for="v in LENGTHS" :key="v" class="tm-chip" :class="{ on: t.slotDur === v }" @click="t.slotDur = v">{{ mins(v) }}</button></div>
      </div>
      <div class="tm-fl"><span class="tm-fl__lab">{{ t.mode === 'fixed' ? 'مدت هر فعالیت' : 'مدت هر نوبت، به تفکیک فعالیت' }}</span>
        <div class="tm-svc">
          <div v-for="n in items" :key="n" class="tm-svc__it">
            <div class="tm-svc__h"><b>{{ n }}</b><em v-if="t.mode !== 'fixed' && validSpan" :class="{ warn: per(t.dur[n]) < 1 }">{{ per(t.dur[n]) > 0 ? `حدود ${fa(per(t.dur[n]))} نوبت در روز` : 'جا نمی‌شود' }}</em></div>
            <div class="tm-chips"><button v-for="v in LENGTHS" :key="v" class="tm-chip sm" :class="{ on: t.dur[n] === v }" @click="t.dur[n] = v">{{ fa(v) }}</button></div>
          </div>
        </div>
      </div>
      <p class="tm-hint" :class="{ err: issue }"><template v-if="issue">{{ issue }}</template><template v-else-if="t.mode === 'fixed'">ساعت کاری به <b>{{ fa(per(t.slotDur)) }} نوبت {{ fa(t.slotDur) }} دقیقه‌ای</b> در هر روز تقسیم می‌شود.</template><template v-else>مشتری فقط زمان‌های خالی را می‌بیند؛ هر فعالیت با مدت خودش چیده می‌شود.</template></p>
    </section>

    <section v-if="model === 'timed'" class="tm-sec">
      <h3>روزهای کاری هفته</h3>
      <div class="tm-days"><button v-for="(d, j) in weekDays" :key="d" class="tm-dayt" :class="{ on: !t.off.includes(j) }" :aria-pressed="!t.off.includes(j)" @click="toggleOff(j)">{{ d }}</button></div>
      <p class="tm-note">روزهای روشن کاری‌اند. برای تعطیلی یا تغییر یک روز مشخص، از «تقویم روزها» پایین همین صفحه استفاده کنید.</p>
    </section>

    <section v-if="model === 'capacity'" class="tm-sec">
      <h3>برنامه‌ی کلاس‌ها</h3>
      <div class="tm-fl"><span class="tm-fl__lab">زمان استراحت بین جلسه‌ها</span>
        <div class="tm-chips"><button v-for="b in BREAKS" :key="b" class="tm-chip" :class="{ on: form.capacity.brk === b }" @click="form.capacity.brk = b">{{ mins(b) }}</button></div>
      </div>
      <div class="tm-svc">
        <div v-for="n in items" :key="n" class="tm-svc__it">
          <div class="tm-svc__h"><b>{{ n }}</b><em>{{ fa(form.capacity.classes[n].d.length) }} روز در هفته</em></div>
          <div class="tm-fl2">
            <label class="tm-in"><span>ساعت شروع</span><input v-model="form.capacity.classes[n].s" type="time" dir="ltr" /></label>
            <label class="tm-in" :class="{ bad: toMin(form.capacity.classes[n].e) <= toMin(form.capacity.classes[n].s) }"><span>ساعت پایان</span><input v-model="form.capacity.classes[n].e" type="time" dir="ltr" /></label>
          </div>
          <div class="tm-days"><button v-for="(d, j) in weekDays" :key="d" class="tm-dayt" :class="{ on: form.capacity.classes[n].d.includes(j) }" @click="toggleDay(n, j)">{{ d }}</button></div>
          <div class="tm-stepper"><span>ظرفیت هر جلسه</span><button aria-label="کم" @click="capStep(n, -1)">−</button><b>{{ fa(form.capacity.caps[n]) }}</b><button aria-label="زیاد" @click="capStep(n, 1)">+</button><span>نفر</span></div>
        </div>
      </div>
      <p class="tm-hint" :class="{ err: issue }">{{ issue || 'برای هر کلاس ساعت، روزهای هفته و ظرفیت جدا تنظیم می‌شود.' }}</p>
    </section>

    <section class="tm-sec">
      <h3>قوانین رزرو</h3>
      <div class="tm-fl" v-for="[k, lab] in [['minNoticeH', 'حداقل زمان قبل از رزرو'], ['windowDays', 'حداکثر چند روز آینده قابل رزرو باشد'], ['maxPerDay', 'حداکثر رزرو در هر روز'], ['cancelUntilH', 'مهلت لغو توسط مشتری (تا قبل از نوبت)']]" :key="k">
        <span class="tm-fl__lab">{{ lab }}</span>
        <div class="tm-chips"><button v-for="[v, l] in RULE_OPTS[k]" :key="v" class="tm-chip" :class="{ on: form.rules[k] === v }" @click="form.rules[k] = v">{{ l }}</button></div>
      </div>
    </section>

    <Transition name="tm-bar">
      <div v-if="dirty" class="tm-savebar">
        <span>{{ issue || 'تغییرات ذخیره نشده دارید.' }}</span>
        <button class="tm-md__no plain" @click="reset">انصراف</button>
        <button class="tm-md__ok" :disabled="!!issue || busy" @click="save">{{ busy ? 'در حال ذخیره…' : 'ذخیره‌ی تغییرات' }}</button>
      </div>
    </Transition>
  </div>
</template>
