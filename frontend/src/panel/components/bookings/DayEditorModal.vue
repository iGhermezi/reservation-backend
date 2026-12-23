<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import * as M from '../../data/bookingsModel.js'
import { weekDays, toMin } from '../../data/scheduleRules.js'
import { monthNames } from '../../data/jalali.js'
import { GAPS, LENGTHS, REPEAT_FA, blocksOn, dayConflicts, dayOff, defaultDayOff, hitByBlock, latin, timedOn, validateDay } from '../../data/schedule.js'
import { dashboardApi } from '../../api/dashboardApi.js'
import { toast } from '../../composables/toast.js'
import NavIcon from '../layout/NavIcon.vue'

const props = defineProps({ state: { type: Object, required: true }, dn: { type: Number, required: true }, today: { type: Number, required: true } })
const emit = defineEmits(['close', 'saved', 'changed'])
const { fa, hhmm, jOf, wdOf } = M

const cfg = computed(() => props.state.cfg)
const isTimed = computed(() => cfg.value.model === 'timed')
const isCap = computed(() => cfg.value.model === 'capacity')
const fixed = computed(() => isTimed.value && cfg.value.timed.mode === 'fixed')
const mins = (v) => (v ? `${fa(v)} دقیقه` : 'ندارد')
const title = computed(() => { const j = jOf(props.dn); return `${weekDays[wdOf(props.dn)]} ${fa(j.jd)} ${monthNames[j.jm - 1]} ${fa(j.jy)}` })
const hasOverride = computed(() => !!props.state.days?.[props.dn])

const t0 = cfg.value.timed
const eff = isTimed.value ? timedOn(cfg.value, props.state.days, props.dn) : null
const form = reactive({
  work: !dayOff(cfg.value, props.state.closures, props.dn, props.state.days),
  start: eff?.start ?? '', end: eff?.end ?? '', slotDur: eff?.slotDur || 30, gap: eff?.gap ?? 0,
  dur: Object.fromEntries(cfg.value.items.map((i) => [i.name, eff?.dur?.[i.name] || 30])),
  classes: Object.fromEntries(cfg.value.items.map((it) => {
    const cl = cfg.value.capacity?.classes?.[it.name], ov = props.state.days?.[props.dn]?.classes?.[it.name]
    if (!cl) return [it.name, null]
    return [it.name, { held: typeof ov?.held === 'boolean' ? ov.held : cl.d.includes(wdOf(props.dn)), s: ov?.s ?? cl.s, e: ov?.e ?? cl.e, cap: ov?.cap ?? it.cap }]
  })),
})
const capStep = (n, v) => { const c = form.classes[n]; c.cap = Math.min(200, Math.max(1, c.cap + v)) }

function build() {
  const o = {}, defOff = defaultDayOff(cfg.value, props.state.closures, props.dn)
  if (!form.work !== defOff) o.off = !form.work
  if (!form.work) return Object.keys(o).length ? o : null
  if (isTimed.value) {
    if (form.start !== t0.start) o.start = form.start
    if (form.end !== t0.end) o.end = form.end
    if (form.gap !== (t0.gap ?? 0)) o.gap = form.gap
    if (fixed.value) { if (form.slotDur !== t0.slotDur) o.slotDur = form.slotDur }
    else {
      const dd = {}
      for (const i of cfg.value.items) if (form.dur[i.name] !== (t0.dur?.[i.name] || 30)) dd[i.name] = form.dur[i.name]
      if (Object.keys(dd).length) o.dur = dd
    }
  }
  if (isCap.value) {
    const cs = {}
    for (const it of cfg.value.items) {
      const cl = cfg.value.capacity.classes[it.name], f = form.classes[it.name], x = {}
      if (f.held !== cl.d.includes(wdOf(props.dn))) x.held = f.held
      if (f.held) {
        if (f.s !== cl.s) x.s = f.s
        if (f.e !== cl.e) x.e = f.e
        if (f.cap !== it.cap) x.cap = f.cap
      }
      if (Object.keys(x).length) cs[it.name] = x
    }
    if (Object.keys(cs).length) o.classes = cs
  }
  return Object.keys(o).length ? o : null
}
const draftDay = computed(() => build())
const issue = computed(() => validateDay(cfg.value, draftDay.value))
const conflicts = computed(() => (issue.value ? [] : dayConflicts(props.state, props.dn, draftDay.value)))
const cancel = ref(false)
const noun = computed(() => (isCap.value ? 'ثبت‌نام' : 'رزرو'))

const span = computed(() => (isTimed.value ? toMin(form.end) - toMin(form.start) : 0))
const per = (dur) => (span.value > 0 ? Math.floor((span.value + form.gap) / (dur + form.gap)) : 0)

