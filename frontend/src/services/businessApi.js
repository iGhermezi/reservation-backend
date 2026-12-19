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

// ساخت کسب‌وکار روی بک‌اند واقعی (نیاز به توکن ورود)
async function createRemoteBusiness(copy) {
  const token = getAccessToken()
  if (!token) return { ok: false, message: 'ابتدا وارد حساب خود شوید.' }

  const p = copy.profile
  const response = await fetch('/api/v1/businesses/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
        body: JSON.stringify({
      name: p.name,
      slug: p.slug,
      city: copy.location?.city ?? '',
      description: p.long || p.short || '',
      is_active: true,
      theme_color: p.color,
      category: copy.category,
      category_other: copy.categoryOther,
      short_description: p.short,
      long_description: p.long,
      contacts: p.contacts,
      owner: p.owner,
      province: copy.location?.province ?? '',
      address: copy.location?.address ?? '',
      location_pin: copy.location?.pin ?? null,
      service_mode: copy.location?.mode ?? '',
    }),
  })

  if (response.ok) return { ok: true }

  const data = await response.json().catch(() => ({}))
  const first = Object.values(data)[0]
  const message = Array.isArray(first) ? first[0] : data.detail
  return { ok: false, message: message || `خطای سرور: ${response.status}` }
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

  return {
    category: '',
    categoryOther: '',
    items: services.map((s) => s.name),
    bookingModel: 'timed',
    timed,
    capacity: { brk: 10, classes: {} },
    range: { units: {}, rules: {} },
    pricing,
    location: { province: '', city: b.city ?? '', address: '', pin: null, mode: 'onsite' },
    profile: {
      name: b.name,
      slug: b.slug,
      banner: null,
      avatar: null,
      gallery: [],
      color: '#e8b04b',
      short: b.description ?? '',
      long: '',
      contacts: { phone: '', whatsapp: '', telegram: '', instagram: '', website: '', email: '' },
      owner: {
        photo: { on: false, v: null }, name: { on: false, v: '' }, bio: { on: false, v: '' },
        edu: { on: false, v: '' }, exp: { on: false, v: '' }, license: { on: false, v: '' },
        phone: { on: false, v: '' }, email: { on: false, v: '' },
      },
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
