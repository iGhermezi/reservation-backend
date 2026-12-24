// موقت: بعداً با API واقعی عوض می‌شود
import { mockListings } from '../data/mockLatestListings'
import { mockPopularListings } from '../data/mockPopularListings'

const find = (slug) => [...mockListings, ...mockPopularListings].find((x) => `demo-${x.id}` === slug)

const CATS = { 'خودرو': 'car', 'زیبایی و آرایش': 'beauty', 'پزشکی و سلامت': 'clinic', 'کالا و انبار': 'storage' }

export function fakePage(slug) {
  const x = find(slug)
  if (!x) return null
  const name = 'رزرو نوبت'
  const off = { on: false, v: '' }
  const images = x.images ?? [x.image]
  return {
    category: CATS[x.category] ?? 'house',
    categoryOther: '',
    items: [name],
    bookingModel: 'timed',
    timed: { start: '09:00', end: '17:00', gap: 0, dur: { [name]: 60 }, mode: '', slotDur: null, off: [6] },
    capacity: { brk: 10, classes: {} },
    range: { units: {}, rules: {} },
    pricing: { [name]: { prices: { one: x.price ?? 0 }, free: true } },
    location: { province: x.province ?? x.location, city: x.city ?? '', address: x.area ?? '', pin: null, mode: 'onsite' },
    profile: {
      name: x.title, slug, banner: images[0], avatar: null, gallery: images, color: '#e8b04b',
      short: '', long: `توضیحات آزمایشی برای ${x.title}`, contacts: {},
      owner: { photo: { on: false, v: null }, name: off, bio: off, edu: off, exp: off, license: off, phone: off, email: off },
    },
  }
}

export async function fetchRating(slug) {
  const x = find(slug)
  let mine = 0
  try { mine = Number(localStorage.getItem(`taima_rating_${slug}`)) || 0 } catch { /* */ }
  const base = x?.reviewsCount ?? 0
  const count = base + (mine ? 1 : 0)
  const average = count ? ((x?.rating ?? 0) * base + mine) / count : 0
  return { average, count, mine }
}

export async function sendRating(slug, stars) {
  try { localStorage.setItem(`taima_rating_${slug}`, String(stars)) } catch { /* */ }
  return fetchRating(slug)
}