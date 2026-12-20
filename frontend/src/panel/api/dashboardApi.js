// API فیک پنل. نوع کسب‌وکار (و نوع جدول) و همه‌ی تنظیمات زمان‌بندی اینجا نگه داشته می‌شوند.
// با بک‌اند واقعی هر متد این شیء یک درخواست می‌شود و شکل پاسخ‌ها همین می‌ماند.
//
// برای دیدن هر نوع کسب‌وکار، یکی از این‌ها را به آدرس اضافه کن:
//   /?scenario=fixed      زمانی، نوبت ثابت
//   /?scenario=duration   زمانی، بر اساس مدت خدمت
//   /?scenario=capacity   ظرفیت‌محور (کلاس)
//   /?scenario=r-1        بازه‌ای (جدول ندارد)
// بیعانه برای هر فعالیت جدا تنظیم می‌شود (تنظیمات صفحه ← خدمات). برای دیدن نمونه‌ی همه‌ی فعالیت‌ها بیعانه‌گیر،
// &deposit=1 را هم اضافه کن (مثلاً /?scenario=fixed&deposit=1): وضعیت‌ها می‌شود «در انتظار پرداخت / تکمیل شده / لغو شده».
import * as M from '../data/bookingsModel.js'
import { cfgFromDraft } from '../data/draftAdapter.js'
import { seedPayments } from '../data/financeModel.js'
import { applyPageEdit, ensureService, pageEditOf, pageIssues } from '../data/pageModel.js'
import { DEFAULT_RULES, dayConflicts, freeStarts, hitByBlock, hitByClosure, latin, outsideCount, validateDay, validateManual, validateMove } from '../data/schedule.js'

export const DEFAULT_SCENARIO = 'fixed'

const toMinStr = (v) => { const [h, m] = String(v).split(':').map(Number); return h * 60 + m }
const wait = (ms) => new Promise((r) => setTimeout(r, ms))
const clone = (x) => JSON.parse(JSON.stringify(x))

const depositOn = () => new URLSearchParams(window.location.search).get('deposit') === '1'

function scenarioKey() {
  const q = new URLSearchParams(window.location.search).get('scenario')
  return q && M.DEMOS[q] ? q : DEFAULT_SCENARIO
}

// همان شکلی که از مراحل ثبت‌نام جمع می‌شود، به‌اضافه‌ی قوانین رزرو
function draftOf(key) {
  const d = M.DEMOS[key]
  const draft = {
    category: 'beauty', categoryOther: '',
    bookingModel: d.model,
    services: [],
    items: [],
    timed: d.timed ? { ...clone(d.timed), dur: { ...(d.timed.dur ?? {}) } } : null,
    capacity: d.model === 'capacity' ? { brk: 10, caps: d.caps, classes: clone(d.capacity.classes) } : { brk: 10, classes: {} },
    range: d.range ? clone(d.range) : { units: {}, rules: {} },
    pricing: {}, meta: {},
    rules: { ...DEFAULT_RULES }, approval: {},
    location: { mode: 'onsite', province: 'تهران', city: 'تهران', address: 'خیابان ولیعصر، پلاک ۱۲', pin: null },
    profile: { name: 'کسب‌وکار نمونه', slug: 'sample', short: 'نوبت‌دهی آنلاین، ساده و سریع', long: '', color: '#e8b04b', contacts: { phone: '09121234567' } },
  }
  d.items.forEach((name, i) => {
    ensureService(draft, name)
    const p = draft.pricing[name]
    for (const k of Object.keys(p.prices)) p.prices[k] = 150000 + i * 50000 + (k === 'one' ? 0 : 100000)
    p.cap = d.caps?.[name] ?? 1
    if (depositOn()) Object.assign(p, { free: false, fee: 50000, cancel: 'refund' })
    if (i === 0) draft.meta[name].needsApproval = true // نمونه: فقط اولین فعالیت تأیید دستی می‌خواهد
  })
  return draft
}

