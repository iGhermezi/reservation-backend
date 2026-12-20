<script setup>
import { computed } from 'vue'
import * as M from '../../data/bookingsModel.js'
import { weekDays, toMin } from '../../data/scheduleRules.js'
import { monthNames } from '../../data/jalali.js'
import NavIcon from '../layout/NavIcon.vue'
import { blocksOn, capSession, dayOff, timedOn, wholeDayClosure } from '../../data/schedule.js'

const props = defineProps({
  cfg: { type: Object, required: true },
  bookings: { type: Array, required: true },
  kind: { type: String, required: true },
  today: { type: Number, required: true },
  start: { type: Number, required: true },
  service: { type: String, default: '' },
  closures: { type: Array, default: () => [] },
  blocks: { type: Array, default: () => [] },
  days: { type: Object, default: () => ({}) },
})
const emit = defineEmits(['open'])

const { fa, hhmm, wdOf, jOf } = M
const isCap = computed(() => props.kind === 'capacity')

const capState = computed(() => ({ cfg: props.cfg, bookings: props.bookings, closures: props.closures, days: props.days }))

const axis = computed(() => {
  const base = M.timeAxis(props.cfg)
  let a = base.A0, b = base.A1
  for (let i = 0; i < 7; i++) {
    const d = props.start + i
    if (dayOff(props.cfg, props.closures, d, props.days)) continue
    if (props.cfg.model === 'timed') {
      const t = timedOn(props.cfg, props.days, d)
      a = Math.min(a, Math.floor(toMin(t.start) / 60) * 60); b = Math.max(b, Math.ceil(toMin(t.end) / 60) * 60)
    } else if (isCap.value) {
      for (const it of props.cfg.items) {
        const s = capSession(capState.value, it.name, d)
        if (s) { a = Math.min(a, Math.floor(s.start / 60) * 60); b = Math.max(b, Math.ceil(s.end / 60) * 60) }
      }
    }
  }
  if (!isCap.value) {
    for (const x of props.bookings) {
      if (x.dn < props.start || x.dn >= props.start + 7) continue
      a = Math.min(a, Math.floor(x.start / 60) * 60); b = Math.max(b, Math.ceil(x.end / 60) * 60)
    }
  }
  if (a === base.A0 && b === base.A1) return base
  const hours = (b - a) / 60
  return { A0: a, A1: b, hours, ticks: Array.from({ length: hours + 1 }, (_, i) => ({ label: hhmm(a + i * 60), x: (i / hours) * 100 })) }
})
const fmt = (n) => { const j = jOf(n); return `${fa(j.jd)} ${monthNames[j.jm - 1]}` }
const shownItems = computed(() => props.cfg.items.filter((i) => !props.service || i.name === props.service))
const colorOf = (name) => props.cfg.items.find((i) => i.name === name)?.color

const dayMap = computed(() => {
  const m = new Map()
  for (const b of props.bookings) {
    const k = isCap.value ? `${b.item}|${b.dn}` : b.dn
    if (!m.has(k)) m.set(k, [])
    m.get(k).push(b)
  }
  return m
})

