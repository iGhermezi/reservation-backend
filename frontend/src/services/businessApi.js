import { draft } from '../stores/setupDraft.js'
import { getAccessToken } from '../api/auth.js'
import { apiFetch } from '../api/http.js'
import { fakePage } from './fakeApi.js'
// مثل listingsApi: تا وقتی بک‌اند آماده نیست از mock استفاده می‌شود.
// پیش‌فرض API واقعی است؛ برای mock در .env بنویس: VITE_USE_MOCK=true
const useMock = import.meta.env.VITE_USE_MOCK === 'true'

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

// ── ذخیره‌ی موقت در حافظه (با رفرش پاک می‌شود، مثل بقیه‌ی mockها) ──
const mockPages = new Map() // slug -> کپی کامل draft
const mockBookings = new Map() // slug -> [رزروها]

// عکس‌ها را کوچک و به data-url تبدیل می‌کند
async function pack(url) {
  if (!url || url.startsWith('data:')) return url
  try {
    const bmp = await createImageBitmap(await (await fetch(url)).blob())
    const k = Math.min(1, 1400 / Math.max(bmp.width, bmp.height))
    const c = document.createElement('canvas')
    c.width = Math.round(bmp.width * k)
    c.height = Math.round(bmp.height * k)
    c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height)
    return c.toDataURL('image/jpeg', 0.78)
  } catch {
    return null
  }
}

// ── ارسال به بک‌اند واقعی ──
const API = '/v1'

// خطای بک‌اند ({"city":["..."]}) را به متن خوانا تبدیل می‌کند
async function errorText(response) {
  const data = await response.json().catch(() => ({}))
  const parts = Object.entries(data).map(([key, value]) => {
    const first = Array.isArray(value) ? value[0] : value
    return `${key}: ${typeof first === 'object' ? JSON.stringify(first) : first}`
  })
  return parts.join(' | ') || `خطای سرور: ${response.status}`
}

const toBlob = async (dataUrl) => (await fetch(dataUrl)).blob()

// بنر، آواتار و عکس صاحب کسب‌وکار با یک PATCH؛ هر عکس گالری با یک POST جدا
async function uploadImages(id, copy) {
  const p = copy.profile
  const form = new FormData()
  let any = false

  if (p.banner) { form.append('banner', await toBlob(p.banner), 'banner.jpg'); any = true }
  if (p.avatar) { form.append('avatar', await toBlob(p.avatar), 'avatar.jpg'); any = true }
  if (p.owner.photo.on && p.owner.photo.v) {
    form.append('owner_photo', await toBlob(p.owner.photo.v), 'owner.jpg')
    any = true
  }

  if (any) {
    const r = await apiFetch(`${API}/businesses/${id}/`, { method: 'PATCH', body: form })
    if (!r.ok) return `عکس‌ها: ${await errorText(r)}`
  }

  for (const [i, url] of p.gallery.entries()) {
    const f = new FormData()
    f.append('image', await toBlob(url), `gallery-${i + 1}.jpg`)
    f.append('sort_order', String(i))
    const r = await apiFetch(`${API}/businesses/${id}/gallery/`, { method: 'POST', body: f })
    if (!r.ok) return `گالری: ${await errorText(r)}`
  }
  return ''
}

async function postJson(path, data) {
  const r = await apiFetch(`${API}${path}`, {
    method: 'POST',
    body: JSON.stringify(data),
  })
  if (!r.ok) throw new Error(`${path} → ${await errorText(r)}`)
  return r.json()
}

const toMinutes = (hhmm) => {
  const [h, m] = hhmm.split(':').map(Number)
  return h * 60 + m
}

const firstPrice = (pricing) => Object.values(pricing?.prices ?? {}).find((v) => v >= 1) ?? 0

