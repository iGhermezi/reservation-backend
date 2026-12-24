// API واقعی پنل صاحب کسب‌وکار.
// نام و شکل خروجی همهٔ متدها مثل نسخهٔ فیک است؛ پس ظاهر پنل عوض نمی‌شود.
// برای دیدن نسخهٔ نمونه (فیک)، ?scenario=fixed یا ?demo=1 را به آدرس اضافه کن.
//
// آنچه بک‌اند هنوز ندارد (و اینجا یا در مرورگر نگه داشته می‌شود یا خطای واضح می‌دهد):
//  - لیست رزروهای کسب‌وکار و تغییر وضعیت‌شان، رزرو دستی، جابه‌جایی، درخواست تغییر زمان
//  - مدل رزرو (زمانی/ظرفیتی)، فاصلهٔ بین نوبت‌ها، تأیید دستی، شرایط لغو، قوانین رزرو
//  - علت تعطیلی/مسدودی و تکرار آن، تنظیمات اختصاصی یک روز
//  - اطلاعات حساب، تغییر رمز با رمز فعلی، ورود دو مرحله‌ای
import * as M from '../data/bookingsModel.js'
import { DEFAULT_RULES, minToStr } from '../data/schedule.js'
import { pageEditOf, pageIssues, profileDefaults } from '../data/pageModel.js'
import { apiFetch } from '../../api/http.js'

const API = '/v1'
const ID_KEY = 'taima_business_id'
const LOCAL_KEY = 'taima_panel_local'
const ACCOUNT_KEY = 'taima_panel_account'
const ALL = [0, 1, 2, 3, 4, 5, 6]
const OWNER_KEYS = ['name', 'bio', 'edu', 'exp', 'license', 'phone', 'email']

const toMin = (v) => { const [h, m] = String(v).split(':').map(Number); return h * 60 + m }
const hhmmOf = (v) => minToStr(toMin(v))
const isoToDn = (iso) => { const [y, m, d] = String(iso).slice(0, 10).split('-').map(Number); return M.dn(y, m, d) }
const dnToIso = (dn) => new Date(dn * 864e5).toISOString().slice(0, 10)
const clone = (x) => JSON.parse(JSON.stringify(x))
const isNewImage = (u) => typeof u === 'string' && (u.startsWith('data:') || u.startsWith('blob:'))

// ───── ارتباط با سرور ─────
const goLogin = () => window.location.assign('/login?mode=business')

async function errText(r) {
  const data = await r.json().catch(() => ({}))
  const parts = Object.entries(data).map(([k, v]) => {
    const first = Array.isArray(v) ? v[0] : v
    return typeof first === 'object' ? `${k}: ${JSON.stringify(first)}` : (k === 'detail' ? String(first) : `${k}: ${first}`)
  })
  return parts.join(' | ') || `خطای سرور: ${r.status}`
}

async function json(path, options) {
  const r = await apiFetch(`${API}${path}`, options)
  if (r.status === 401) { goLogin(); throw new Error('ابتدا وارد حساب خود شوید.') }
  if (!r.ok) throw new Error(await errText(r))
  return r.status === 204 ? null : r.json()
}
const send = (method, path, data) => json(path, { method, body: data === undefined ? undefined : JSON.stringify(data) })
const sendForm = (method, path, form) => json(path, { method, body: form })

async function listAll(path) {
  const out = []
  for (let page = 1; page < 50; page++) {
    const data = await json(`${path}${path.includes('?') ? '&' : '?'}page=${page}`)
    if (Array.isArray(data)) return data
    out.push(...(data.results ?? []))
    if (!data.next) break
  }
  return out
}

// ───── چیزهایی که بک‌اند ندارد و موقتاً در مرورگر نگه داشته می‌شود ─────
const readAll = () => { try { return JSON.parse(localStorage.getItem(LOCAL_KEY)) ?? {} } catch { return {} } }
const localOf = (bid) => readAll()[bid] ?? {}
const patchLocal = (bid, patch) => { const all = readAll(); all[bid] = { ...(all[bid] ?? {}), ...patch }; localStorage.setItem(LOCAL_KEY, JSON.stringify(all)) }

// ───── خواندن کسب‌وکار ─────
async function businessId() {
  const saved = Number(localStorage.getItem(ID_KEY))
  if (saved) return saved
  const data = await json('/businesses/')
  const first = (data.results ?? data)[0]
  if (!first) throw new Error('برای این حساب هنوز کسب‌وکاری ساخته نشده است.')
  localStorage.setItem(ID_KEY, String(first.id))
  return first.id
}

