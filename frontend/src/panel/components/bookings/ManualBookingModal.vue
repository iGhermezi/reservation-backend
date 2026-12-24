<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import * as M from '../../data/bookingsModel.js'
import { toMin } from '../../data/scheduleRules.js'
import { weekDays } from '../../data/scheduleRules.js'
import { monthNames } from '../../data/jalali.js'
import { capSession, dayOff, freeStarts, timedOn, validateManual, wholeDayClosure } from '../../data/schedule.js'
import { dashboardApi } from '../../api/dashboardApi.js'
import { toast } from '../../composables/toast.js'
import YearCalendar from '../dashboard/YearCalendar.vue'
import NavIcon from '../layout/NavIcon.vue'

const props = defineProps({
  state: { type: Object, required: true },
  today: { type: Number, required: true },
  item: { type: String, default: '' },
  dn: { type: Number, default: 0 },
  start: { type: Number, default: null },
})
const emit = defineEmits(['close', 'saved'])
const { fa, hhmm, jOf, wdOf } = M

const cfg = computed(() => props.state.cfg)
const isCap = computed(() => cfg.value.model === 'capacity')
const f = reactive({ item: props.item || cfg.value.items[0].name, dn: props.dn || props.today, client: '', phone: '', status: 'confirmed', start: null })
const calOpen = ref(false)
const busy = ref(false)
const error = ref('')

const now = () => { const n = new Date(); return { dn: props.today, min: n.getHours() * 60 + n.getMinutes() } }
const label = computed(() => { const j = jOf(f.dn); return `${weekDays[wdOf(f.dn)]} ${fa(j.jd)} ${monthNames[j.jm - 1]} ${fa(j.jy)}` })
const closed = computed(() => (isCap.value ? null : dayOff(cfg.value, props.state.closures, f.dn, props.state.days) ? (wholeDayClosure(props.state.closures, f.dn)?.reason || 'تعطیل') : null))
const starts = computed(() => (isCap.value ? [] : freeStarts(props.state, f.item, f.dn, now())))
const ses = computed(() => (isCap.value ? capSession(props.state, f.item, f.dn) : null))
const slotOptions = computed(() => {
  if (isCap.value || closed.value) return []
  const t = timedOn(cfg.value, props.state.days, f.dn)
  const a = toMin(t.start), z = toMin(t.end), dur = t.dur?.[f.item] || 30

  const all = t.mode === 'fixed' ? M.fixedSlots(t) : Array.from({ length: Math.max(0, Math.floor((z - a - dur) / 15) + 1) }, (_, i) => ({ start: a + i * 15, end: a + i * 15 + dur }))
  const free = new Set(starts.value.map((s) => s.start))

  for (const s of starts.value) if (!all.some((x) => x.start === s.start)) all.push(s)
  return all.sort((x, y) => x.start - y.start).map((x) => ({ ...x, free: free.has(x.start) }))
})
const preset = ref(props.start)
watch(() => [f.item, f.dn], () => { f.start = null; error.value = '' })
watch(starts, (l) => { if (preset.value != null) { if (l.some((x) => x.start === preset.value)) f.start = preset.value; preset.value = null } }, { immediate: true })

const chosen = computed(() => starts.value.find((s) => s.start === f.start))
const canSubmit = computed(() => (isCap.value ? !!ses.value && !ses.value.closed && ses.value.free > 0 : !!chosen.value))

const step = (n) => { if (f.dn + n >= props.today) f.dn += n }
async function submit() {
  error.value = ''
  const inp = { item: f.item, dn: f.dn, client: f.client, phone: f.phone, status: f.status, start: chosen.value?.start, end: chosen.value?.end }
  const msg = validateManual(props.state, inp, now())
  if (msg) { error.value = msg; return }
  busy.value = true
  try { await dashboardApi.addBooking(inp); toast(isCap.value ? 'ثبت‌نام اضافه شد' : 'نوبت دستی ثبت شد'); emit('saved') }
  catch (e) { error.value = e.message }
  finally { busy.value = false }
}

