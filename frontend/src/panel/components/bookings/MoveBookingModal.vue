<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import * as M from '../../data/bookingsModel.js'
import { weekDays } from '../../data/scheduleRules.js'
import { monthNames } from '../../data/jalali.js'
import { capSession, dayOff, freeStarts, validateMove, wholeDayClosure } from '../../data/schedule.js'
import { dashboardApi } from '../../api/dashboardApi.js'
import { toast } from '../../composables/toast.js'
import YearCalendar from '../dashboard/YearCalendar.vue'
import NavIcon from '../layout/NavIcon.vue'

const props = defineProps({
  state: { type: Object, required: true },
  booking: { type: Object, required: true },
  today: { type: Number, required: true },
})
const emit = defineEmits(['close', 'moved'])
const { fa, hhmm, jOf, wdOf } = M

const b = props.booking
const cfg = computed(() => props.state.cfg)
const isCap = computed(() => cfg.value.model === 'capacity')
const f = reactive({ item: b.item, dn: b.dn, start: b.start ?? null })
const calOpen = ref(false)
const busy = ref(false)
const error = ref('')

const now = () => { const n = new Date(); return { dn: props.today, min: n.getHours() * 60 + n.getMinutes() } }
const fmt = (n) => { const j = jOf(n); return `${weekDays[wdOf(n)]} ${fa(j.jd)} ${monthNames[j.jm - 1]} ${fa(j.jy)}` }

const rest = computed(() => ({ ...props.state, bookings: props.state.bookings.filter((x) => x.id !== b.id) }))
const closed = computed(() => (isCap.value ? null : dayOff(cfg.value, props.state.closures, f.dn, props.state.days) ? (wholeDayClosure(props.state.closures, f.dn)?.reason || 'تعطیل') : null))
const starts = computed(() => (isCap.value ? [] : freeStarts(rest.value, f.item, f.dn, now())))
const ses = computed(() => (isCap.value ? capSession(rest.value, f.item, f.dn) : null))
watch(() => [f.item, f.dn], () => { f.start = null; error.value = '' })

const chosen = computed(() => starts.value.find((s) => s.start === f.start))
const changed = computed(() => f.item !== b.item || f.dn !== b.dn || (!isCap.value && f.start !== b.start))
const canSubmit = computed(() => changed.value && (isCap.value ? !!ses.value && !ses.value.closed && ses.value.free > 0 : !!chosen.value))
const isCur = (s) => f.item === b.item && f.dn === b.dn && s.start === b.start

const step = (n) => { if (f.dn + n >= props.today) f.dn += n }
async function submit() {
  error.value = ''
  const inp = { id: b.id, item: f.item, dn: f.dn, start: chosen.value?.start, end: chosen.value?.end }
  const msg = validateMove(props.state, b, inp, now())
  if (msg) { error.value = msg; return }
  busy.value = true
  try { await dashboardApi.moveBooking(inp); toast(isCap.value ? 'ثبت‌نام جابه‌جا شد' : 'نوبت جابه‌جا شد'); emit('moved') }
  catch (e) { error.value = e.message } finally { busy.value = false }
}

const dlg = ref(null)
const onKey = (e) => { if (e.key === 'Escape' && !calOpen.value) emit('close') }
onMounted(async () => { window.addEventListener('keydown', onKey); await nextTick(); dlg.value?.focus() })
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <Teleport to="body">
    <div class="tm-md-back" @click.self="emit('close')">
      <section ref="dlg" class="tm-md tm-mb" role="dialog" aria-modal="true" aria-label="جابه‌جایی" tabindex="-1">
        <div class="tm-md__head">
          <h2>{{ isCap ? 'جابه‌جایی ثبت‌نام' : 'جابه‌جایی نوبت' }}</h2>
          <button class="tm-md__x" aria-label="بستن" @click="emit('close')">×</button>
        </div>

        <div class="tm-md__person">
          <i class="tm-md__av">{{ b.client[0] }}</i>
          <div><b>{{ b.client }}</b><small dir="ltr">{{ b.phone }}</small></div>
        </div>
        <p class="tm-fl__info">فعلی: {{ b.item }} · {{ fmt(b.dn) }}<template v-if="b.start != null"> · {{ hhmm(b.start) }} تا {{ hhmm(b.end) }}</template></p>

        <div class="tm-fl">
          <span class="tm-fl__lab">{{ isCap ? 'کلاس' : 'فعالیت' }}</span>
          <div class="tm-chips">
            <button v-for="it in cfg.items" :key="it.name" class="tm-chip" :class="{ on: f.item === it.name }" @click="f.item = it.name">{{ it.name }}<i :style="{ background: it.color }" /></button>
          </div>
        </div>

        <div class="tm-fl">
          <span class="tm-fl__lab">تاریخ جدید</span>
          <div class="tm-datebar">
            <button class="tm-datebar__arrow" aria-label="روز قبل" :disabled="f.dn <= today" @click="step(-1)"><NavIcon name="chevr" /></button>
            <button class="tm-datebar__date" @click="calOpen = true"><NavIcon name="calendar" /><span>{{ fmt(f.dn) }}</span></button>
            <button class="tm-datebar__arrow" aria-label="روز بعد" @click="step(1)"><NavIcon name="chevl" /></button>
          </div>
        </div>

        <div class="tm-fl">
          <span class="tm-fl__lab">{{ isCap ? 'جلسه' : 'ساعت جدید' }}</span>
          <template v-if="isCap">
            <p v-if="!ses" class="tm-fl__none">در این روز کلاسی برگزار نمی‌شود.</p>
            <p v-else-if="ses.closed" class="tm-fl__none">جلسه‌ی این روز لغو شده است.</p>
            <p v-else class="tm-fl__info">{{ hhmm(ses.start) }} تا {{ hhmm(ses.end) }} · <b>{{ fa(ses.free) }}</b> جای خالی از {{ fa(ses.cap) }}</p>
          </template>
          <template v-else>
            <p v-if="closed" class="tm-fl__none">این روز تعطیل است ({{ closed }}).</p>
            <p v-else-if="!starts.length" class="tm-fl__none">ساعت خالی برای این فعالیت در این روز نمانده است.</p>
            <div v-else class="tm-times">
              <button v-for="s in starts" :key="s.start" class="tm-time" :class="{ on: f.start === s.start }" :title="`تا ${hhmm(s.end)}`" @click="f.start = s.start">{{ hhmm(s.start) }}<small v-if="isCur(s)"> · فعلی</small></button>
            </div>
          </template>
        </div>

        <p v-if="error" class="tm-err" role="alert">{{ error }}</p>
        <div class="tm-md__act">
          <button class="tm-md__ok" :disabled="!canSubmit || busy" @click="submit">{{ busy ? 'در حال جابه‌جایی…' : 'جابه‌جا کن' }}</button>
          <button class="tm-md__no plain" @click="emit('close')">انصراف</button>
        </div>
      </section>
    </div>
    <YearCalendar v-if="calOpen" :selected="f.dn" :today="today" :min="today" @select="(d) => { f.dn = d; calOpen = false }" @close="calOpen = false" />
  </Teleport>
</template>
