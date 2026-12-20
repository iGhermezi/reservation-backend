import { draft } from '../stores/setupDraft.js'
import { getAccessToken } from '../api/auth.js'

// مثل listingsApi: تا وقتی بک‌اند آماده نیست از mock استفاده می‌شود.
// برای API واقعی در .env بنویس: VITE_USE_MOCK=false
const useMock = import.meta.env.VITE_USE_MOCK !== 'false'

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

// ── ذخیره‌ی موقت در حافظه (با رفرش پاک می‌شود، مثل بقیه‌ی mockها) ──
const mockPages = new Map() // slug -> کپی کامل draft
const mockBookings = new Map() // slug -> [رزروها]

// عکس‌ها را کوچک و به data-url تبدیل می‌کند (در نسخه‌ی واقعی بهتر است آپلود فایل شود)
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

async function request(path, options) {
  const response = await fetch(`/api${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (response.status === 404) return null
  if (!response.ok) throw new Error('درخواست ناموفق بود')
  return response.json()
}


const API = '/api/v1'

function authHeaders() {
  const token = getAccessToken()
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function errorText(response) {
  const data = await response.json().catch(() => ({}))
  const parts = Object.entries(data).map(([key, value]) => {
    const first = Array.isArray(value) ? value[0] : value
    return `${key}: ${typeof first === 'object' ? JSON.stringify(first) : first}`
  })
  return parts.join(' | ') || `خطای سرور: ${response.status}`
}

const toBlob = async (dataUrl) => (await fetch(dataUrl)).blob()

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
    const r = await fetch(`${API}/businesses/${id}/`, { method: 'PATCH', headers: authHeaders(), body: form })
    if (!r.ok) return `عکس‌ها: ${await errorText(r)}`
  }

  for (const [i, url] of p.gallery.entries()) {
    const f = new FormData()
    f.append('image', await toBlob(url), `gallery-${i + 1}.jpg`)
    f.append('sort_order', String(i))
    const r = await fetch(`${API}/businesses/${id}/gallery/`, { method: 'POST', headers: authHeaders(), body: f })
    if (!r.ok) return `گالری: ${await errorText(r)}`
  }
  return ''
}

async function createRemoteBusiness(copy) {
  if (!getAccessToken()) return { ok: false, message: 'ابتدا وارد حساب خود شوید.' }

  const p = copy.profile
  const loc = copy.location ?? {}

  const contacts = Object.fromEntries(
    Object.entries(p.contacts)
      .map(([k, v]) => [k, String(v).trim()])
      .filter(([, v]) => v),
  )
  const owner = Object.fromEntries(
    Object.entries(p.owner)
      .filter(([k, f]) => k !== 'photo' && f.on && f.v?.trim())
      .map(([k, f]) => [k, f.v.trim()]),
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

  const response = await fetch(`${API}/businesses/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify(body),
  })
  if (!response.ok) return { ok: false, message: await errorText(response) }

  const created = await response.json()
  const imageError = await uploadImages(created.id, copy)
  if (imageError) return { ok: false, message: `کسب‌وکار ساخته شد ولی ${imageError}` }
  return { ok: true }
}

export async function publishPage() {
  const copy = JSON.parse(JSON.stringify(draft))
  const p = copy.profile
  p.banner = await pack(p.banner)
  p.avatar = await pack(p.avatar)
  p.owner.photo.v = await pack(p.owner.photo.v)
  p.gallery = (await Promise.all(p.gallery.map(pack))).filter(Boolean)

 
  await wait(400)
  mockPages.set(p.slug, copy)

 
  try {
    const result = await createRemoteBusiness(copy)
    publishPage.lastError = result.ok ? '' : result.message
    return result.ok
  } catch {
    publishPage.lastError = 'ارتباط با سرور برقرار نشد.'
    return false
  }
}

// جواب بک‌اند (business + services) را به شکل مورد انتظار صفحهٔ عمومی درمی‌آورد.
// فیلدهایی که بک‌اند هنوز ندارد (رنگ، عکس، تماس، صاحب) پیش‌فرض می‌گیرند.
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
  return (await request(`/businesses/${encodeURIComponent(slug)}/bookings/`)) ?? []
}

/** ثبت یک رزرو جدید */
export async function createBooking(slug, booking) {
  if (useMock) {
    await wait(300)
    mockBookings.set(slug, [...(mockBookings.get(slug) ?? []), booking])
    return booking
  }
  return request(`/businesses/${encodeURIComponent(slug)}/bookings/`, {
    method: 'POST',
    body: JSON.stringify(booking),
  })
}
