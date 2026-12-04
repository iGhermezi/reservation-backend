
import { mockListings } from '../data/mockLatestListings'
import { mockPopularListings } from '../data/mockPopularListings'

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

export async function fetchLatestListings(limit = 10) {
  await wait(400)
  return mockListings.slice(0, limit)
}

export async function fetchPopularListings(limit = 10) {
  await wait(500)
  return mockPopularListings.slice(0, limit)
}