async function loadAll() {
  let id = await businessId(), biz
  try { biz = await json(`/businesses/${id}/`) } catch (e) {
    if (!/not found/i.test(e.message)) throw e
    localStorage.removeItem(ID_KEY); id = await businessId(); biz = await json(`/businesses/${id}/`)
  }
  const [services, providers, gallery] = await Promise.all([
    listAll(`/businesses/${id}/services/`),
    listAll(`/businesses/${id}/providers/`),
    json(`/businesses/${id}/gallery/`).catch(() => []),
  ])
  const hours = {}, offs = {}
  await Promise.all(providers.map(async (p) => {
    hours[p.id] = await listAll(`/businesses/${id}/providers/${p.id}/working-hours/`)
    offs[p.id] = await listAll(`/businesses/${id}/providers/${p.id}/time-offs/`)
  }))
  return { id, biz, services, providers, gallery, hours, offs }
}

// جواب بک‌اند را به همان «پیش‌نویس» ویزارد تبدیل می‌کند که پنل می‌شناسد
function buildDraft({ biz, services, providers, gallery, hours }, local) {
  const names = services.map((s) => s.name)
  const model = local.bookingModel ?? (services.some((s) => (s.capacity ?? 1) > 1) ? 'capacity' : 'timed')
  const rows = (pid) => hours[pid] ?? []
  const provOf = (s) => s.providers?.[0] ?? providers[0]?.id
  const durOf = (s) => s.duration_minutes || s.min_minutes || 30

  const prim = rows(providers[0]?.id)
  const workDays = new Set(prim.map((r) => r.weekday))
  const same = services.length > 0 && services.every((s) => durOf(s) === durOf(services[0]) && s.step_minutes === durOf(s))
  const timed = {
    start: prim.length ? minToStr(Math.min(...prim.map((r) => toMin(r.start_time)))) : '09:00',
    end: prim.length ? minToStr(Math.max(...prim.map((r) => toMin(r.end_time)))) : '17:00',
    gap: local.gap ?? 0,
    mode: same ? 'fixed' : 'duration',
    slotDur: same ? durOf(services[0]) : null,
    off: prim.length ? ALL.filter((d) => !workDays.has(d)) : [6],
    dur: Object.fromEntries(services.map((s) => [s.name, durOf(s)])),
  }

  const classes = {}, caps = {}
  for (const s of services) {
    const r = rows(provOf(s))
    classes[s.name] = {
      d: [...new Set(r.map((x) => x.weekday))].sort((a, b) => a - b),
      s: r.length ? hhmmOf(r[0].start_time) : '09:00',
      e: r.length ? hhmmOf(r[0].end_time) : '10:00',
    }
    caps[s.name] = s.capacity || 1
  }

  const pricing = {}, meta = {}
  for (const s of services) {
    const dep = Number(s.deposit_amount) || 0
    pricing[s.name] = { prices: { one: Number(s.price) || 0 }, cap: s.capacity || 1, free: dep <= 0, fee: dep > 0 ? dep : null, cancel: dep > 0 ? (local.cancel?.[s.name] ?? 'refund') : null }
    meta[s.name] = {
      on: s.is_active !== false,
      days: model === 'capacity' ? classes[s.name].d : ALL.filter((d) => !timed.off.includes(d)),
      desc: s.description ?? '', photos: [], showPrice: true,
      needsApproval: local.needsApproval?.[s.name] ?? false,
    }
  }

  const op = biz.owner_profile ?? {}
  const owner = { photo: { on: !!biz.owner_photo_visible, v: biz.owner_photo ?? null } }
  for (const k of OWNER_KEYS) owner[k] = { on: !!op[k], v: op[k] ?? '' }

  return {
    category: biz.category ?? '', categoryOther: biz.category_other ?? '',
    bookingModel: model,
    services: names.map((name) => ({ name })), items: names,
    timed: model === 'timed' ? timed : null,
    capacity: model === 'capacity' ? { brk: 10, caps, classes } : { brk: 10, classes: {} },
    range: { units: {}, rules: {} },
    pricing, meta,
    rules: { ...DEFAULT_RULES, ...(local.rules ?? {}) }, approval: local.approval ?? {},
    location: {
      mode: biz.service_mode || 'onsite', province: biz.province ?? '', city: biz.city ?? '', address: biz.address ?? '',
      pin: biz.latitude && biz.longitude ? { lat: Number(biz.latitude), lng: Number(biz.longitude) } : null,
    },
    profile: profileDefaults({
      name: biz.name, slug: biz.slug, banner: biz.banner ?? null, avatar: biz.avatar ?? null,
      gallery: gallery.map((g) => g.image_url), color: biz.theme_color || '#e8b04b',
      short: biz.short_description ?? '', long: biz.description ?? '',
      contacts: biz.contacts ?? {}, owner,
    }),
  }
}