let S = null
function state() {
  if (S) return S
  const draft = draftOf(scenarioKey())
  const cfg = cfgFromDraft(draft), today = M.todayDn()
  const gen = M.generate(cfg, today)
  // فعالیت‌هایی که تأیید دستی ندارند و بیعانه هم نمی‌گیرند، خودکار تأیید شده‌اند
  for (const b of gen) { const it = cfg.items.find((x) => x.name === b.item); if (it && it.autoConfirm && !it.deposit) b.status = 'confirmed' }
  S = { draft, bookings: gen, cancelled: [], events: [], read: new Set(), payments: [], closures: [], blocks: [], days: {}, seq: 1000000 }
  // چند نمونه برای دیدن تعطیلی و ساعت خالی‌شده در جدول
  if (draft.bookingModel !== 'range') {
    S.days[today + 5] = { off: true }
    S.bookings = S.bookings.filter((b) => b.dn !== today + 5)
  }
  if (draft.bookingModel === 'timed') {
    const b = { id: ++S.seq, dn: today + 2, from: 14 * 60, to: 15 * 60, reason: '', repeat: 'once' }
    S.blocks.push(b)
    S.bookings = S.bookings.filter((x) => !hitByBlock(cfgFromDraft(draft), [x], b).length)
  }
  // چند درخواست تغییر نمونه با زمان پیشنهادیِ واقعاً خالی
  if (draft.bookingModel === 'timed') {
    S.bookings.filter((b) => b.dn > today && b.status === 'confirmed').slice(0, 3).forEach((b, idx) => {
      for (let day = b.dn + 1 + idx; day <= b.dn + 14; day++) {
        const list = freeStarts(stateOf(S), b.item, day, null), free = list[Math.min(list.length - 1, 2 + idx * 4)]
        if (free) { b.changeRequest = { dn: day, start: free.start, end: free.end }; b.flag = 'changereq'; break }
      }
    })
  }
  S.payments = seedPayments(cfg, draft, S.bookings, today)
  // یک نمونه لغو رزرو توسط مشتری برای دیدن اعلان
  if (draft.bookingModel !== 'range') S.events.push({ id: ++S.seq, type: 'customer-cancel', client: 'نیلوفر رحیمی', item: draft.items[0], bookingId: 0 })
  return S
}
const snapshot = () => {
  const s = state()
  return { draft: clone(s.draft), bookings: s.bookings.map((b) => ({ ...b })), cancelled: s.cancelled.map((b) => ({ ...b })), closures: clone(s.closures), blocks: clone(s.blocks), days: clone(s.days) }
}
const stateOf = (s) => ({ cfg: cfgFromDraft(s.draft), bookings: s.bookings, closures: s.closures, blocks: s.blocks, days: s.days })
const nowOf2 = () => { const n = new Date(); return { dn: M.todayDn(), min: n.getHours() * 60 + n.getMinutes() } }
const nowOf = () => { const n = new Date(); return { dn: M.todayDn(), min: n.getHours() * 60 + n.getMinutes() } }

// لغو رزروها: فعالیتِ بیعانه‌گیر رکورد «لغو شده» نگه می‌دارد، بقیه کامل حذف می‌شوند.
function retire(s, ids, cfg = cfgFromDraft(s.draft)) {
  const set = new Set(ids), hit = s.bookings.filter((b) => set.has(b.id))
  s.bookings = s.bookings.filter((b) => !set.has(b.id))
  // رسیدِ در انتظارِ رزروی که لغو شده دیگر لازم نیست بررسی شود
  s.payments = s.payments.filter((p) => !(set.has(p.bid) && p.status === 'pending'))
  s.cancelled.push(...hit.filter((b) => M.depositOf(cfg, b.item)).map((b) => ({ ...b, status: 'cancelled' })))
  return hit.length
}

// حساب کاربر (فیک). با بک‌اند واقعی هر متد یک درخواست می‌شود؛ رمز فعلی را سرور بررسی می‌کند.
let ACCOUNT = { first: 'مریم', last: 'احمدی', mobile: '09121234567', email: '', twoStep: false }

