<script setup>
import { computed, onMounted, ref } from 'vue'
import * as M from '../data/bookingsModel.js'
import { cfgFromDraft } from '../data/draftAdapter.js'
import { dashboardApi } from '../api/dashboardApi.js'
import ManageSlots from '../components/bookings/ManageSlots.vue'

const today = M.todayDn()
const ready = ref(false)
const loadError = ref('')
const raw = ref(null)
async function load() {
  try { raw.value = await dashboardApi.getState(); ready.value = true }
  catch (e) { console.error(e); loadError.value = e.message }
}
onMounted(load)
const st = computed(() => (raw.value ? { cfg: cfgFromDraft(raw.value.draft), bookings: raw.value.bookings, closures: raw.value.closures, blocks: raw.value.blocks, days: raw.value.days } : null))
</script>

<template>
  <p v-if="!ready" class="tm-load">{{ loadError || 'در حال دریافت اطلاعات…' }}</p>
  <section v-else class="tm-card tm-glass tm-glow tm-mg">
    <div class="tm-card__head"><h2 class="tm-card__title">اضافه کردن نوبت‌ها</h2></div>
    <ManageSlots :state="st" :today="today" @changed="load" />
  </section>
</template>
