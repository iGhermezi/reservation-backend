import { reactive, watch } from 'vue'

const KEY = 'taima.prefs'
const DEFAULTS = { lang: 'fa', theme: 'dark' }

function read() {
  try {
    const p = JSON.parse(localStorage.getItem(KEY) ?? '{}')
    return { lang: DEFAULTS.lang , theme: ['dark', 'light'].includes(p.theme) ? p.theme : DEFAULTS.theme }
  } catch { return { ...DEFAULTS } }
}

export const prefs = reactive(read())

export function applyPrefs() {
  const h = document.documentElement
  h.dataset.theme = prefs.theme
  h.lang = prefs.lang
  h.dir = prefs.lang === 'fa' ? 'rtl' : 'ltr'
}

watch(prefs, () => {
  applyPrefs()
  try { localStorage.setItem(KEY, JSON.stringify({ lang: prefs.lang, theme: prefs.theme })) } catch {  }
}, { deep: true })
