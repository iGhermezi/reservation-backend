import { toMin } from './scheduleRules.js'
import { toJalali, toGregorian } from './jalali.js'

export const PALETTE = ['#AEC8EB', '#B0C6AE', '#B696CA', '#DBB2E1', '#C3B29C', '#9FCFCF', '#C8CF9E']

export const dn = (gy, gm, gd) => Math.round(Date.UTC(gy, gm - 1, gd) / 864e5)
export const dnOfJ = (y, m, d) => { const g = toGregorian(y, m, d); return dn(g.gy, g.gm, g.gd) }
export const jOf = (n) => { const x = new Date(n * 864e5); return toJalali(x.getUTCFullYear(), x.getUTCMonth() + 1, x.getUTCDate()) }
export const wdOf = (n) => (new Date(n * 864e5).getUTCDay() + 1) % 7
export const todayDn = () => { const n = new Date(); return dn(n.getFullYear(), n.getMonth() + 1, n.getDate()) }
export const fa = (n) => String(n).replace(/\d/g, (d) => '۰۱۲۳۴۵۶۷۸۹'[d])
export const hhmm = (m) => fa(`${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`)

export const depositOf = (cfg, item) => !!cfg.items.find((i) => i.name === item)?.deposit

export const depositMode = (cfg) => { const n = cfg.items.filter((i) => i.deposit).length; return n === 0 ? 'none' : n === cfg.items.length ? 'all' : 'mixed' }
export const statusKey = (b) => b.status
export function statusLabel(status, deposit) {
  if (status === 'cancelled') return 'لغو شده'
  if (deposit) return status === 'confirmed' ? 'تکمیل شده' : 'در انتظار پرداخت'
  return status === 'confirmed' ? 'تأیید شده' : 'در انتظار تأیید'
}

export const UNIT_FA = { hour: 'ساعتی', day: 'روزانه', night: 'شبانه', week: 'هفتگی', month: 'ماهانه' }
const RANK = { hour: 0, day: 1, night: 1, week: 2, month: 3 }
export const VIEW_FA = { day: 'روزانه', week: 'هفتگی', month: 'ماهانه', year: 'سالانه' }

export function finestUnit(cfg) {
  if (cfg.model !== 'range') return 'hour'
  let best = 'month'
  for (const it of cfg.items) for (const u of cfg.range.units[it.name] ?? []) if (RANK[u] < RANK[best]) best = u
  return best
}

export function allowedViews(cfg) {
  const f = finestUnit(cfg)
  if (f === 'hour') return ['day', 'week', 'month', 'year']
  if (f === 'day' || f === 'night') return ['week', 'month', 'year']
  if (f === 'week') return ['month', 'year']
  return ['year']
}

const norm = (c) => {
  c.items = c.items.map((n, i) => ({ name: n, color: PALETTE[i % PALETTE.length], cap: c.caps?.[n] ?? 1 }))
  return c
}

export const DEMOS = {
  fixed: {
    label: 'زمانی · نوبت ثابت', model: 'timed', items: ['ویزیت عمومی', 'ویزیت تخصصی', 'مشاوره'],
    timed: { start: '09:00', end: '17:00', gap: 0, mode: 'fixed', slotDur: 30, off: [6], dur: {} },
  },
  duration: {
    label: 'زمانی · بر اساس مدت', model: 'timed', items: ['کوتاهی مو', 'رنگ مو', 'کاشت ناخن', 'میکاپ'],
    timed: { start: '10:00', end: '19:00', gap: 5, mode: 'duration', slotDur: null, off: [6], dur: { 'کوتاهی مو': 45, 'رنگ مو': 90, 'کاشت ناخن': 60, میکاپ: 60 } },
  },
  capacity: {
    label: 'ظرفیت‌محور', model: 'capacity', items: ['یوگا', 'زبان انگلیسی', 'نقاشی کودک', 'پیلاتس'],
    caps: { یوگا: 10, 'زبان انگلیسی': 8, 'نقاشی کودک': 6, پیلاتس: 12 },
    capacity: { classes: { یوگا: { s: '07:00', e: '08:30', d: [0, 2, 4] }, 'زبان انگلیسی': { s: '17:00', e: '19:00', d: [1, 3] }, 'نقاشی کودک': { s: '16:00', e: '17:30', d: [0, 3, 5] }, پیلاتس: { s: '18:30', e: '20:00', d: [0, 2, 4] } } },
  },
  'r-1': {
    label: 'بازه‌ای: ساعتی + روزانه', model: 'range', items: ['سالن کنفرانس', 'استودیو عکاسی'],
    range: { units: { 'سالن کنفرانس': ['hour', 'day'], 'استودیو عکاسی': ['hour', 'day'] }, rules: {} },
  },
  'r-2': {
    label: 'بازه‌ای: روزانه + شبانه', model: 'range', items: ['سدان سفید', 'شاسی‌بلند', 'ویلای ساحلی'],
    range: { units: { 'سدان سفید': ['day', 'night'], شاسی‌بلند: ['day', 'night'], 'ویلای ساحلی': ['day', 'night'] }, rules: {} },
  },
  'r-3': {
    label: 'بازه‌ای: هفتگی + ماهانه', model: 'range', items: ['واحد A', 'واحد B', 'تجهیزات'],
    range: { units: { 'واحد A': ['week', 'month'], 'واحد B': ['week', 'month'], تجهیزات: ['week', 'month'] }, rules: {} },
  },
  'r-4': {
    label: 'بازه‌ای: فقط ماهانه', model: 'range', items: ['اتاق ۱', 'اتاق ۲', 'اتاق ۳'],
    range: { units: { 'اتاق ۱': ['month'], 'اتاق ۲': ['month'], 'اتاق ۳': ['month'] }, rules: {} },
  },
  'r-6': {
    label: 'بازه‌ای: فقط هفتگی', model: 'range', items: ['اتاق کار A', 'اتاق کار B'],
    range: { units: { 'اتاق کار A': ['week'], 'اتاق کار B': ['week'] }, rules: {} },
  },
  'r-5': {
    label: 'بازه‌ای: ساعتی + روزانه + هفتگی', model: 'range', items: ['سالن A', 'سالن B'],
    range: { units: { 'سالن A': ['hour', 'day', 'week'], 'سالن B': ['hour', 'day', 'week'] }, rules: {} },
  },
}