function serviceBody(copy, name, providerId) {
  const pr = copy.pricing[name] ?? {}
  let minutes = 30
  let step = 15

  if (copy.bookingModel === 'capacity') {
    const c = copy.capacity.classes[name]
    minutes = toMinutes(c.e) - toMinutes(c.s)
    step = minutes
  } else {
    const t = copy.timed
    minutes = t.mode === 'fixed' ? t.slotDur : t.dur[name]
    step = t.mode === 'fixed' ? minutes : 15
  }

  return {
    name: name.slice(0, 100),
    description: '',
    price: String(Math.round(firstPrice(pr))),
    duration_type: 'fixed',
    duration_minutes: minutes,
    step_minutes: step,
    deposit_amount: pr.free === false ? String(Math.round(pr.fee || 0)) : null,
    capacity: pr.cap || 1,
    providers: [providerId],
    is_active: true,
  }
}

// ارائه‌دهنده، خدمت‌ها و ساعت کاری را می‌سازد؛ در صورت خطا متن خطا را برمی‌گرداند
async function sendCatalog(id, copy) {
  const names = copy.items
  if (!names.length) return ''

  try {
    if (copy.bookingModel === 'capacity') {
      // هر کلاس روز و ساعت خودش را دارد؛ برای هر کلاس یک ارائه‌دهنده می‌سازیم
      for (const name of names) {
        const c = copy.capacity.classes[name]
        const provider = await postJson(`/businesses/${id}/providers/`, {
          display_name: name.slice(0, 100),
        })
        await postJson(`/businesses/${id}/services/`, serviceBody(copy, name, provider.id))
        for (const day of c.d) {
          await postJson(`/businesses/${id}/providers/${provider.id}/working-hours/`, {
            weekday: day,
            start_time: c.s,
            end_time: c.e,
          })
        }
      }
      return ''
    }

    const owner = copy.profile.owner.name
    const provider = await postJson(`/businesses/${id}/providers/`, {
      display_name: ((owner.on && owner.v) || copy.profile.name).slice(0, 100),
    })
    for (const name of names) {
      await postJson(`/businesses/${id}/services/`, serviceBody(copy, name, provider.id))
    }
    for (let day = 0; day < 7; day++) {
      if (copy.timed.off.includes(day)) continue
      await postJson(`/businesses/${id}/providers/${provider.id}/working-hours/`, {
        weekday: day,
        start_time: copy.timed.start,
        end_time: copy.timed.end,
      })
    }
    return ''
  } catch (e) {
    return `خدمت‌ها: ${e.message}`
  }
}

// چیزهایی که بک‌اند هنوز فیلدش را ندارد؛ پنل از همین‌جا می‌خواند (فقط در همین مرورگر)
function rememberLocal(id, copy) {
  const all = JSON.parse(localStorage.getItem('taima_panel_local') || '{}')
  all[id] = {
    ...all[id],
    bookingModel: copy.bookingModel || 'timed',
    cancel: Object.fromEntries(copy.items.map((n) => [n, copy.pricing[n]?.cancel ?? null])),
  }
  localStorage.setItem('taima_panel_local', JSON.stringify(all))
}

