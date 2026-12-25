import { toast } from './toast.js'
export const pageUrl = (slug) => `${window.location.origin}/b/${slug}`

export async function copyPageLink(slug) {
  const url = pageUrl(slug)
  try { await navigator.clipboard.writeText(url); toast('لینک کپی شد'); return } catch { /* fallback */ }
  try {
    const ta = Object.assign(document.createElement('textarea'), { value: url })
    ta.style.cssText = 'position:fixed;opacity:0'
    document.body.appendChild(ta); ta.select()
    const ok = document.execCommand('copy'); ta.remove()
    toast(ok ? 'لینک کپی شد' : url, ok ? 'ok' : 'warn')
  } catch { toast(url, 'warn') }
}

export async function sharePageLink(slug, title = '') {
  if (navigator.share) { try { await navigator.share({ title, url: pageUrl(slug) }) } catch { /* cancelled */ } } else await copyPageLink(slug)
}
