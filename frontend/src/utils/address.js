// آدرس کامل بدون تکرار استان و شهر
const clean = (s) => String(s ?? '').trim().replace(/^(استان|شهرستان|شهر)\s+/, '')

export function fullAddress(loc) {
  const out = []
  const seen = new Set()
  for (const part of [loc?.province, loc?.city]) {
    const key = clean(part)
    if (key && !seen.has(key)) { seen.add(key); out.push(String(part).trim()) }
  }
  const rest = String(loc?.address ?? '').split(/[،,]/).map((x) => x.trim()).filter(Boolean)
  // فقط تکرارهای اول آدرس حذف می‌شود تا نام خیابان‌ها دست نخورد
  while (rest.length && seen.has(clean(rest[0]))) rest.shift()
  return [...out, ...rest].join('، ')
}
