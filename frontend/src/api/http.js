const BASE = import.meta.env.VITE_API_BASE ?? '/api'
const TOKEN_KEY = 'taima_access'
const REFRESH_KEY = 'taima_refresh'

let refreshing = null

// با refresh token یک access token تازه می‌گیرد (هم‌زمان فقط یک بار)
function refreshAccess() {
  const refresh = localStorage.getItem(REFRESH_KEY)
  if (!refresh) return Promise.resolve(false)

  if (!refreshing) {
    refreshing = fetch(`${BASE}/v1/auth/refresh/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh }),
    })
      .then(async (r) => {
        if (!r.ok) return false
        const data = await r.json().catch(() => ({}))
        if (!data.access) return false
        localStorage.setItem(TOKEN_KEY, data.access)
        if (data.refresh) localStorage.setItem(REFRESH_KEY, data.refresh)
        return true
      })
      .catch(() => false)
      .finally(() => {
        refreshing = null
      })
  }
  return refreshing
}

// درخواست با توکن. اگر 401 شد، یک بار توکن را تازه می‌کند و دوباره می‌فرستد.
// اگر باز هم 401 بود، توکن‌ها پاک می‌شوند و همان پاسخ برمی‌گردد (صفحه را رها نمی‌کنیم تا اطلاعات ویزارد نپرد).
export async function apiFetch(path, options = {}) {
  const send = () => {
    const isForm = options.body instanceof FormData
    const headers = isForm
      ? { ...options.headers }
      : { 'Content-Type': 'application/json', ...options.headers }
    const token = localStorage.getItem(TOKEN_KEY)
    if (token) headers.Authorization = `Bearer ${token}`
    return fetch(`${BASE}${path}`, { ...options, headers })
  }

  let response = await send()
  if (response.status === 401 && (await refreshAccess())) response = await send()

  if (response.status === 401) {
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(REFRESH_KEY)
  }
  return response
}