const dlg = ref(null)
const onKey = (e) => { if (e.key === 'Escape' && !calOpen.value) emit('close') }
onMounted(async () => { window.addEventListener('keydown', onKey); await nextTick(); dlg.value?.focus() })
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <Teleport to="body">
    <div class="tm-md-back" @click.self="emit('close')">
      <section ref="dlg" class="tm-md tm-mb" role="dialog" aria-modal="true" aria-label="ثبت دستی" tabindex="-1">
        <div class="tm-md__head">
          <h2>{{ isCap ? 'ثبت‌نام دستی' : 'نوبت دستی' }}</h2>
          <button class="tm-md__x" aria-label="بستن" @click="emit('close')">×</button>
        </div>

        <div class="tm-fl">
          <span class="tm-fl__lab">{{ isCap ? 'کلاس' : 'فعالیت' }}</span>
          <div class="tm-chips">
            <button v-for="it in cfg.items" :key="it.name" class="tm-chip" :class="{ on: f.item === it.name }" @click="f.item = it.name">{{ it.name }}<i :style="{ background: it.color }" /></button>
          </div>
        </div>

        <div class="tm-fl">
          <span class="tm-fl__lab">تاریخ</span>
          <div class="tm-datebar">
            <button class="tm-datebar__arrow" aria-label="روز قبل" :disabled="f.dn <= today" @click="step(-1)"><NavIcon name="chevr" /></button>
            <button class="tm-datebar__date" @click="calOpen = true"><NavIcon name="calendar" /><span>{{ label }}</span></button>
            <button class="tm-datebar__arrow" aria-label="روز بعد" @click="step(1)"><NavIcon name="chevl" /></button>
          </div>
        </div>

        <div class="tm-fl">
          <span class="tm-fl__lab">{{ isCap ? 'جلسه' : 'ساعت خالی' }}</span>
          <template v-if="isCap">
            <p v-if="!ses" class="tm-fl__none">در این روز کلاسی برگزار نمی‌شود.</p>
            <p v-else-if="ses.closed" class="tm-fl__none">جلسه‌ی این روز لغو شده است{{ ses.closed.reason ? ` (${ses.closed.reason})` : '' }}.</p>
            <p v-else class="tm-fl__info">{{ hhmm(ses.start) }} تا {{ hhmm(ses.end) }} · <b>{{ fa(ses.free) }}</b> جای خالی از {{ fa(ses.cap) }}</p>
          </template>
          <template v-else>
            <p v-if="closed" class="tm-fl__none">این روز تعطیل است ({{ closed }}).</p>
            <p v-else-if="!slotOptions.length" class="tm-fl__none">ساعتی برای این فعالیت در این روز تعریف نشده است.</p>
            <div v-else class="tm-times">
              <button v-for="s in slotOptions" :key="s.start" class="tm-time" :class="{ on: f.start === s.start, 'is-busy': !s.free }" :disabled="!s.free" :title="s.free ? `تا ${hhmm(s.end)}` : 'این ساعت قبلاً رزرو شده است'" @click="f.start = s.start">{{ hhmm(s.start) }}<small v-if="!s.free"> · پر</small></button>
            </div>
          </template>
        </div>

        <div class="tm-fl2">
          <label class="tm-in"><span>نام و نام خانوادگی</span><input v-model="f.client" type="text" autocomplete="off" placeholder="مثلاً سارا کریمی" /></label>
          <label class="tm-in"><span>شماره موبایل</span><input v-model="f.phone" type="tel" dir="ltr" inputmode="numeric" placeholder="09123456789" /></label>
        </div>

        <div class="tm-fl">
          <span class="tm-fl__lab">وضعیت</span>
          <div class="tm-seg">
            <button :class="{ on: f.status === 'confirmed' }" @click="f.status = 'confirmed'">{{ M.statusLabel('confirmed', M.depositOf(cfg, f.item)) }}</button>
            <button :class="{ on: f.status === 'pending' }" @click="f.status = 'pending'">{{ M.statusLabel('pending', M.depositOf(cfg, f.item)) }}</button>
          </div>
        </div>

        <p v-if="error" class="tm-err" role="alert">{{ error }}</p>
        <div class="tm-md__act">
          <button class="tm-md__ok" :disabled="!canSubmit || busy" @click="submit">{{ busy ? 'در حال ثبت…' : isCap ? 'ثبت ثبت‌نام' : 'ثبت نوبت' }}</button>
          <button class="tm-md__no plain" @click="emit('close')">انصراف</button>
        </div>
      </section>
    </div>
    <YearCalendar v-if="calOpen" :selected="f.dn" :today="today" :min="today" @select="(d) => { f.dn = d; calOpen = false }" @close="calOpen = false" />
  </Teleport>
</template>