export const dashboardApi = {
  async getAccount() { await wait(200); return { ...ACCOUNT } },
  async saveAccount(inp) {
    await wait(300)
    ACCOUNT = { ...ACCOUNT, first: inp.first.trim(), last: inp.last.trim(), mobile: latin(inp.mobile).replace(/\s/g, ''), email: inp.email.trim() }
    return { ...ACCOUNT }
  },
  async changePassword({ current, next }) {
    await wait(350)
    if (!current) throw new Error('current')
    if (current === next) throw new Error('same')
    return { ok: true }
  },
  async setTwoStep(on) { await wait(200); ACCOUNT.twoStep = !!on; return { twoStep: ACCOUNT.twoStep } },
  async logout() { await wait(150); return { ok: true } },

  async getState() { await wait(250); return snapshot() },
  async getDashboard() { return this.getState() },

  async setBookingModel(model) {
    await wait(220)
    if (!['timed', 'capacity'].includes(model)) throw new Error('نوع رزرو نامعتبر است.')
    const s = state(), d = s.draft
    if (d.bookingModel === model) return snapshot()
    if (model === 'capacity') {
      d.capacity ??= {}
      d.capacity.brk ??= 10; d.capacity.caps ??= {}; d.capacity.classes ??= {}
      d.items.forEach((name, i) => { d.capacity.caps[name] ??= 10; d.capacity.classes[name] ??= { s: '09:00', e: '10:00', d: [0,1,2,3,4,5,6] } })
    } else {
      d.timed ??= { start: '09:00', end: '17:00', gap: 0, mode: 'fixed', slotDur: 30, off: [], dur: {} }
      d.timed.dur ??= {}; d.timed.off ??= []
      d.items.forEach((name) => { d.timed.dur[name] ??= 30 })
    }
    if (model === 'timed') {
      // هر روز، رزروها پشت‌سرهم از ساعت شروع چیده می‌شوند تا هیچ‌کدام روی هم نیفتند.
      // رزروی که در ساعت کاری جا نشود، همان‌جا می‌ماند و در «بیرون از برنامه» گزارش می‌شود.
      const t = d.timed, st0 = toMinStr(t.start), gap = t.gap || 0, perDay = new Map()
      for (const b of [...s.bookings].sort((x, y) => x.dn - y.dn || x.id - y.id)) {
        const dur = (t.mode === 'fixed' ? t.slotDur : t.dur?.[b.item]) || 30
        const at = perDay.get(b.dn) ?? st0
        perDay.set(b.dn, at + dur + gap)
        Object.assign(b, { start: at, end: at + dur, s: b.dn + at / 1440, e: b.dn + (at + dur) / 1440 })
      }
    } else {
      for (const b of s.bookings) { delete b.start; delete b.end; Object.assign(b, { s: b.dn, e: b.dn + 1 }) }
    }
    d.bookingModel = model
    return snapshot()
  },

  async saveSettings({ timed, capacity, rules, approval }) {
    await wait(300)
    const s = state()
    if (timed) s.draft.timed = clone(timed)
    if (capacity) s.draft.capacity = clone(capacity)
    if (rules) s.draft.rules = clone(rules)
    if (approval) s.draft.approval = clone(approval)
    const outside = outsideCount(stateOf(s), null, M.todayDn())
    return { ...snapshot(), outside }
  },

  async addClosure({ dn, reason = '', item = '', cancel = false }) {
    await wait(200)
    const s = state()
    if (s.closures.some((c) => c.dn === dn && (c.item || '') === item)) throw new Error('این روز قبلاً تعطیل شده است.')
    s.closures.push({ id: ++s.seq, dn, reason: reason.trim(), ...(item ? { item } : {}) })
    let removed = 0
    if (cancel) removed = retire(s, hitByClosure(s.bookings, dn, item).map((b) => b.id))
    return { removed }
  },
  async removeClosure(id) { await wait(150); const s = state(); s.closures = s.closures.filter((c) => c.id !== id); return { id } },

  async addBlock({ dn, from, to, reason = '', repeat = 'once', cancel = false }) {
    await wait(200)
    const s = state()
    if (!(to > from)) throw new Error('پایان باید بعد از شروع باشد.')
    const b = { id: ++s.seq, dn, from, to, reason: reason.trim(), repeat }
    s.blocks.push(b)
    let removed = 0
    if (cancel) removed = retire(s, hitByBlock(cfgFromDraft(s.draft), s.bookings, b).filter((x) => x.dn >= M.todayDn()).map((x) => x.id))
    return { removed }
  },
  async removeBlock(id) { await wait(150); const s = state(); s.blocks = s.blocks.filter((b) => b.id !== id); return { id } },

  async addBooking(inp) {
    await wait(250)
    const s = state(), cfg = cfgFromDraft(s.draft)
    const err = validateManual(stateOf(s), inp, nowOf())
    if (err) throw new Error(err)
    const base = { id: ++s.seq, client: inp.client.trim(), phone: M.fa(latin(inp.phone).replace(/\s/g, '').replace(/^(\d{4})(\d{3})(\d{4})$/, '$1 $2 $3')), status: inp.status ?? 'confirmed', item: inp.item, dn: inp.dn, manual: true }
    const b = cfg.model === 'timed'
      ? { ...base, start: inp.start, end: inp.end, s: inp.dn + inp.start / 1440, e: inp.dn + inp.end / 1440 }
      : { ...base, s: inp.dn, e: inp.dn + 1 }
    s.bookings.push(b)
    return { ...b }
  },

  // جابه‌جایی یک رزرو به روز، ساعت یا کلاس دیگر
  async moveBooking({ id, item, dn, start, end }) {
    await wait(250)
    const s = state(), cfg = cfgFromDraft(s.draft), b = s.bookings.find((x) => x.id === id)
    if (!b) throw new Error('این رزرو دیگر وجود ندارد.')
    const err = validateMove(stateOf(s), b, { item, dn, start, end }, nowOf())
    if (err) throw new Error(err)
    Object.assign(b, { item, dn }, cfg.model === 'timed' ? { start, end, s: dn + start / 1440, e: dn + end / 1440 } : { s: dn, e: dn + 1 })
    return { ...b }
  },

  // تنظیمات اختصاصی یک روز (day = null یعنی برگرد به پیش‌فرض)
  async setDay({ dn, day = null, cancel = false }) {
    await wait(250)
    const s = state(), err = validateDay(cfgFromDraft(s.draft), day)
    if (err) throw new Error(err)
    const hit = dayConflicts(stateOf(s), dn, day)
    if (day) s.days[dn] = clone(day); else delete s.days[dn]
    const removed = cancel ? retire(s, hit.map((b) => b.id)) : 0
    return { removed, outside: cancel ? 0 : hit.length }
  },

  async setStatus(id, status) {
    await wait(160)
    const b = state().bookings.find((x) => x.id === id)
    if (!b) throw new Error('booking not found')
    b.status = status
    // «ثبت پرداخت» از صفحه‌ی مشتریان، رسیدِ در انتظارِ همان رزرو را هم تأیید می‌کند
    if (status === 'confirmed') for (const p of state().payments) if (p.bid === id && p.status === 'pending') Object.assign(p, { status: 'approved', decided: nowOf2() })
    return { ...b }
  },

  // ───── مالی و پرداخت‌ها ─────
  async getFinance() {
    await wait(250)
    const s = state()
    return { draft: clone(s.draft), payments: s.payments.map((p) => ({ ...p })) }
  },
  // decision: 'approve' | 'reject' (با دلیل). تأیید، رزرو را «تکمیل شده» می‌کند؛ ردِ رسید رزرو را در انتظار پرداخت نگه می‌دارد تا مشتری دوباره بفرستد.
  async decidePayment(id, decision, reason = '') {
    await wait(220)
    const s = state(), p = s.payments.find((x) => x.id === id)
    if (!p || p.status !== 'pending') throw new Error('این پرداخت قبلاً بررسی شده است.')
    if (decision === 'approve') {
      p.status = 'approved'
      const b = s.bookings.find((x) => x.id === p.bid)
      if (b) b.status = 'confirmed'
    } else {
      p.status = 'rejected'; p.reason = reason
    }
    p.decided = nowOf2()
    return { ...p }
  },
  // ───── تنظیمات صفحه ─────
  async getPage() {
    await wait(140)
    const s = state(), today = M.todayDn(), counts = {}
    for (const b of s.bookings) if (b.dn >= today) counts[b.item] = (counts[b.item] ?? 0) + 1
    const full = clone(s.draft)
    return { edit: pageEditOf(full), full, counts }
  },
  async savePage(edit) {
    await wait(300)
    const s = state(), bad = pageIssues(edit, s.draft.bookingModel)
    if (bad.length) throw new Error(bad[0])
    const cfgOld = cfgFromDraft(s.draft), gone = new Set(s.draft.items.filter((n) => !edit.items.includes(n)))
    const removed = retire(s, s.bookings.filter((b) => gone.has(b.item)).map((b) => b.id), cfgOld)
    applyPageEdit(s.draft, clone(edit))
    return { removed }
  },

  async requestBookingChange(id, requested) {
    await wait(180)
    const s = state(), b = s.bookings.find(x => x.id === id)
    if (!b || b.status === 'cancelled') throw new Error('رزرو پیدا نشد.')
    if (s.draft.bookingModel !== 'timed') throw new Error('درخواست تغییر ساعت فقط برای رزرو زمانی فعال است.')
    const err = validateMove(stateOf(s), b, { item: b.item, dn: requested.dn, start: requested.start, end: requested.end }, nowOf())
    if (err) throw new Error(`این زمان خالی نیست: ${err}`)
    b.changeRequest = { dn: requested.dn, start: requested.start, end: requested.end }
    b.flag = 'changereq'
    return { ...b }
  },
  async customerCancelBooking(id) {
    await wait(160)
    const s = state(), b = s.bookings.find(x => x.id === id)
    if (!b) throw new Error('رزرو پیدا نشد.')
    s.events.push({ id: ++s.seq, type: 'customer-cancel', client: b.client, item: b.item, bookingId: b.id })
    retire(s, [id])
    return { id }
  },
  async decideChangeRequest(id, decision) {
    await wait(180)
    const s = state(), b = s.bookings.find(x => x.id === id), req = b?.changeRequest
    if (!b || (decision === 'approve' && !req)) throw new Error('درخواست تغییر زمان معتبر نیست.')
    if (decision === 'approve') {
      if (!Number.isInteger(req.dn) || !Number.isInteger(req.start) || !Number.isInteger(req.end)) throw new Error('زمان پیشنهادی معتبر نیست.')
      const err = validateMove(stateOf(s), b, { item: b.item, dn: req.dn, start: req.start, end: req.end }, nowOf())
      if (err) throw new Error(`زمان پیشنهادی دیگر خالی نیست: ${err}`)
      Object.assign(b, { dn: req.dn, start: req.start, end: req.end, s: req.dn + req.start / 1440, e: req.dn + req.end / 1440 })
    }
    delete b.changeRequest; delete b.flag
    return { ...b }
  },
  async cancelBooking(id) { await wait(160); retire(state(), [id]); return { id } },
  async markNotificationsRead(ids) { await wait(80); const s = state(); ids.forEach((id) => s.read.add(id)); return { ok: true } },
  async getNotifications() {
    await wait(120)
    const s = state(), items = [], fd = (n) => { const j = M.jOf(n); return `${M.fa(j.jy)}/${M.fa(j.jm)}/${M.fa(j.jd)}` }
    for (const b of s.bookings) {
      const r = b.changeRequest
      if (r || b.flag === 'changereq') {
        const cur = b.start != null ? `${fd(b.dn)} · ${M.hhmm(b.start)}` : fd(b.dn)
        items.push({ id: `change-${b.id}`, type: 'change', title: 'درخواست تغییر زمان', detail: `${b.client} · ${b.item}`, current: cur, requestedText: r ? `${fd(r.dn)} · ${M.hhmm(r.start)} تا ${M.hhmm(r.end)}` : '', bookingId: b.id, requested: r || null })
      }
    }
    for (const ev of s.events.filter((x) => x.type === 'customer-cancel')) items.push({ id: `cancel-${ev.id}`, type: 'cancel', title: 'لغو رزرو توسط مشتری', detail: `${ev.client} · ${ev.item}` })
    for (const p of s.payments.filter((x) => x.status === 'pending')) items.push({ id: `payment-${p.id}`, type: 'payment', title: 'تراکنش در انتظار بررسی', detail: `${p.client || 'مشتری'} · ${p.item || ''}`, paymentId: p.id })
    if (s.draft.bookingModel === 'capacity') {
      const today = M.todayDn(), seen = new Set(), count = new Map()
      for (const b of s.bookings) { const k = `${b.item}-${b.dn}`; count.set(k, (count.get(k) ?? 0) + 1) }
      for (const b of s.bookings) {
        const k = `${b.item}-${b.dn}`, cap = cfgFromDraft(s.draft).items.find((i) => i.name === b.item)?.cap || 0
        if (b.dn >= today && b.dn < today + 7 && cap > 0 && count.get(k) >= cap && !seen.has(k)) { seen.add(k); items.push({ id: `full-${k}`, type: 'full', title: 'ظرفیت یک فعالیت تکمیل شد', detail: `${b.item} · ${fd(b.dn)} · ${M.fa(count.get(k))} از ${M.fa(cap)} نفر` }) }
      }
    }
    // درخواست‌ها و تراکنش‌ها تا تصمیم‌گیری می‌مانند؛ لغو و تکمیل ظرفیت با خوانده شدن کم می‌شوند
    const shown = items.filter((n) => n.type === 'change' || n.type === 'payment' || !s.read.has(n.id))
    return { unread: shown.length, items: shown }
  },
}
