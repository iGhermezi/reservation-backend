
import { mockListings } from '../data/mockLatestListings'
import { mockPopularListings } from '../data/mockPopularListings'

const useMock = import.meta.env.VITE_USE_MOCK !== 'false'

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

export async function fetchLatestListings(limit = 10) {
  if (useMock) {
    await wait(400)
    return mockListings.slice(0, limit)
  }

  const response = await fetch(`/api/listings/?ordering=-created_at&limit=${limit}`)

  if (!response.ok) {
    throw new Error('دریافت آگهی‌ها ناموفق بود')
  }

  return response.json()
}

export async function fetchPopularListings(limit = 10) {
  if (useMock) {
    await wait(500)
    return mockPopularListings.slice(0, limit)
  }

  // change the ordering field to whatever your backend uses for "popular"
  const response = await fetch(`/api/listings/?ordering=-popularity&limit=${limit}`)

  if (!response.ok) {
    throw new Error('دریافت محبوب‌ترین‌ها ناموفق بود')
  }

  return response.json()
}