const BASE = import.meta.env.VITE_API_BASE ?? '/api'

const categoryMap = {
  house: ['stays', 'اقامت'],
  storage: ['goods', 'کالا'],
  car: ['cars', 'خودرو'],
  beauty: ['beauty', 'زیبایی'],
  clinic: ['health', 'سلامت'],
  garage: ['services', 'خدمات'],
  other: ['services', 'خدمات']
}

function toCard(business) {
  const [slug, label] = categoryMap[business.category] ?? categoryMap.other
  return {
    id: business.id,
    title: business.name,
    slug,
    category: business.category_other || label,
    categoryLabel: label,
    city: business.city,
    province: business.province,
    image: business.banner || business.avatar || '',
    pageSlug: business.slug
  }
}

async function getPage(page) {
  const response = await fetch(`${BASE}/v1/public/businesses/?page=${page}`)
  if (!response.ok) throw new Error('دریافت آگهی‌ها ناموفق بود')
  return response.json()
}

export async function fetchLatestListings(limit = 10) {
  const data = await getPage(1)
  return data.results.slice(0, limit).map(toCard)
}

export async function fetchAllListings() {
  const all = []
  let page = 1
  let data
  do {
    data = await getPage(page++)
    all.push(...data.results)
  } while (data.next)
  return all.map(toCard)
}