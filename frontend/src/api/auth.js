const BASE = import.meta.env.VITE_API_BASE ?? '/api'

// تا وقتی بک‌اند آماده نیست mock فعال است (هر شماره، رمز و کدی قبول می‌شود).
// برای اتصال به API واقعی در .env بنویس: VITE_USE_MOCK=false
const useMock = import.meta.env.VITE_USE_MOCK !== 'false'

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

async function post(path, payload) {
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) {
    const err = new Error(`Request failed: ${res.status}`)
    err.status = res.status
    throw err
  }
  return res.json()
}

/**
 * ورود کاربر عادی: بررسی وجود حساب با شماره موبایل
 * { phone }  →  { exists: boolean }
 */
export async function checkAccount(payload) {
  if (useMock) {
    await wait(400)
    return { exists: true }
  }
  return post('/accounts/check/', payload)
}

/**
 * ورود کسب‌وکار با نام کاربری و رمز عبور
 * { username, password }
 * موفق: 200 | نام کاربری وجود ندارد: 404 | رمز اشتباه: 401
 * در حالت mock: نام کاربری «new» به صفحه‌ی ثبت‌نام می‌رود (404)، رمز «wrong» خطای رمز می‌دهد (401)
 */
export async function loginBusiness(payload) {
  if (useMock) {
    await wait(400)
    const fail = (status) => Object.assign(new Error(`Request failed: ${status}`), { status })
    if (payload.username === 'new') throw fail(404)
    if (payload.password === 'wrong') throw fail(401)
    return { ok: true }
  }
  return post('/accounts/business/login/', payload)
}

/**
 * ثبت‌نام کسب‌وکار
 * { owner_name, business_name, phone, username? }
 */
export async function registerBusiness(payload) {
  if (useMock) {
    await wait(400)
    return { ok: true }
  }
  return post('/accounts/business/register/', payload)
}

/**
 * تایید کد ارسال‌شده
 * { phone, code, mode }  →  موفق: 200 | کد اشتباه: 400 یا 401
 * در حالت mock: کد «000000» اشتباه حساب می‌شود (400)، بقیه‌ی کدها درست است
 */
export async function verifyCode(payload) {
  if (useMock) {
    await wait(500)
    if (payload.code === '000000') throw Object.assign(new Error('Request failed: 400'), { status: 400 })
    return { ok: true }
  }
  return post('/accounts/verify/', payload)
}