function offsOf({ providers, offs }, local) {
  const closures = [], blocks = []
  for (const t of offs[providers[0]?.id] ?? []) {
    const dn = isoToDn(t.date), reason = local.notes?.[t.id] ?? ''
    if (t.start_time == null && t.end_time == null) closures.push({ id: t.id, dn, reason })
    else blocks.push({ id: t.id, dn, from: toMin(t.start_time), to: toMin(t.end_time), reason, repeat: 'once' })
  }
  return { closures, blocks }
}

async function snapshot() {
  const raw = await loadAll(), local = localOf(raw.id)
  const { closures, blocks } = offsOf(raw, local)
  // لیست رزروها هنوز endpoint بک‌اند ندارد
  return { draft: buildDraft(raw, local), bookings: [], cancelled: [], closures, blocks, days: {} }
}

// ───── نوشتن ─────
async function shrink(url) {
  if (typeof document === 'undefined' || typeof createImageBitmap === 'undefined') return url
  try {
    const bmp = await createImageBitmap(await (await fetch(url)).blob())
    const k = Math.min(1, 1400 / Math.max(bmp.width, bmp.height))
    const c = document.createElement('canvas')
    c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k)
    c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height)
    return c.toDataURL('image/jpeg', 0.78)
  } catch { return url }
}
const toBlob = async (u) => (await fetch(await shrink(u))).blob()

async function syncHours(bid, pid, existing, desired) {
  const key = (r) => `${r.weekday}|${hhmmOf(r.start_time)}|${hhmmOf(r.end_time)}`
  const want = new Map(desired.map((d) => [`${d.weekday}|${d.start}|${d.end}`, d]))
  const have = new Map(existing.map((r) => [key(r), r]))
  for (const [k, r] of have) if (!want.has(k)) await send('DELETE', `/businesses/${bid}/providers/${pid}/working-hours/${r.id}/`)
  for (const [k, d] of want) if (!have.has(k)) await send('POST', `/businesses/${bid}/providers/${pid}/working-hours/`, { weekday: d.weekday, start_time: d.start, end_time: d.end })
}

const businessBody = (e) => {
  const p = e.profile
  const contacts = Object.fromEntries(Object.entries(p.contacts ?? {}).map(([k, v]) => [k, String(v ?? '').trim()]).filter(([, v]) => v))
  const owner = Object.fromEntries(OWNER_KEYS.filter((k) => p.owner?.[k]?.on && String(p.owner[k].v ?? '').trim()).map((k) => [k, String(p.owner[k].v).trim()]))
  const body = {
    name: p.name, slug: p.slug, city: e.location.city ?? '',
    description: (p.long || p.short || '').slice(0, 1500), short_description: (p.short ?? '').slice(0, 120),
    category: e.category || '', category_other: e.category === 'other' ? e.categoryOther : '',
    theme_color: p.color, province: e.location.province ?? '', address: e.location.address ?? '',
    service_mode: e.location.mode || 'onsite', contacts, owner_profile: owner, owner_photo_visible: !!p.owner?.photo?.on,
    latitude: e.location.pin ? Number(e.location.pin.lat).toFixed(6) : null,
    longitude: e.location.pin ? Number(e.location.pin.lng).toFixed(6) : null,
  }
  return body
}

const unsupported = (what) => async () => { throw new Error(`${what} هنوز در بک‌اند پشتیبانی نمی‌شود.`) }

const payStatus = { pending_review: 'pending', approved: 'approved', rejected: 'rejected', expired: 'rejected', cancelled: 'rejected' }
const NO_IMG = `data:image/svg+xml;charset=utf-8,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="420" height="240"><rect width="420" height="240" fill="#f4f1ea"/><text x="210" y="125" text-anchor="middle" font-size="16" fill="#6b7280">تصویر رسید در دسترس نیست</text></svg>')}`

