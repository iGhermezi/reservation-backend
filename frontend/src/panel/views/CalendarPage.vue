<script setup>
import { computed, onMounted, ref } from 'vue'
import * as M from '../data/bookingsModel.js'
import { cfgFromDraft } from '../data/draftAdapter.js'
import { dashboardApi } from '../api/dashboardApi.js'
import ScheduleSettings from '../components/bookings/ScheduleSettings.vue'
import DayCalendar from '../components/bookings/DayCalendar.vue'

const today = M.todayDn()
const ready = ref(false)
const loadError = ref('')
const raw = ref(null)

async function load(keepDraft = false) {
  try {
    const next = await dashboardApi.getState()
    if (keepDraft && raw.value) next.draft = raw.value.draft
    raw.value = next
    ready.value = true
  } catch (e) { console.error(e); loadError.value = e.message }
}
onMounted(load)

const switching = ref(false)
async function switchModel(model) {
  if (!raw.value || raw.value.draft.bookingModel === model || switching.value) return
  switching.value = true
  try { await dashboardApi.setBookingModel(model); await load(); }
  finally { switching.value = false }
}

const st = computed(() => (raw.value ? { cfg: cfgFromDraft(raw.value.draft), bookings: raw.value.bookings, closures: raw.value.closures, blocks: raw.value.blocks, days: raw.value.days } : null))
</script>

<template>
  <p v-if="!ready" class="tm-load">{{ loadError || 'در حال دریافت اطلاعات…' }}</p>

  <section v-else class="tm-card tm-glass tm-glow tm-mg">
    <div class="tm-card__head"><h2 class="tm-card__title">تقویم و زمان‌بندی</h2>
      <div class="tm-chips tm-model-switch" aria-label="نوع رزرو">
        <button class="tm-chip" :class="{on:raw.draft.bookingModel==='timed'}" :disabled="switching" @click="switchModel('timed')">رزرو زمانی</button>
        <button class="tm-chip" :class="{on:raw.draft.bookingModel==='capacity'}" :disabled="switching" @click="switchModel('capacity')">ظرفیت‌محور</button>
      </div>
    </div>
    <ScheduleSettings :draft="raw.draft" @saved="load()" />
    <DayCalendar :state="st" :today="today" @changed="load(true)" />
  </section>
</template>
