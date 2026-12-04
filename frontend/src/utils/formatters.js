const relativeFormatter = new Intl.RelativeTimeFormat('fa', { numeric: 'always' })
const numberFormatter = new Intl.NumberFormat('fa-IR')

export function formatPrice(value) {
  return numberFormatter.format(value)
}

export function formatNumber(value) {
  return numberFormatter.format(value)
}

export function timeAgo(isoDate) {
  const diffMs = new Date(isoDate).getTime() - Date.now()
  const minutes = Math.round(diffMs / 60000)

  if (Math.abs(minutes) < 60) return relativeFormatter.format(minutes, 'minute')

  const hours = Math.round(minutes / 60)
  if (Math.abs(hours) < 24) return relativeFormatter.format(hours, 'hour')

  const days = Math.round(hours / 24)
  return relativeFormatter.format(days, 'day')
}