async function receiptImage(id) {
  try {
    const r = await apiFetch(`${API}/receipts/${id}/image/`)
    if (!r.ok) return NO_IMG
    return URL.createObjectURL(await r.blob())
  } catch { return NO_IMG }
}

function toPayment(r, img) {
  const t = new Date(r.uploaded_at), dn = M.dn(t.getFullYear(), t.getMonth() + 1, t.getDate())
  const at = { dn, min: t.getHours() * 60 + t.getMinutes() }
  const st = payStatus[r.status] ?? 'pending'
  const p = {
    id: r.id, bid: r.appointment, client: 'مشتری', phone: '', item: '', amount: r.verified_amount ?? 0,
    when: { dn }, at, status: st, receipt: img,
  }
  if (st === 'rejected') p.reason = r.rejection_reason || (r.status === 'expired' ? 'مهلت پرداخت تمام شد' : r.status === 'cancelled' ? 'رزرو لغو شد' : '')
  if (r.reviewed_at) { const d = new Date(r.reviewed_at); p.decided = { dn: M.dn(d.getFullYear(), d.getMonth() + 1, d.getDate()), min: d.getHours() * 60 + d.getMinutes() } }
  return p
}

async function loadReceipts(bid) {
  const list = await json(`/businesses/${bid}/receipts/?status=all`)
  const imgs = await Promise.all(list.map((r, i) => (r.status === 'pending_review' || i < 20 ? receiptImage(r.id) : NO_IMG)))
  return list.map((r, i) => toPayment(r, imgs[i]))
}

async function removeOff(id) {
  const bid = await businessId()
  const providers = await listAll(`/businesses/${bid}/providers/`)
  const first = (await listAll(`/businesses/${bid}/providers/${providers[0].id}/time-offs/`)).find((t) => t.id === id)
  if (!first) return { id }
  for (const p of providers) {
    for (const t of await listAll(`/businesses/${bid}/providers/${p.id}/time-offs/`)) {
      if (t.date === first.date && (t.start_time ?? null) === (first.start_time ?? null) && (t.end_time ?? null) === (first.end_time ?? null)) {
        await send('DELETE', `/businesses/${bid}/providers/${p.id}/time-offs/${t.id}/`)
      }
    }
  }
  return { id }
}

async function addOff({ dn, from, to, reason }) {
  const bid = await businessId()
  const providers = await listAll(`/businesses/${bid}/providers/`)
  if (!providers.length) throw new Error('ارائه‌دهنده‌ای ثبت نشده است.')
  let firstId = null
  for (const p of providers) {
    const body = { date: dnToIso(dn), ...(from != null ? { start_time: minToStr(from), end_time: minToStr(to) } : {}) }
    const t = await send('POST', `/businesses/${bid}/providers/${p.id}/time-offs/`, body)
    if (firstId == null) firstId = t.id
  }
  if (reason && firstId != null) patchLocal(bid, { notes: { ...(localOf(bid).notes ?? {}), [firstId]: reason } })
}