const busy = ref(false)
async function save(reset = false) {
  if ((issue.value && !reset) || busy.value) return
  busy.value = true
  try {
    const r = await dashboardApi.setDay({ dn: props.dn, day: reset ? null : draftDay.value, cancel: !reset && cancel.value })
    toast(r.removed ? `ذخیره شد و ${fa(r.removed)} ${noun.value} لغو شد` : r.outside ? `ذخیره شد؛ ${fa(r.outside)} ${noun.value} بیرون از برنامه‌ی این روز مانده، بررسی‌شان کنید.` : reset ? 'روز به تنظیمات پیش‌فرض برگشت' : 'تنظیمات این روز ذخیره شد', r.outside ? 'warn' : 'ok')
    emit('saved')
  } catch (e) { toast(e.message, 'err') } finally { busy.value = false }
}

const showHours = ref(false)
const bd = reactive({ from: '13:00', to: '14:00', repeat: 'once', cancel: false })
const bFrom = computed(() => toMin(latin(bd.from))), bTo = computed(() => toMin(latin(bd.to)))
const bValid = computed(() => bTo.value > bFrom.value)
const bAffected = computed(() => (bValid.value ? hitByBlock(cfg.value, props.state.bookings, { dn: props.dn, from: bFrom.value, to: bTo.value, repeat: bd.repeat }).filter((x) => x.dn >= props.today).length : 0))
const dayBlocks = computed(() => blocksOn(props.state.blocks, props.dn))
const busyB = ref(false)
async function addBlock() {
  if (!bValid.value || busyB.value) return
  busyB.value = true
  try {
    const r = await dashboardApi.addBlock({ dn: props.dn, from: bFrom.value, to: bTo.value, repeat: bd.repeat, cancel: bd.cancel })
    toast(`ساعت‌ها خالی شد${r.removed ? ` و ${fa(r.removed)} ${noun.value} لغو شد` : ''}`)
    emit('changed')
  } catch (e) { toast(e.message, 'err') } finally { busyB.value = false }
}
async function removeBlock(id) { await dashboardApi.removeBlock(id); toast('ساعت‌ها دوباره آزاد شد'); emit('changed') }

