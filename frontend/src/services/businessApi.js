import { draft } from '../stores/setupDraft.js'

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

/** ثبت نهایی صفحه‌ی کسب‌وکار (محتوای draft) — موفق: true */
export async function publishPage() {
  const copy = JSON.parse(JSON.stringify(draft))
  const p = copy.profile
  p.banner = await pack(p.banner)
  p.avatar = await pack(p.avatar)
  p.owner.photo.v = await pack(p.owner.photo.v)
  p.gallery = (await Promise.all(p.gallery.map(pack))).filter(Boolean)

  if (useMock) {
    await wait(400)
    mockPages.set(p.slug, copy)
    return true
  }

  try {
    await request('/businesses/', { method: 'POST', body: JSON.stringify(copy) })
    return true
  } catch {
    return false
  }
}

/** گرفتن صفحه‌ی عمومی با slug — اگر نبود null */
export async function fetchPage(slug) {
  if (useMock) {
    await wait(300)
    return mockPages.get(slug) ?? null
  }
  return request(`/businesses/${encodeURIComponent(slug)}/`)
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