export function fromDemo(key) {
  const d = DEMOS[key]
  return norm(JSON.parse(JSON.stringify({ ...d, timed: d.timed ?? null, capacity: d.capacity ?? null, range: d.range ?? null })))
}

export function hourWindow(cfg) {
  let a = 1440, b = 0
  for (const it of cfg.items) {
    if (!(cfg.range.units[it.name] ?? []).includes('hour')) continue
    const r = cfg.range.rules?.[it.name]?.hour
    a = Math.min(a, r?.from ? toMin(r.from) : 480)
    b = Math.max(b, r?.to ? toMin(r.to) : 1320)
  }
  if (a >= b) { a = 480; b = 1320 }
  return { A0: Math.floor(a / 60) * 60, A1: Math.ceil(b / 60) * 60 }
}

export function timeAxis(cfg) {
  let a, b
  if (cfg.model === 'timed') { a = toMin(cfg.timed.start); b = toMin(cfg.timed.end) }
  else {
    const cl = Object.values(cfg.capacity.classes)
    a = Math.min(...cl.map((x) => toMin(x.s))); b = Math.max(...cl.map((x) => toMin(x.e)))
  }
  const A0 = Math.floor(a / 60) * 60, A1 = Math.max(A0 + 60, Math.ceil(b / 60) * 60)
  const hours = (A1 - A0) / 60
  return { A0, A1, hours, ticks: Array.from({ length: hours + 1 }, (_, i) => ({ label: hhmm(A0 + i * 60), x: (i / hours) * 100 })) }
}

export function fixedSlots(t) {
  const out = [], dur = t.slotDur || 30, en = toMin(t.end)
  for (let m = toMin(t.start); m + dur <= en; m += dur + (t.gap || 0)) out.push({ start: m, end: m + dur })
  return out
}

export function lanes(list) {
  const ends = []
  list.sort((x, y) => x.a - y.a).forEach((it) => {
    let l = ends.findIndex((e) => e <= it.a)
    if (l < 0) { l = ends.length; ends.push(0) }
    ends[l] = it.b; it.l = l
  })
  return Math.max(1, ends.length)
}

function rng(seed) {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}
const NAMES = ['آرمان رضایی', 'نگار محمدی', 'سارا کریمی', 'پارسا احمدی', 'مینا حیدری', 'علی موسوی', 'یگانه صادقی', 'کیان فرهادی', 'هستی نوری', 'امیر جلالی', 'مهسا قاسمی', 'بهراد سلطانی']
const pick = (r, a) => a[Math.floor(r() * a.length)]
const phone = (r) => fa(`09${1 + Math.floor(r() * 3)}${Math.floor(r() * 10)} ${100 + Math.floor(r() * 900)} ${1000 + Math.floor(r() * 9000)}`)

