import * as M from './bookingsModel.js'
import { monthNames } from './jalali.js'

export const PAY_STATUS = { pending: 'در انتظار تأیید', approved: 'تأیید شده', rejected: 'رد شده' }

export const PAY_PILL = { pending: 'pending', approved: 'confirmed', rejected: 'cancelled' }
export const REJECT_REASONS = ['مبلغ رسید با بیعانه برابر نیست', 'تصویر رسید خوانا نیست', 'رسید معتبر نیست یا مربوط به این پرداخت نیست']

export const toman = (n) => M.fa(Math.round(n).toLocaleString('en-US').replace(/,/g, '٬'))
export const dateFa = (dn) => { const j = M.jOf(dn); return `${M.fa(j.jd)} ${monthNames[j.jm - 1]} ${M.fa(j.jy)}` }
export const dateTimeFa = (t) => `${dateFa(t.dn)} · ${M.hhmm(t.min)}`
export const dateLatin = (dn) => { const j = M.jOf(dn); return `${j.jy}/${String(j.jm).padStart(2, '0')}/${String(j.jd).padStart(2, '0')}` }
export const stamp = (t) => t.dn * 1440 + t.min

export function seedPayments(cfg, draft, bookings, today) {
  const out = []
  let id = 5000
  for (const b of bookings) {
    if (!M.depositOf(cfg, b.item)) continue
    const amount = draft.pricing?.[b.item]?.fee ?? 0
    const at = { dn: Math.max(today - 60, Math.min(today - (b.id % 3), b.dn - 1 - (b.id % 4))), min: 540 + ((b.id * 37) % 600) }
    const base = { id: ++id, bid: b.id, client: b.client, phone: b.phone, item: b.item, amount, when: { dn: b.dn, ...(b.start != null ? { start: b.start } : {}) }, at }
    if (b.status === 'confirmed') out.push({ ...base, status: 'approved', decided: { dn: at.dn, min: Math.min(1439, at.min + 20 + (b.id % 90)) } })
    else if (b.status === 'pending' && b.dn >= today) {
      if (b.id % 4 === 0) continue
      if (b.id % 7 === 0) out.push({ ...base, status: 'rejected', reason: REJECT_REASONS[b.id % REJECT_REASONS.length], decided: { dn: at.dn, min: Math.min(1439, at.min + 35) } })
      else out.push({ ...base, status: 'pending' })
    }
  }
  return out
}

export function receiptOf(p) {
  if (p.receipt) return p.receipt
  const fa = M.fa, ref = fa(String(900000000 + p.id * 7919).slice(0, 9)), d = dateLatin(p.at.dn)
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="420" height="640" viewBox="0 0 420 640" font-family="Tahoma, Arial, sans-serif">
<rect width="420" height="640" fill="#f4f1ea"/><rect width="420" height="120" fill="#1f3a5f"/>
<circle cx="210" cy="60" r="26" fill="#e9b66e"/><path d="M198 60l9 9 16-18" fill="none" stroke="#1f3a5f" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
<text x="210" y="168" text-anchor="middle" font-size="20" font-weight="700" fill="#1f3a5f">انتقال وجه موفق</text>
<text x="210" y="200" text-anchor="middle" font-size="13" fill="#6b7280">${fa(d)} - ${M.hhmm(p.at.min)}</text>
<text x="210" y="262" text-anchor="middle" font-size="34" font-weight="700" fill="#111827">${toman(p.amount)}</text>
<text x="210" y="288" text-anchor="middle" font-size="14" fill="#6b7280">تومان</text>
<line x1="30" y1="320" x2="390" y2="320" stroke="#d6d3cb" stroke-dasharray="4 4"/>
<text x="390" y="360" font-size="13" fill="#6b7280" text-anchor="end">از کارت</text><text x="30" y="360" text-anchor="start" font-size="14" fill="#111827">${fa('6037 **** **** 4821')}</text>
<text x="390" y="410" font-size="13" fill="#6b7280" text-anchor="end">به کارت</text><text x="30" y="410" text-anchor="start" font-size="14" fill="#111827">${fa('6219 **** **** 7305')}</text>
<text x="390" y="460" font-size="13" fill="#6b7280" text-anchor="end">شماره پیگیری</text><text x="30" y="460" text-anchor="start" font-size="14" fill="#111827">${ref}</text>
<text x="390" y="510" font-size="13" fill="#6b7280" text-anchor="end">وضعیت</text><text x="30" y="510" text-anchor="start" font-size="14" fill="#15803d">موفق</text>
</svg>`
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`
}
