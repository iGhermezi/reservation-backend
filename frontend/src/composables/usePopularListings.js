import { ref, onMounted } from 'vue'
import { fetchPopularListings } from '../services/listingsApi'

export function usePopularListings(limit = 10) {
  const listings = ref([])
  const loading = ref(true)
  const error = ref('')

  onMounted(async () => {
    try {
      listings.value = await fetchPopularListings(limit)
    } catch (err) {
      error.value = err.message
    } finally {
      loading.value = false
    }
  })

  return { listings, loading, error }
}