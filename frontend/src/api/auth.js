
const BASE = import.meta.env.VITE_API_BASE ?? '/api'

const TOKEN_KEY = 'taima_access'
const REFRESH_KEY = 'taima_refresh'

const useMock = import.meta.env.VITE_USE_MOCK !== 'false'

async function post(path, payload, authenticated = false) {
  // حالت آزمایشی: بدون بک‌اند، هر کد و رمزی پذیرفته می‌شود
  if (useMock) {
    await new Promise((resolve) => setTimeout(resolve, 300))
    return { access: 'mock-access', refresh: 'mock-refresh' }
  }

  const headers = {
    'Content-Type': 'application/json',
  }

  if (authenticated) {
    const token = localStorage.getItem(TOKEN_KEY)
    if (token) headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers,
    body: JSON.stringify(payload),
  })

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    const error = new Error(data.detail || `خطای سرور: ${response.status}`)
    error.status = response.status
    throw error
  }

  return data
}

function saveTokens(data) {
  localStorage.removeItem('taima_business_id')
  if (data.access) localStorage.setItem(TOKEN_KEY, data.access)
  if (data.refresh) localStorage.setItem(REFRESH_KEY, data.refresh)
}

export async function requestOtp(phone_number) {
  return post('/v1/auth/request-otp/', { phone_number })
}

export async function verifyOtp(phone_number, code) {
  const data = await post('/v1/auth/verify-otp/', {
    phone_number,
    code,
  })

  saveTokens(data)
  return data
}

export async function setPassword(password, password_confirm) {
  return post(
    '/v1/auth/set-password/',
    { password, password_confirm },
    true,
  )
}

export async function login(phone_number, password) {
  const data = await post('/v1/auth/login/', {
    phone_number,
    password,
  })

  saveTokens(data)
  return data
}

export function logout() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(REFRESH_KEY)
}

export function getAccessToken() {
  return localStorage.getItem(TOKEN_KEY)
}
const PENDING_BUSINESS_KEY = 'taima_pending_business'

export async function register(phone_number, first_name, last_name) {
  return post('/v1/auth/register/', { phone_number, first_name, last_name })
}


export async function registerBusiness({ owner_name, business_name, phone }) {
  const [first_name, ...rest] = owner_name.trim().split(/\s+/)
  const last_name = rest.join(' ')

  await register(phone, first_name, last_name)
  sessionStorage.setItem(
    PENDING_BUSINESS_KEY,
    JSON.stringify({ name: business_name }),
  )
  return requestOtp(phone)
}


export async function createBusiness({ name, slug, city, description }) {
  return post('/v1/businesses/', { name, slug, city, description }, true)
}

export function getPendingBusiness() {
  try {
    return JSON.parse(sessionStorage.getItem(PENDING_BUSINESS_KEY))
  } catch {
    return null
  }
}