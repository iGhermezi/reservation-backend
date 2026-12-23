import { fixedSlots, wdOf } from './bookingsModel.js'
import { toMin } from './scheduleRules.js'

export const LENGTHS = [15, 20, 30, 45, 60, 90]
export const GAPS = [0, 5, 10, 15]
export const BREAKS = [0, 5, 10, 15, 30]
export const REPEAT_FA = { once: 'فقط همین روز', daily: 'هر روز کاری', weekly: 'هر هفته در همین روز' }

export const DEFAULT_RULES = { autoConfirm: false, minNoticeH: 2, windowDays: 30, maxPerDay: 0, cancelUntilH: 12 }

export const latin = (s) => String(s ?? '').replace(/[۰-۹]/g, (d) => '۰۱۲۳۴۵۶۷۸۹'.indexOf(d)).replace(/[٠-٩]/g, (d) => '٠١٢٣٤٥٦٧٨٩'.indexOf(d))
export const minToStr = (m) => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`

export const wholeDayClosure = (closures, dn) => closures.find((c) => c.dn === dn && !c.item) ?? null
export const itemClosure = (closures, dn, item) => closures.find((c) => c.dn === dn && c.item === item) ?? null
export const weeklyOff = (cfg, dn) => cfg.model === 'timed' && (cfg.timed.off ?? []).includes(wdOf(dn))

const hasOff = (o) => !!o && typeof o.off === 'boolean'

export const defaultDayOff = (cfg, closures, dn) => weeklyOff(cfg, dn) || !!wholeDayClosure(closures, dn)

export const itemOffered = (cfg, item, dn) => {
  const it = cfg.items.find((i) => i.name === item)
  return !!it && it.on !== false && (!it.days || it.days.includes(wdOf(dn)))
}
export const dayOff = (cfg, closures, dn, days) => (hasOff(days?.[dn]) ? days[dn].off : defaultDayOff(cfg, closures, dn))

export function mergeTimed(t, o) {
  if (!o) return t
  return { ...t, start: o.start ?? t.start, end: o.end ?? t.end, slotDur: o.slotDur ?? t.slotDur, gap: o.gap ?? t.gap, dur: o.dur ? { ...(t.dur ?? {}), ...o.dur } : t.dur }
}

export const timedOn = (cfg, days, dn) => (cfg.timed ? mergeTimed(cfg.timed, days?.[dn]) : null)

export function blocksOn(blocks, dn) {
  const wd = wdOf(dn)
  return blocks.filter((b) => {
    if (b.repeat === 'daily') return dn >= b.dn
    if (b.repeat === 'weekly') return dn >= b.dn && wdOf(b.dn) === wd
    return b.dn === dn
  })
}

export function hitByBlock(cfg, bookings, b) {
  if (cfg.model !== 'timed') return []
  return bookings.filter((x) => blocksOn([b], x.dn).length && x.start < b.to && x.end > b.from)
}

export const hitByClosure = (bookings, dn, item) => bookings.filter((x) => x.dn === dn && (!item || x.item === item))

export function freeStarts({ cfg, bookings, closures, blocks, days }, item, dn, now) {
  if (cfg.model !== 'timed' || dayOff(cfg, closures, dn, days) || !itemOffered(cfg, item, dn)) return []
  const t = timedOn(cfg, days, dn), st = toMin(t.start), en = toMin(t.end), gap = t.gap || 0
  const dayB = bookings.filter((b) => b.dn === dn)
  const hold = blocksOn(blocks, dn)
  const ok = (a, b) => !hold.some((h) => a < h.to && b > h.from) && !dayB.some((x) => a < x.end + gap && b + gap > x.start) && !(now && dn === now.dn && a < now.min)
  const out = []
  if (t.mode === 'fixed') {
    for (const s of fixedSlots(t)) if (ok(s.start, s.end)) out.push(s)
  } else {
    const dur = t.dur?.[item] || 30
    const cand = new Set()
    for (let m = st; m + dur <= en; m += 15) cand.add(m)
    dayB.forEach((x) => cand.add(x.end + gap))
    hold.forEach((h) => cand.add(h.to))
    for (const m of [...cand].sort((a, b) => a - b)) if (m >= st && m + dur <= en && ok(m, m + dur)) out.push({ start: m, end: m + dur })
  }
  return out
}

export function capSession({ cfg, bookings, closures, days }, item, dn) {
  const cl = cfg.capacity?.classes?.[item]
  const it = cfg.items.find((i) => i.name === item)
  if (!cl || !it || it.on === false) return null
  const ov = days?.[dn]?.classes?.[item]
  const held = typeof ov?.held === 'boolean' ? ov.held : cl.d.includes(wdOf(dn))
  if (!held) return null
  const o = days?.[dn]
  const whole = hasOff(o) ? (o.off ? { reason: '' } : null) : wholeDayClosure(closures, dn)
  const closed = whole ?? itemClosure(closures, dn, item)
  const regs = bookings.filter((b) => b.item === item && b.dn === dn)
  const cap = ov?.cap ?? it.cap
  return { start: toMin(ov?.s ?? cl.s), end: toMin(ov?.e ?? cl.e), cap, taken: regs.length, free: Math.max(0, cap - regs.length), closed, regs }
}

export function validateSlot(state, inp, now) {
  const { cfg, bookings } = state
  if (!cfg.items.some((i) => i.name === inp.item)) return 'فعالیت نامعتبر است.'
  if (cfg.model === 'timed') {
    if (cfg.items.find((i) => i.name === inp.item)?.on === false) return 'این فعالیت غیرفعال است.'
    if (!itemOffered(cfg, inp.item, inp.dn)) return 'این فعالیت در این روز ارائه نمی‌شود.'
    if (dayOff(cfg, state.closures, inp.dn, state.days)) return 'این روز تعطیل است.'
    if (!freeStarts(state, inp.item, inp.dn, now).some((s) => s.start === inp.start)) return 'این ساعت دیگر خالی نیست.'
  } else if (cfg.model === 'capacity') {
    const s = capSession(state, inp.item, inp.dn)
    if (!s) return 'در این روز کلاسی برگزار نمی‌شود.'
    if (s.closed) return 'جلسه‌ی این روز لغو شده است.'
    if (!s.free) return 'ظرفیت این جلسه تکمیل است.'
    const ph = latin(inp.phone).replace(/\s/g, '')
    if (bookings.some((b) => b.item === inp.item && b.dn === inp.dn && latin(b.phone).replace(/\s/g, '') === ph)) return 'این شماره قبلاً در این جلسه ثبت‌نام کرده است.'
  } else return 'برای رزرو بازه‌ای نوبت دستی از «تقویم و زمان‌بندی» ثبت می‌شود.'
  return ''
}

export function validateManual(state, inp, now) {
  if (!state.cfg.items.some((i) => i.name === inp.item)) return 'فعالیت نامعتبر است.'
  if (String(inp.client ?? '').trim().length < 3) return 'نام و نام خانوادگی را کامل وارد کنید.'
  if (!/^09\d{9}$/.test(latin(inp.phone).replace(/\s/g, ''))) return 'شماره موبایل معتبر نیست (مثل ۰۹۱۲۳۴۵۶۷۸۹).'
  return validateSlot(state, inp, now)
}

export function validateMove(state, b, inp, now) {
  const rest = { ...state, bookings: state.bookings.filter((x) => x.id !== b.id) }
  return validateSlot(rest, { ...inp, phone: b.phone }, now)
}

export function validateDay(cfg, day) {
  if (!day || day.off) return ''
  if (cfg.model === 'timed') {
    const t = mergeTimed(cfg.timed, day), span = toMin(t.end) - toMin(t.start)
    if (!(span > 0)) return 'ساعت پایان باید بعد از ساعت شروع باشد.'
    if (t.mode === 'fixed') { if (fixedSlots(t).length < 1) return 'طول نوبت از ساعت کاری بیشتر است.' }
    else if (cfg.items.some((i) => (t.dur?.[i.name] || 30) > span)) return 'مدت یکی از فعالیت‌ها از ساعت کاری بیشتر است.'
  } else if (cfg.model === 'capacity') {
    for (const it of cfg.items) {
      const x = day.classes?.[it.name]
      if (!x || x.held === false) continue
      const cl = cfg.capacity.classes[it.name]
      if (toMin(x.e ?? cl.e) <= toMin(x.s ?? cl.s)) return `ساعت پایان «${it.name}» باید بعد از شروعش باشد.`
      if (x.cap != null && !(x.cap >= 1)) return `ظرفیت «${it.name}» باید حداقل ۱ باشد.`
    }
  }
  return ''
}

export function dayConflicts(state, dn, day) {
  const days = { ...(state.days ?? {}) }
  if (day) days[dn] = day
  else delete days[dn]
  const st = { ...state, days }, cfg = state.cfg
  const list = state.bookings.filter((b) => b.dn === dn)
  if (dayOff(cfg, state.closures, dn, days)) return list
  if (cfg.model === 'timed') {
    const t = timedOn(cfg, days, dn), a = toMin(t.start), z = toMin(t.end), gap = Math.max(0, Number(t.gap) || 0)
    const holds = blocksOn(state.blocks ?? [], dn)
    return list.filter((b) => {
      if (!itemOffered(cfg, b.item, dn) || itemClosure(state.closures ?? [], dn, b.item)) return true
      const dur = Math.max(1, t.mode === 'fixed' ? (Number(t.slotDur) || (b.end - b.start)) : (Number(t.dur?.[b.item]) || (b.end - b.start)))
      if (b.start < a || b.start + dur > z || b.end !== b.start + dur) return true
      if (holds.some((h) => b.start < h.to && b.start + dur > h.from)) return true

      if (t.mode === 'fixed' && !fixedSlots(t).some((slot) => slot.start === b.start && slot.end === b.end)) return true

      return list.some((other) => other.id !== b.id &&
        other.start < b.start + dur + gap && other.end + gap > b.start)
    })
  }
  if (cfg.model === 'capacity') {
    const byItem = new Map()
    for (const b of list) {
      const session = capSession(st, b.item, dn)
      if (!session || session.closed) { byItem.set(b.item, [...(byItem.get(b.item) ?? []), b]); continue }
      byItem.set(b.item, [...(byItem.get(b.item) ?? []), b])
    }
    const conflicts = new Set()
    for (const [item, regs] of byItem) {
      const session = capSession(st, item, dn)
      if (!session || session.closed) { regs.forEach((b) => conflicts.add(b.id)); continue }

      regs.slice(Math.max(0, session.cap)).forEach((b) => conflicts.add(b.id))
    }
    return list.filter((b) => conflicts.has(b.id))
  }
  return []
}

export function outsideCount(stateOrCfg, bookings, today, legacyDays = {}, legacyClosures = [], legacyBlocks = []) {

  const state = stateOrCfg?.cfg
    ? stateOrCfg
    : { cfg: stateOrCfg, bookings, days: legacyDays, closures: legacyClosures, blocks: legacyBlocks }
  const { cfg } = state
  const fut = (state.bookings ?? []).filter((b) => b.dn >= today)
  const conflicts = new Set()
  const byDay = new Map()
  for (const b of fut) {
    if (!byDay.has(b.dn)) byDay.set(b.dn, [])
    byDay.get(b.dn).push(b)
  }
  for (const [dn, rows] of byDay) {
    const day = state.days?.[dn]
    if (dayOff(cfg, state.closures ?? [], dn, state.days ?? {})) {
      rows.forEach((b) => conflicts.add(b.id))
      continue
    }
    if (cfg.model === 'timed') {
      const t = timedOn(cfg, state.days ?? {}, dn)
      const a = toMin(t.start), z = toMin(t.end), gap = Math.max(0, Number(t.gap) || 0)
      const holds = blocksOn(state.blocks ?? [], dn)
      for (const b of rows) {
        const dur = Math.max(1, t.mode === 'fixed' ? (Number(t.slotDur) || (b.end - b.start)) : (Number(t.dur?.[b.item]) || (b.end - b.start)))
        if (!itemOffered(cfg, b.item, dn) || itemClosure(state.closures ?? [], dn, b.item) || b.start < a || b.start + dur > z || b.end !== b.start + dur ||
          holds.some((h) => b.start < h.to && b.start + dur > h.from) ||
          (t.mode === 'fixed' && !fixedSlots(t).some((slot) => slot.start === b.start && slot.end === b.end))) conflicts.add(b.id)
      }
      for (let i = 0; i < rows.length; i++) for (let j = i + 1; j < rows.length; j++) {
        const left = rows[i], right = rows[j]
        const durationOf = (b) => Math.max(1, t.mode === 'fixed' ? (Number(t.slotDur) || (b.end - b.start)) : (Number(t.dur?.[b.item]) || (b.end - b.start)))
        const leftDur = durationOf(left)
        const rightDur = durationOf(right)
        if (left.start < right.start + rightDur + gap && left.start + leftDur + gap > right.start ||
            right.start < left.start + leftDur + gap && right.start + rightDur + gap > left.start) {
          conflicts.add(left.id); conflicts.add(right.id)
        }
      }
    } else if (cfg.model === 'capacity') {
      const items = new Set(rows.map((b) => b.item))
      for (const item of items) {
        const session = capSession(state, item, dn)
        const regs = rows.filter((b) => b.item === item)
        if (!session || session.closed) regs.forEach((b) => conflicts.add(b.id))
        else regs.slice(Math.max(0, session.cap)).forEach((b) => conflicts.add(b.id))
      }
    }
  }
  return conflicts.size
}