const rows = computed(() => {
  const c = props.cfg, ax = axis.value, span = ax.A1 - ax.A0
  const X = (m) => ((m - ax.A0) / span) * 100
  const W = (a, b) => ((b - a) / span) * 100

  return Array.from({ length: 7 }, (_, i) => {
    const d = props.start + i
    const off = dayOff(c, props.closures, d, props.days)
    const whole = typeof props.days?.[d]?.off === 'boolean' ? null : wholeDayClosure(props.closures, d)
    const note = whole?.reason ? `تعطیل · ${whole.reason}` : 'تعطیل'
    let blocks = [], slots = [], holds = [], shade = []

    if (!off && isCap.value) {
      for (const it of shownItems.value) {
        const s = capSession(capState.value, it.name, d)
        if (!s) continue
        if (s.closed) {
          blocks.push({ id: `${it.name}|${d}`, a: s.start, b: s.end, x: X(s.start), w: W(s.start, s.end), color: it.color, status: 'cancel', fill: 0, title: it.name, sub: s.closed.reason ? `لغو · ${s.closed.reason}` : 'لغو شد', open: null })
          continue
        }
        const confirmed = s.regs.filter((x) => x.status === 'confirmed').length, pending = s.regs.length - confirmed
        const status = confirmed >= s.cap ? 'full' : pending ? 'pending' : 'open'
        blocks.push({
          id: `${it.name}|${d}`, a: s.start, b: s.end, x: X(s.start), w: W(s.start, s.end),
          color: it.color, status, fill: Math.min(1, confirmed / s.cap),

          title: props.service && s.regs.length ? s.regs.slice(0, 2).map((g) => g.client).join('، ') + (s.regs.length > 2 ? ` +${fa(s.regs.length - 2)}` : '') : it.name,
          sub: `${fa(confirmed)}/${fa(s.cap)}${pending ? ` · ${fa(pending)} منتظر` : ''}`,
          open: { k: 's', item: it.name, dn: d },
        })
      }
    } else if (!off) {
      const t = timedOn(c, props.days, d), st = toMin(t.start), en = toMin(t.end)
      const all = dayMap.value.get(d) ?? []
      for (const b of all) {
        if (props.service && b.item !== props.service) continue
        blocks.push({
          id: b.id, a: b.start, b: b.end, start: b.start, x: X(b.start), w: W(b.start, b.end),
          color: colorOf(b.item), status: b.status, title: props.service ? b.client : b.item, sub: hhmm(b.start), open: { k: 'b', id: b.id },
        })
      }

      if (st > ax.A0) shade.push({ x: 0, w: W(ax.A0, st) })
      if (en < ax.A1) shade.push({ x: X(en), w: W(en, ax.A1) })
      const hs = blocksOn(props.blocks, d)
      holds = hs.map((h) => ({ id: h.id, x: X(Math.max(h.from, ax.A0)), w: W(Math.max(h.from, ax.A0), Math.min(h.to, ax.A1)), label: h.reason || 'مسدود', t: `${hhmm(h.from)} تا ${hhmm(h.to)}` }))
      if (props.kind === 'timed-fixed') {
        const taken = new Set(all.map((b) => b.start)), shown = new Set(blocks.map((b) => b.start))
        slots = M.fixedSlots(t).map((s) => ({ x: X(s.start), w: W(s.start, s.end), tk: (taken.has(s.start) && !shown.has(s.start)) || hs.some((h) => s.start < h.to && s.end > h.from) }))
      }
    }
    const lanes = M.lanes(blocks)
    return { d, off, note, blocks, slots, holds, shade, lanes, lab: weekDays[wdOf(d)], sub: fmt(d), now: d === props.today, past: d < props.today, custom: !!props.days?.[d] }
  })
})
</script>

<template>
  <div class="tm-tl-wrap">
    <div class="tm-tl" :style="{ '--hours': axis.hours, '--hw': isCap ? '4.8rem' : '7.2rem' }">
      <div class="tm-tl__axis">
        <div class="tm-tl__corner">روز</div>
        <div class="tm-tl__plot">
          <div class="tm-tl__ticks"><span v-for="t in axis.ticks" :key="t.x" :style="{ '--x': t.x }">{{ t.label }}</span></div>
        </div>
      </div>

      <div v-for="r in rows" :key="r.d" class="tm-tl__row" :class="{ now: r.now, off: r.off, past: r.past }">
        <div class="tm-tl__lab"><b>{{ r.lab }}</b><small>{{ r.sub }}</small></div>
        <div class="tm-tl__plot">
          <div class="tm-tl__track" :style="{ '--n': axis.hours, '--lanes': r.lanes }">
            <span v-if="r.off" class="tm-tl__note"><NavIcon name="ban" />{{ r.note }}</span>
            <span v-else-if="isCap && !r.blocks.length" class="tm-tl__note">کلاسی برگزار نمی‌شود</span>
            <template v-else>
              <i v-for="(h, i) in r.shade" :key="'sh' + i" class="tm-shade" :style="{ '--x': h.x, '--w': h.w }" />
              <i v-for="(s, i) in r.slots" :key="i" class="tm-slot" :class="{ tk: s.tk }" :style="{ '--x': s.x, '--w': s.w }" />
              <div v-for="h in r.holds" :key="h.id" class="tm-hold" :style="{ '--x': h.x, '--w': h.w }" :title="`${h.label} · ${h.t}`"><span>{{ h.label }}</span></div>
              <button
                v-for="b in r.blocks" :key="b.id" :disabled="!b.open" class="tm-blk" :class="['st-' + b.status, { 'is-cap': isCap }]"
                :style="{ '--x': b.x, '--w': b.w, '--l': b.l, '--c': b.color, '--f': b.fill ?? 0 }"
                :title="`${b.title} · ${b.sub}`" @click="b.open && emit('open', b.open)"
              >
                <i v-if="isCap && b.status !== 'full' && b.fill" class="tm-blk__fill" />
                <b>{{ b.title }}</b><small>{{ b.sub }}</small>
              </button>
            </template>
          </div>
        </div>
      </div>
    </div>
  </div>

  <div class="tm-legend">
    <template v-if="isCap">
      <span><i class="tm-sw solid" />تکمیل شده</span>
      <span><i class="tm-sw open" />ظرفیت باز</span>
      <span><i class="tm-sw wait" />منتظر تأیید</span>
    </template>
    <template v-else>
      <span><i class="tm-sw solid" />رزروشده (رنگ هر فعالیت)</span>
      <span><i class="tm-sw wait" />منتظر تأیید</span>
      <span v-if="kind === 'timed-fixed'"><i class="tm-sw open" />نوبت خالی</span>
    </template>
    <span class="dim">روی هر مورد بزنید تا اطلاعات باز شود.</span>
  </div>
</template>
