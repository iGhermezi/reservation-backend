import { defaults } from './scheduleRules.js'

export const ALL_DAYS = [0, 1, 2, 3, 4, 5, 6]
export const CATS = { car: 'اجاره خودرو', clinic: 'پزشکی و درمانی', garage: 'خدمات و تعمیرات', house: 'اقامتگاه و ملک', beauty: 'آرایشی و زیبایی', storage: 'اجاره کالا و انبار', other: 'سایر' }
export const MODES = { onsite: 'فقط حضوری', remote: 'فقط دورکاری', both: 'حضوری و دورکاری' }
export const CANCEL = [
  ['refund', 'بیعانه برگردانده می‌شود', 'اگر مشتری لغو کند، مبلغ بیعانه به او برمی‌گردد.'],
  ['none', 'بیعانه برگردانده نمی‌شود', 'با لغو رزرو، بیعانه سوخت می‌شود.'],
  ['credit', 'از هزینه‌ی بعدی کم می‌شود', 'بیعانه برگشت نمی‌خورد، ولی در رزرو بعدی مشتری از قیمت کسر می‌شود.'],
]
export const MAX_PHOTOS = 4
export const MAX_GALLERY = 8

const clone = (x) => JSON.parse(JSON.stringify(x))
export const emptyMeta = (days = ALL_DAYS) => ({ on: true, days: [...days], desc: '', photos: [], showPrice: true, needsApproval: false })
export const emptyPricing = (units = null) => ({ prices: units ? Object.fromEntries(units.map((u) => [u, null])) : { one: null }, cap: 1, free: true, fee: null, cancel: null })
export const priceKeys = (draft, name) => (draft.bookingModel === 'range' ? draft.range.units[name] ?? [] : ['one'])

export function profileDefaults(p = {}) {
  const own = (k) => ({ on: false, v: k === 'photo' ? null : '', ...(p.owner?.[k] ?? {}) })
  return {
    name: '', slug: '', banner: null, avatar: null, gallery: [], color: '#e8b04b', short: '', long: '', ...p,
    contacts: { phone: '', whatsapp: '', telegram: '', instagram: '', website: '', email: '', ...(p.contacts ?? {}) },
    owner: Object.fromEntries(['photo', 'name', 'bio', 'edu', 'exp', 'license', 'phone', 'email'].map((k) => [k, own(k)])),
  }
}

export function ensureService(d, name) {
  if (!d.items.includes(name)) d.items.push(name)
  d.timed && (d.timed.dur ??= {})
  if (d.bookingModel === 'timed') d.timed.dur[name] ??= 30
  if (d.bookingModel === 'capacity') d.capacity.classes[name] ??= { d: [0, 2, 4], s: '18:00', e: '19:00' }
  if (d.bookingModel === 'range') {
    d.range.units[name] ??= ['day']
    d.range.rules[name] ??= {}
    for (const u of d.range.units[name]) d.range.rules[name][u] ??= defaults(u)
  }
  d.pricing ??= {}; d.meta ??= {}
  d.pricing[name] ??= emptyPricing(d.bookingModel === 'range' ? d.range.units[name] : null)
  d.meta[name] ??= emptyMeta(d.bookingModel === 'capacity' ? d.capacity.classes[name].d : ALL_DAYS)
  d.services = d.items.map((n) => ({ name: n }))
}

export function dropService(d, name) {
  d.items = d.items.filter((n) => n !== name)
  d.services = d.items.map((n) => ({ name: n }))
  for (const bag of [d.timed?.dur, d.capacity?.classes, d.capacity?.caps, d.range?.units, d.range?.rules, d.pricing, d.meta]) if (bag) delete bag[name]
}

export function pageEditOf(d) {
  const e = { category: d.category ?? '', categoryOther: d.categoryOther ?? '', location: clone(d.location ?? { mode: 'onsite', province: '', city: '', address: '', pin: null }), profile: profileDefaults(clone(d.profile ?? {})), items: [...d.items], pricing: {}, meta: {} }
  const tmp = clone(d)
  for (const n of d.items) {
    ensureService(tmp, n)
    e.pricing[n] = clone(tmp.pricing[n])
    if (e.pricing[n].cap == null && d.capacity?.caps?.[n]) e.pricing[n].cap = d.capacity.caps[n]
    e.meta[n] = clone(tmp.meta[n])
    if (d.bookingModel === 'capacity') e.meta[n].days = [...d.capacity.classes[n].d]
  }
  return e
}

export function applyPageEdit(d, e) {
  d.category = e.category; d.categoryOther = e.categoryOther
  d.location = clone(e.location); d.profile = clone(e.profile)
  const keep = new Set(e.items)
  for (const n of [...d.items]) if (!keep.has(n)) dropService(d, n)
  d.items = d.items.filter((n) => keep.has(n))
  for (const n of e.items) {
    ensureService(d, n)
    d.pricing[n] = clone(e.pricing[n]); d.meta[n] = clone(e.meta[n])
    if (d.bookingModel === 'capacity') d.capacity.classes[n].d = [...e.meta[n].days].sort((a, b) => a - b)
  }
  d.items = [...e.items]
  d.services = d.items.map((n) => ({ name: n }))
  return d
}

export function pageIssues(e, model) {
  const out = []
  if (!e.profile.name.trim()) out.push('نام تجاری را وارد کنید.')
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(e.profile.slug) || e.profile.slug.length < 3 || e.profile.slug.length > 30) out.push('لینک صفحه باید ۳ تا ۳۰ حرف انگلیسی کوچک، عدد یا خط تیره باشد.')
  if (e.category === 'other' && e.categoryOther.trim().length < 2) out.push('نوع کسب‌وکار را بنویسید.')
  if (!e.items.length) out.push('حداقل یک فعالیت لازم است.')
  for (const n of e.items) {
    const p = e.pricing[n], m = e.meta[n]
    if (!p || !m) continue
    const prices = Object.values(p.prices)
    if (prices.some((v) => !(v >= 1))) out.push(`${n}: قیمت را وارد کنید.`)
    else if (!(p.cap >= 1)) out.push(`${n}: ظرفیت را وارد کنید.`)
    else if (p.free === false && !(p.fee >= 1)) out.push(`${n}: مبلغ بیعانه را وارد کنید.`)
    else if (p.free === false && p.fee > Math.min(...prices)) out.push(`${n}: بیعانه نباید از کمترین قیمت بیشتر باشد.`)
    else if (p.free === false && !p.cancel) out.push(`${n}: شرایط لغو را انتخاب کنید.`)
    else if (m.on && !m.days.length) out.push(`${n}: حداقل یک روز هفته را انتخاب کنید.`)
  }
  return out
}