export function generate(cfg, today) {
  const r = rng(11 + cfg.items.length * 17 + cfg.model.length * 5 + (cfg.range ? 3 : 0)), out = []
  let id = 1
  const from = today - 45, to = today + 200
  const mk = (o) => out.push({ id: id++, client: pick(r, NAMES), phone: phone(r), status: o.s < today || r() >= 0.24 ? 'confirmed' : 'pending', ...o })

  if (cfg.model === 'timed') {
    const t = cfg.timed, st = toMin(t.start), en = toMin(t.end)
    for (let d = from; d < to; d++) {
      if ((t.off ?? []).includes(wdOf(d))) continue
      if (t.mode === 'fixed') {
        for (const sl of fixedSlots(t)) if (r() < 0.42) mk({ item: pick(r, cfg.items).name, dn: d, start: sl.start, end: sl.end, s: d + sl.start / 1440, e: d + sl.end / 1440 })
      } else {
        let m = st + Math.floor(r() * 4) * 15
        while (m < en) {
          const item = pick(r, cfg.items).name, dur = t.dur?.[item] || 30
          if (m + dur > en) break
          if (r() < 0.62) mk({ item, dn: d, start: m, end: m + dur, s: d + m / 1440, e: d + (m + dur) / 1440 })
          m += dur + (t.gap || 0) + (r() < 0.5 ? 0 : 15 * Math.floor(r() * 5))
        }
      }
    }
  } else if (cfg.model === 'capacity') {
    for (const it of cfg.items) {
      const cl = cfg.capacity.classes[it.name], cap = it.cap
      for (let d = from; d < to; d++) {
        if (!cl.d.includes(wdOf(d))) continue
        const roll = r()
        let conf = 0, pend = 0
        if (roll < 0.2) conf = 0
        else if (roll < 0.45) conf = Math.min(cap - 1, 1 + Math.floor(r() * Math.max(1, cap - 1)))
        else if (roll < 0.7) conf = cap
        else if (d >= today) { conf = Math.floor(r() * cap); pend = 1 + Math.floor(r() * Math.min(3, cap - conf)) }
        else conf = Math.floor(r() * cap)
        for (let i = 0; i < conf + pend; i++) {
          const o = { item: it.name, dn: d, s: d, e: d + 1 }
          out.push({ id: id++, client: pick(r, NAMES), phone: phone(r), status: i < conf ? 'confirmed' : 'pending', ...o })
        }
      }
    }
  } else {
    const R = cfg.range, hw = hourWindow(cfg)
    for (const it of cfg.items) {
      const units = R.units[it.name] ?? ['day'], rules = R.rules?.[it.name] ?? {}
      let d = from - Math.floor(r() * 10)
      while (d < to) {
        const fin = units.reduce((x, y) => (RANK[y] < RANK[x] ? y : x), units[0])
        const u = units.length > 1 && r() < 0.35 ? pick(r, units.filter((x) => x !== fin)) : fin
        d += Math.floor(r() * 4) + (u === 'hour' ? 0 : 1 + Math.floor(r() * 4))
        const base = { item: it.name, unit: u }
        if (u === 'hour') {
          const w = rules.hour, a = w?.from ? toMin(w.from) : hw.A0, b = w?.to ? toMin(w.to) : hw.A1
          let m = a + 60 * Math.floor(r() * 3)
          for (let i = 0, n = 1 + Math.floor(r() * 3); i < n; i++) {
            const len = 60 * (1 + Math.floor(r() * 2))
            if (m + len > b) break
            mk({ ...base, s: d + m / 1440, e: d + (m + len) / 1440, t0: m, t1: m + len })
            m += len + 60 * Math.floor(r() * 3)
          }
          d += 1
        } else if (u === 'day') {
          const n = 1 + Math.floor(r() * 4), p = rules.day
          mk({ ...base, s: d, e: d + n, t0: p?.pick ? toMin(p.pick) : 540, t1: p?.ret ? toMin(p.ret) : 1080 }); d += n
        } else if (u === 'night') {
          const n = 1 + Math.floor(r() * 4), p = rules.night, t0 = p?.in ? toMin(p.in) : 840, t1 = p?.out ? toMin(p.out) : 720
          mk({ ...base, s: d + t0 / 1440, e: d + n + t1 / 1440, t0, t1 }); d += n
        } else if (u === 'week') {
          const n = 1 + Math.floor(r() * 2); mk({ ...base, s: d, e: d + 7 * n }); d += 7 * n
        } else {
          const j = jOf(d); let y = j.jy, m = j.jm + 1
          if (m > 12) { m = 1; y++ }
          const s = dnOfJ(y, m, 1); let y2 = y, m2 = m + 1
          if (m2 > 12) { m2 = 1; y2++ }
          const e = dnOfJ(y2, m2, 1)
          mk({ ...base, s, e }); d = e
        }
      }
    }
  }
  return out
}
