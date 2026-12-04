import { ref, onMounted } from 'vue'
import { fetchLatestListings } from '../services/listingsApi'

export function useLatestListings(limit = 10) {
  const listings = ref([])
  const loading = ref(true)
  const error = ref('')

  onMounted(async () => {
    try {
      listings.value = await fetchLatestListings(limit)
    } catch (err) {
      error.value = err.message
    } finally {
      loading.value = false
    }
  })

  return { listings, loading, error }
}