// ساخت کسب‌وکار روی بک‌اند واقعی (نیاز به توکن ورود)
async function createRemoteBusiness(copy) {
  if (!getAccessToken()) return { ok: false, message: 'ابتدا وارد حساب خود شوید.' }

  const p = copy.profile
  const loc = copy.location ?? {}

  const contacts = Object.fromEntries(
    Object.entries(p.contacts)
      .map(([k, v]) => [k, String(v).trim()])
      .filter(([, v]) => v),
  )
  // فقط مواردی که صاحب کسب‌وکار «نمایش» را برایشان روشن کرده
  const owner = Object.fromEntries(
  Object.entries(p.owner)
    .filter(([k]) => k !== 'photo')
    .map(([k, f]) => [k, { on: !!f.on, v: (f.v ?? '').trim() }]),
)
  const body = {
    name: p.name,
    slug: p.slug,
    city: loc.city ?? '',
    description: (p.long || p.short || '').slice(0, 1500),
    short_description: (p.short ?? '').slice(0, 120),
    is_active: true,
    category: copy.category || '',
    category_other: copy.category === 'other' ? copy.categoryOther : '',
    theme_color: p.color,
    province: loc.province ?? '',
    address: loc.address ?? '',
    service_mode: loc.mode || 'onsite',
    contacts,
    owner_profile: owner,
    owner_photo_visible: !!p.owner.photo.on,
  }
  if (loc.pin) {
    body.latitude = Number(loc.pin.lat).toFixed(6)
    body.longitude = Number(loc.pin.lng).toFixed(6)
  }

  const response = await apiFetch(`${API}/businesses/`, {
    method: 'POST',
    body: JSON.stringify(body),
  })
   if (!response.ok) {
    const data = await response.clone().json().catch(() => ({}))
    if (data.slug) {
      return { ok: false, message: 'این آدرس صفحه قبلاً استفاده شده است؛ یک آدرس دیگر بنویسید.' }
    }
    return { ok: false, message: await errorText(response) }
  }

  const created = await response.json()
  localStorage.setItem('taima_business_id', String(created.id))
  // از اینجا به بعد کسب‌وکار ساخته شده؛ هیچ خطایی نباید «انتشار ناموفق» نشان دهد
  let problems
  try {
    rememberLocal(created.id, copy)
    const imageError = await uploadImages(created.id, copy)
    const catalogError = await sendCatalog(created.id, copy)
    problems = [imageError, catalogError].filter(Boolean).join(' | ')
  } catch {
    problems = 'بخشی از اطلاعات (مثل عکس‌ها یا خدمت‌ها) ذخیره نشد؛ از پنل بررسی کنید.'
  }
  // تلاش دوباره «آدرس تکراری» می‌دهد، پس وارد پنل می‌شویم و آنجا هشدار می‌دهیم
  if (problems) sessionStorage.setItem('taima_publish_warning', `کسب‌وکار ساخته شد ولی ${problems}`)
  return { ok: true }
}

/** ثبت نهایی صفحه‌ی کسب‌وکار (محتوای draft) — موفق: true */
export async function publishPage() {
  const copy = JSON.parse(JSON.stringify(draft))
  const p = copy.profile
  p.banner = await pack(p.banner)
  p.avatar = await pack(p.avatar)
  p.owner.photo.v = await pack(p.owner.photo.v)
  p.gallery = (await Promise.all(p.gallery.map(pack))).filter(Boolean)

  // نسخهٔ آزمایشی برای پیش‌نمایش صفحه
  await wait(400)
  mockPages.set(p.slug, copy)

  // ساخت واقعی روی بک‌اند
  try {
    const result = await createRemoteBusiness(copy)
    publishPage.lastError = result.ok ? '' : result.message
    return result.ok
  } catch (e) {
    publishPage.lastError = `خطا: ${e?.message ?? 'ارتباط با سرور برقرار نشد.'}`
    return false
  }
}

// جواب بک‌اند (business + services) را به شکل مورد انتظار صفحهٔ عمومی درمی‌آورد.
function fromPublicApi(data) {
  const b = data.business
  const services = data.services ?? []
  const timed = { start: '09:00', end: '17:00', gap: 0, dur: {}, mode: '', slotDur: null, off: [6] }
  const pricing = {}

  for (const s of services) {
    timed.dur[s.name] = s.duration_minutes || s.min_minutes || 30
    const deposit = Number(s.deposit_amount) || 0
    pricing[s.name] = {
      prices: { one: Number(s.price) || 0 },
      cap: s.capacity || 1,
      free: deposit <= 0,
      fee: deposit || null,
      cancel: 'refund', // موقت تا بک‌اند قانون لغو را برگرداند
    }
  }

  const ownerKeys = ['name', 'bio', 'edu', 'exp', 'license', 'phone', 'email']
  const ownerProfile = b.owner_profile ?? {}
  const owner = {
    photo: { on: !!b.owner_photo, v: b.owner_photo ?? null },
  }
  for (const k of ownerKeys) owner[k] = { on: !!ownerProfile[k], v: ownerProfile[k] ?? '' }

  return {
    category: b.category ?? '',
    categoryOther: b.category_other ?? '',
    items: services.map((s) => s.name),
        backend: {
      services: Object.fromEntries(
        services.map((s) => [s.name, { id: s.id, providers: s.provider_ids ?? [] }]),
      ),
    },
    bookingModel: 'timed',
    timed,
    capacity: { brk: 10, classes: {} },
    range: { units: {}, rules: {} },
    pricing,
    location: {
      province: b.province ?? '',
      city: b.city ?? '',
      address: b.address ?? '',
      pin: b.latitude && b.longitude ? { lat: Number(b.latitude), lng: Number(b.longitude) } : null,
      mode: b.service_mode || 'onsite',
    },
    profile: {
      name: b.name,
      slug: b.slug,
      banner: b.banner ?? null,
      avatar: b.avatar ?? null,
      gallery: b.gallery_images ?? [],
      color: b.theme_color || '#e8b04b',
      short: b.short_description ?? '',
      long: b.description ?? '',
      contacts: { phone: '', whatsapp: '', telegram: '', instagram: '', website: '', email: '', ...(b.contacts ?? {}) },
      owner,
    },
  }
}

