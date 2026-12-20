import { computed, reactive } from 'vue'
import { dashboardApi } from '../api/dashboardApi.js'
import { applyPageEdit, pageIssues } from '../data/pageModel.js'

const clone = (x) => JSON.parse(JSON.stringify(x))
export const pageStore = reactive({ ready: false, work: null, saved: '', full: null, counts: {}, busy: false })

export const pageDirty = computed(() => !!pageStore.work && JSON.stringify(pageStore.work) !== pageStore.saved)
export const pageProblems = computed(() => (pageStore.work ? pageIssues(pageStore.work, pageStore.full.bookingModel) : []))

export async function loadPageStore(force = false) {
  if (pageStore.ready && !force) return
  const r = await dashboardApi.getPage()
  pageStore.full = r.full; pageStore.counts = r.counts
  pageStore.work = clone(r.edit); pageStore.saved = JSON.stringify(r.edit)
  pageStore.ready = true
}
export async function savePageStore() {
  pageStore.busy = true
  try {
    const r = await dashboardApi.savePage(clone(pageStore.work))
    await loadPageStore(true)
    return r
  } finally { pageStore.busy = false }
}
export function cancelPageEdits() { pageStore.work = JSON.parse(pageStore.saved) }

export const previewPage = () => applyPageEdit(clone(pageStore.full), clone(pageStore.work))
