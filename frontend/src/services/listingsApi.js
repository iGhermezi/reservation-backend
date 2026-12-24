import { mockListings } from '../data/mockLatestListings'
import { mockPopularListings } from '../data/mockPopularListings'

const useMock = import.meta.env.VITE_USE_MOCK !== 'false'

const categories = { stays: 'اقامت', cars: 'خودرو', beauty: 'زیبایی', health: 'سلامت', goods: 'کالا' }
// دسته هر آگهی؛ اگر بک‌اند slug برگرداند همان استفاده می‌شود
const slugs = { 'آپارتمان برای اجاره': 'stays', 'خودرو': 'cars', 'زیبایی و آرایش': 'beauty', 'پزشکی و سلامت': 'health', 'کالا و انبار': 'goods' }

const withSlug = (item) => ({ ...item, slug: item.slug ?? slugs[item.category] })

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

async function getListings(query, message) {
  const response = await fetch(`/api/listings/?${query}`)

  if (!response.ok) {
    throw new Error(message)
  }

  return response.json()
}

export async function fetchLatestListings(limit = 10) {
  if (useMock) {
    await wait(400)
    return mockListings.map(withSlug).slice(0, limit)
  }

  const data = await getListings(`ordering=-created_at&limit=${limit}`, 'دریافت آگهی‌ها ناموفق بود')
  return data.map(withSlug)
}

export async function fetchPopularListings(limit = 10) {
  if (useMock) {
    await wait(500)
    return mockPopularListings.map((item) => ({ ...item, slug: 'stays' })).slice(0, limit)
  }

  // change the ordering field to whatever your backend uses for "popular"
  const data = await getListings(`ordering=-popularity&limit=${limit}`, 'دریافت محبوب‌ترین‌ها ناموفق بود')
  return data.map(withSlug)
}

export async function fetchAllListings() {
  if (!useMock) {
    const data = await getListings('ordering=-created_at', 'دریافت آگهی‌ها ناموفق بود')
    return data.map((item) => ({ ...withSlug(item), categoryLabel: categories[withSlug(item).slug] }))
  }

  await wait(400)
  const latest = mockListings.map((item) => ({ ...item, slug: slugs[item.category], categoryLabel: categories[slugs[item.category]] }))
  // آگهی‌های محبوب همه اقامتی‌اند و قیمت و تاریخ ندارند
  const popular = mockPopularListings.map((item) => ({
    ...item, slug: 'stays', category: 'اقامت', city: item.location, province: item.location, image: item.images?.[0]
  }))
  return [...latest, ...popular]
}