/** گرفتن صفحه‌ی عمومی با slug — اول از بک‌اند، اگر نبود از نسخهٔ آزمایشی؛ اگر هیچ‌کدام null */
export async function fetchPage(slug) {
  try {
    const response = await fetch(`/api/v1/public/businesses/${encodeURIComponent(slug)}/`)
    if (response.ok) return fromPublicApi(await response.json())
  } catch {
    // بک‌اند در دسترس نیست؛ می‌رویم سراغ نسخهٔ آزمایشی
  }
  await wait(100)
  return mockPages.get(slug) ?? null
}

/** رزروهای قبلی یک کسب‌وکار (برای پر شدن نوبت‌ها) */
export async function fetchBookings(slug) {
  if (useMock) {
    await wait(150)
    return [...(mockBookings.get(slug) ?? [])]
  }
  return [] // ساعت‌های خالی را بک‌اند از free-slots می‌دهد
}

/** ثبت یک رزرو جدید */
export async function createBooking(slug, booking) {
  if (useMock) {
    await wait(300)
    mockBookings.set(slug, [...(mockBookings.get(slug) ?? []), booking])
    return booking
  }
  throw new Error('رزرو آنلاین این مورد هنوز فعال نیست.')
}

/** ساعت‌های آزاد از بک‌اند (date به شکل 2026-12-27) — لیستی مثل ["09:00","09:20"] */
export async function fetchFreeSlots({ date, provider, service }) {
  const q = new URLSearchParams({ date, provider, service })
  const r = await fetch(`/api/v1/free-slots/?${q}`)
  if (!r.ok) throw new Error('free-slots')
  const data = await r.json()
  return data.slots ?? []
}

/** ثبت رزرو واقعی. login: true یعنی مشتری وارد نشده است */
export async function createRealBooking({ provider, service, startAt }) {
  if (!getAccessToken()) return { ok: false, login: true }
  const r = await apiFetch('/v1/bookings/', {
    method: 'POST',
    body: JSON.stringify({ provider, service, start_at: startAt }),
  })
  if (r.ok) return { ok: true, booking: await r.json() }
  if (r.status === 401) return { ok: false, login: true }
  if (r.status === 409) return { ok: false, message: 'این نوبت دیگر خالی نیست؛ زمان دیگری انتخاب کنید.' }
  return { ok: false, message: await errorText(r) }
}

// ── رزروهای مشتری ──
export const uploadReceipt = (id, file) => {
  const form = new FormData()
  form.append('file', file)
  return apiFetch(`${API}/bookings/${id}/receipt/`, { method: 'POST', body: form })
}

export async function fetchMyBookings(page = 1) {
  const r = await apiFetch(`${API}/bookings/mine/?page=${page}`)
  if (r.status === 401) return { login: true }
  if (!r.ok) throw new Error(await errorText(r))
  return r.json()
}

export async function fetchReceipts(id) {
  const r = await apiFetch(`${API}/bookings/${id}/receipts/`)
  return r.ok ? r.json() : []
}

export const cancelBooking = (id) => apiFetch(`${API}/bookings/${id}/cancel/`, { method: 'POST' })

export const rescheduleBooking = (id, startAt) =>
  apiFetch(`${API}/bookings/${id}/reschedule/`, { method: 'POST', body: JSON.stringify({ start_at: startAt }) })