const real = {
  // ───── حساب ─────
  async getAccount() { try { return { first: '', last: '', mobile: '', email: '', twoStep: false, ...JSON.parse(localStorage.getItem(ACCOUNT_KEY)) } } catch { return { first: '', last: '', mobile: '', email: '', twoStep: false } } },
  async saveAccount(inp) {
    const acc = { ...(await this.getAccount()), first: inp.first.trim(), last: inp.last.trim(), mobile: String(inp.mobile).replace(/\s/g, ''), email: inp.email.trim() }
    localStorage.setItem(ACCOUNT_KEY, JSON.stringify(acc)); return acc
  },
  changePassword: unsupported('تغییر رمز با رمز فعلی'),
  setTwoStep: unsupported('ورود دو مرحله‌ای'),
  async logout() {
    localStorage.removeItem('taima_access'); localStorage.removeItem('taima_refresh'); localStorage.removeItem(ID_KEY)
    return { ok: true }
  },

  // ───── وضعیت کلی ─────
  getState: snapshot,
  async getDashboard() { return snapshot() },

  setBookingModel: unsupported('تغییر نوع رزرو'),

  async saveSettings({ timed, capacity, rules, approval }) {
    const raw = await loadAll(), local = localOf(raw.id), model = buildDraft(raw, local).bookingModel
    if (model === 'timed' && timed && raw.providers.length) {
      for (const s of raw.services) {
        if (s.duration_type !== 'fixed') continue
        const dur = timed.mode === 'fixed' ? timed.slotDur : timed.dur?.[s.name]
        if (!dur) continue
        const step = timed.mode === 'fixed' ? dur : 15
        if (s.duration_minutes !== dur || s.step_minutes !== step) await send('PATCH', `/businesses/${raw.id}/services/${s.id}/`, { duration_minutes: dur, step_minutes: step })
      }
      const desired = ALL.filter((d) => !(timed.off ?? []).includes(d)).map((weekday) => ({ weekday, start: timed.start, end: timed.end }))
      for (const pr of raw.providers) await syncHours(raw.id, pr.id, raw.hours[pr.id] ?? [], desired)
      patchLocal(raw.id, { gap: timed.gap || 0 })
    }
    if (model === 'capacity' && capacity) {
      for (const s of raw.services) {
        const c = capacity.classes?.[s.name], cap = capacity.caps?.[s.name]
        const pid = s.providers?.[0]
        if (cap && cap !== s.capacity) await send('PATCH', `/businesses/${raw.id}/services/${s.id}/`, { capacity: cap })
        if (c && pid) await syncHours(raw.id, pid, raw.hours[pid] ?? [], c.d.map((weekday) => ({ weekday, start: c.s, end: c.e })))
      }
    }
    if (rules) patchLocal(raw.id, { rules: clone(rules) })
    if (approval) patchLocal(raw.id, { approval: clone(approval) })
    return { ...(await snapshot()), outside: 0 }
  },

  // ───── تعطیلی و مسدودی (از time-offs بک‌اند؛ برای همهٔ ارائه‌دهنده‌ها) ─────
  async addClosure({ dn, reason = '', item = '' }) {
    if (item) throw new Error('تعطیلی فقط برای یک فعالیت هنوز در بک‌اند پشتیبانی نمی‌شود؛ کل روز را تعطیل کنید.')
    const s = await snapshot()
    if (s.closures.some((c) => c.dn === dn)) throw new Error('این روز قبلاً تعطیل شده است.')
    await addOff({ dn, reason: reason.trim() })
    return { removed: 0 }
  },
  removeClosure: removeOff,
  async addBlock({ dn, from, to, reason = '' }) {
    if (!(to > from)) throw new Error('پایان باید بعد از شروع باشد.')
    await addOff({ dn, from, to, reason: reason.trim() })
    return { removed: 0 }
  },
  removeBlock: removeOff,

  // ───── رزروها: endpoint مدیریتی در بک‌اند نیست ─────
  addBooking: unsupported('ثبت رزرو دستی'),
  moveBooking: unsupported('جابه‌جایی رزرو'),
  setDay: unsupported('تنظیمات اختصاصی یک روز'),
  setStatus: unsupported('تغییر وضعیت رزرو'),
  cancelBooking: unsupported('لغو رزرو توسط صاحب کسب‌وکار'),
  requestBookingChange: unsupported('درخواست تغییر زمان'),
  customerCancelBooking: unsupported('لغو توسط مشتری'),
  decideChangeRequest: unsupported('بررسی درخواست تغییر زمان'),

  // ───── مالی (رسیدها) ─────
  async getFinance() {
    const raw = await loadAll()
    return { draft: buildDraft(raw, localOf(raw.id)), payments: await loadReceipts(raw.id) }
  },
  async decidePayment(id, decision, reason = '', amount = 0) {
    const bid = await businessId()
    const p = (await loadReceipts(bid)).find((x) => x.id === id)
    if (!p || p.status !== 'pending') throw new Error('این پرداخت قبلاً بررسی شده است.')
    if (decision === 'approve') {
      if (!(amount >= 1)) throw new Error('برای تأیید، مبلغ واریزی را در بخش «مالی و پرداخت‌ها» وارد کنید.')
      await send('POST', `/businesses/${bid}/receipts/${id}/approve/`, { verified_amount: amount })
      return { ...p, amount, status: 'approved' }
    }
    await send('POST', `/businesses/${bid}/receipts/${id}/reject/`, { reason: reason || 'رد شد' })
    return { ...p, status: 'rejected', reason }
  },

  // ───── تنظیمات صفحه ─────
  async getPage() {
    const raw = await loadAll(), draft = buildDraft(raw, localOf(raw.id))
    return { edit: pageEditOf(draft), full: draft, counts: {} }
  },
  async savePage(edit) {
    const raw = await loadAll(), local = localOf(raw.id), draft = buildDraft(raw, local)
    const bad = pageIssues(edit, draft.bookingModel)
    if (bad.length) throw new Error(bad[0])
    const bid = raw.id, p = edit.profile

    // ۱) اطلاعات متنی
    const body = businessBody(edit)
    if (p.banner === null && raw.biz.banner) body.banner = null
    if (p.avatar === null && raw.biz.avatar) body.avatar = null
    if (!p.owner?.photo?.v && raw.biz.owner_photo) body.owner_photo = null
    await send('PATCH', `/businesses/${bid}/`, body)

    // ۲) عکس‌های تازه
    const form = new FormData()
    let any = false
    if (isNewImage(p.banner)) { form.append('banner', await toBlob(p.banner), 'banner.jpg'); any = true }
    if (isNewImage(p.avatar)) { form.append('avatar', await toBlob(p.avatar), 'avatar.jpg'); any = true }
    if (isNewImage(p.owner?.photo?.v)) { form.append('owner_photo', await toBlob(p.owner.photo.v), 'owner.jpg'); any = true }
    if (any) await sendForm('PATCH', `/businesses/${bid}/`, form)

    // ۳) گالری
    const keep = new Set(p.gallery)
    for (const g of raw.gallery) if (!keep.has(g.image_url)) await send('DELETE', `/businesses/${bid}/gallery/${g.id}/`)
    let order = raw.gallery.length
    for (const url of p.gallery.filter(isNewImage)) {
      const f = new FormData()
      f.append('image', await toBlob(url), 'gallery.jpg'); f.append('sort_order', String(order++))
      await sendForm('POST', `/businesses/${bid}/gallery/`, f)
    }

    // ۴) فعالیت‌ها
    const byName = new Map(raw.services.map((s) => [s.name, s]))
    for (const s of raw.services) if (!edit.items.includes(s.name)) await send('DELETE', `/businesses/${bid}/services/${s.id}/`)
    for (const name of edit.items) {
      const pr = edit.pricing[name], m = edit.meta[name]
      const common = {
        description: m.desc ?? '', price: String(Math.round(Object.values(pr.prices)[0] || 0)),
        deposit_amount: pr.free === false ? String(Math.round(pr.fee || 0)) : null,
        capacity: pr.cap || 1, is_active: m.on !== false,
      }
      const old = byName.get(name)
      if (old) { await send('PATCH', `/businesses/${bid}/services/${old.id}/`, common); continue }
      let pid = raw.providers[0]?.id
      if (draft.bookingModel === 'capacity') {
        pid = (await send('POST', `/businesses/${bid}/providers/`, { display_name: name.slice(0, 100) })).id
        for (const weekday of m.days?.length ? m.days : [0, 2, 4]) await send('POST', `/businesses/${bid}/providers/${pid}/working-hours/`, { weekday, start_time: '18:00', end_time: '19:00' })
      }
      await send('POST', `/businesses/${bid}/services/`, { name: name.slice(0, 100), ...common, duration_type: 'fixed', duration_minutes: draft.bookingModel === 'capacity' ? 60 : 30, step_minutes: draft.bookingModel === 'capacity' ? 60 : 15, providers: pid ? [pid] : [] })
    }

    // ۵) چیزهایی که بک‌اند ندارد
    patchLocal(bid, {
      cancel: Object.fromEntries(edit.items.map((n) => [n, edit.pricing[n].cancel])),
      needsApproval: Object.fromEntries(edit.items.map((n) => [n, !!edit.meta[n].needsApproval])),
    })
    return { removed: 0 }
  },

  // ───── اعلان‌ها (فعلاً فقط تراکنش‌های در انتظار) ─────
  async getNotifications() {
    const bid = await businessId()
    const pending = (await loadReceipts(bid)).filter((p) => p.status === 'pending')
    const items = pending.map((p) => ({ id: `payment-${p.id}`, type: 'payment', title: 'تراکنش در انتظار بررسی', detail: 'رسید پرداخت جدید', paymentId: p.id }))
    return { unread: items.length, items }
  },
  async markNotificationsRead() { return { ok: true } },
}

export const dashboardApi = real