const dlg = ref(null)
const onKey = (e) => { if (e.key === 'Escape') emit('close') }
onMounted(async () => { window.addEventListener('keydown', onKey); await nextTick(); dlg.value?.focus() })
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <Teleport to="body">
    <div class="tm-md-back" @click.self="emit('close')">
      <section ref="dlg" class="tm-md tm-mb tm-de" role="dialog" aria-modal="true" :aria-label="`تنظیم ${title}`" tabindex="-1">
        <div class="tm-md__head">
          <h2>{{ title }}</h2>
          <button class="tm-md__x" aria-label="بستن" @click="emit('close')">×</button>
        </div>

        <div class="tm-rule">
          <div><b>{{ form.work ? 'این روز کاری است' : 'این روز تعطیل است' }}</b><small>{{ form.work ? 'برای تعطیل کردن همین روز، خاموش کنید.' : 'برای باز کردن همین روز، روشن کنید.' }}</small></div>
          <button class="tm-switch" :class="{ on: form.work }" role="switch" :aria-checked="form.work" aria-label="روز کاری" @click="form.work = !form.work"><i /></button>
        </div>

        <template v-if="form.work">

          <template v-if="isTimed">
            <div class="tm-fl2">
              <label class="tm-in"><span>ساعت شروع</span><input v-model="form.start" type="time" dir="ltr" /></label>
              <label class="tm-in" :class="{ bad: span <= 0 }"><span>ساعت پایان</span><input v-model="form.end" type="time" dir="ltr" /></label>
            </div>
            <div class="tm-fl"><span class="tm-fl__lab">فاصله بین نوبت‌ها</span>
              <div class="tm-chips"><button v-for="g in GAPS" :key="g" class="tm-chip sm" :class="{ on: form.gap === g }" @click="form.gap = g">{{ g ? mins(g) : 'بدون فاصله' }}</button></div>
            </div>
            <div v-if="fixed" class="tm-fl"><span class="tm-fl__lab">طول هر نوبت</span>
              <div class="tm-chips"><button v-for="v in LENGTHS" :key="v" class="tm-chip sm" :class="{ on: form.slotDur === v }" @click="form.slotDur = v">{{ mins(v) }}</button></div>
            </div>
            <div v-else class="tm-fl"><span class="tm-fl__lab">مدت هر نوبت، به تفکیک فعالیت</span>
              <div class="tm-svc">
                <div v-for="it in cfg.items" :key="it.name" class="tm-svc__it">
                  <div class="tm-svc__h"><b>{{ it.name }}</b><em v-if="span > 0" :class="{ warn: per(form.dur[it.name]) < 1 }">{{ per(form.dur[it.name]) > 0 ? `حدود ${fa(per(form.dur[it.name]))} نوبت` : 'جا نمی‌شود' }}</em></div>
                  <div class="tm-chips"><button v-for="v in LENGTHS" :key="v" class="tm-chip sm" :class="{ on: form.dur[it.name] === v }" @click="form.dur[it.name] = v">{{ fa(v) }}</button></div>
                </div>
              </div>
            </div>
          </template>

          <div v-else-if="isCap" class="tm-svc">
            <div v-for="it in cfg.items" :key="it.name" class="tm-svc__it">
              <div class="tm-svc__h">
                <b>{{ it.name }}</b>
                <button class="tm-switch" :class="{ on: form.classes[it.name].held }" role="switch" :aria-checked="form.classes[it.name].held" :aria-label="`برگزاری ${it.name}`" @click="form.classes[it.name].held = !form.classes[it.name].held"><i /></button>
              </div>
              <template v-if="form.classes[it.name].held">
                <div class="tm-fl2">
                  <label class="tm-in"><span>ساعت شروع</span><input v-model="form.classes[it.name].s" type="time" dir="ltr" /></label>
                  <label class="tm-in" :class="{ bad: toMin(form.classes[it.name].e) <= toMin(form.classes[it.name].s) }"><span>ساعت پایان</span><input v-model="form.classes[it.name].e" type="time" dir="ltr" /></label>
                </div>
                <div class="tm-stepper"><span>ظرفیت این جلسه</span><button aria-label="کم" @click="capStep(it.name, -1)">−</button><b>{{ fa(form.classes[it.name].cap) }}</b><button aria-label="زیاد" @click="capStep(it.name, 1)">+</button><span>نفر</span></div>
              </template>
              <p v-else class="tm-note">این کلاس در این روز برگزار نمی‌شود.</p>
            </div>
          </div>

          <p v-else class="tm-note">برای رزرو بازه‌ای فقط کاری یا تعطیل بودن روز قابل تنظیم است.</p>
        </template>

        <div v-if="isTimed" class="tm-de__hours">
          <button class="tm-chip" :class="{ on: showHours }" :aria-expanded="showHours" @click="showHours = !showHours"><NavIcon name="clock" />تعطیلی ساعتی<em v-if="dayBlocks.length" class="tm-de__n">{{ fa(dayBlocks.length) }}</em></button>
          <div v-if="showHours" class="tm-de__box">
            <p class="tm-note">بازه‌ای را در همین روز خالی کنید (استراحت، جلسه، کار شخصی) تا کسی در آن ساعت‌ها نوبت نگیرد.</p>
            <div class="tm-fl2">
              <label class="tm-in"><span>از ساعت</span><input v-model="bd.from" type="time" dir="ltr" /></label>
              <label class="tm-in" :class="{ bad: !bValid }"><span>تا ساعت</span><input v-model="bd.to" type="time" dir="ltr" /></label>
            </div>
            <div class="tm-fl"><span class="tm-fl__lab">تکرار</span>
              <div class="tm-seg"><button v-for="(l, k) in REPEAT_FA" :key="k" :class="{ on: bd.repeat === k }" @click="bd.repeat = k">{{ l }}</button></div>
            </div>
            <label v-if="bAffected" class="tm-check"><input v-model="bd.cancel" type="checkbox" /><span>{{ fa(bAffected) }} رزرو در این بازه هست؛ لغو شود</span></label>
            <button class="tm-md__ok tm-wide" :disabled="!bValid || busyB" @click="addBlock">{{ busyB ? 'در حال ثبت…' : 'خالی کردن این ساعت‌ها' }}</button>
          </div>
          <ul v-if="dayBlocks.length" class="tm-lst">
            <li v-for="b in dayBlocks" :key="b.id"><div><b>{{ hhmm(b.from) }} تا {{ hhmm(b.to) }}</b><small>{{ REPEAT_FA[b.repeat] }}</small></div><button class="tm-md__mini no" aria-label="آزاد کردن ساعت‌ها" @click="removeBlock(b.id)"><NavIcon name="trash" /></button></li>
          </ul>
        </div>

        <label v-if="conflicts.length" class="tm-check"><input v-model="cancel" type="checkbox" /><span>{{ fa(conflicts.length) }} {{ noun }} با این تغییر بیرون از برنامه‌ی این روز می‌افتد؛ لغو شود (در غیر این صورت می‌ماند)</span></label>
        <p v-if="issue" class="tm-err" role="alert">{{ issue }}</p>

        <div class="tm-md__act">
          <button class="tm-md__ok" :disabled="!!issue || busy" @click="save(false)">{{ busy ? 'در حال ذخیره…' : 'ذخیره‌ی این روز' }}</button>
          <button v-if="hasOverride" class="tm-md__no plain" :disabled="busy" @click="save(true)">بازگشت به پیش‌فرض</button>
          <button v-else class="tm-md__no plain" @click="emit('close')">انصراف</button>
        </div>
      </section>
    </div>
  </Teleport>
</template>
