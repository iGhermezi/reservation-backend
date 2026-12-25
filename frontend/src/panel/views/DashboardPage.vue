<script setup>
import { computed, onMounted, ref } from 'vue'
import { toast } from '../composables/toast.js'
import * as M from '../data/bookingsModel.js'
import { cfgFromDraft, tableKind } from '../data/draftAdapter.js'
import { dashboardApi } from '../api/dashboardApi.js'
import { monthNames } from '../data/jalali.js'
import { weekDays } from '../data/scheduleRules.js'
import BookingModal from '../components/dashboard/BookingModal.vue'
import YearCalendar from '../components/dashboard/YearCalendar.vue'
import NavIcon from '../components/layout/NavIcon.vue'
import CountUp from '../components/dashboard/CountUp.vue'
import WeekTable from '../components/dashboard/WeekTable.vue'

const { fa, wdOf, jOf } = M
const today = M.todayDn()

const ready = ref(false)
const loadError = ref('')
const cfg = ref(null)
const bookings = ref([])
const closures = ref([])
const blocks = ref([])
const days = ref({})

onMounted(async () => {
  const success = sessionStorage.getItem('taima_publish_success')
  if (success) { sessionStorage.removeItem('taima_publish_success'); toast(success) }
  const warning = sessionStorage.getItem('taima_publish_warning')
  if (warning) { sessionStorage.removeItem('taima_publish_warning'); toast(warning, 'err') }
  try {
    const res = await dashboardApi.getState()
    cfg.value = cfgFromDraft(res.draft)
    bookings.value = res.bookings
    closures.value = res.closures
    blocks.value = res.blocks
    days.value = res.days
    ready.value = true
  } catch (e) { console.error(e); loadError.value = e.message }
})

const kind = computed(() => (cfg.value ? tableKind(cfg.value) : null))
const noun = computed(() => (cfg.value?.model === 'capacity' ? 'ثبت‌نام‌های' : 'رزروهای'))

const weekStart = today - wdOf(today)
const inWeek = computed(() => bookings.value.filter((b) => b.e > weekStart && b.s < weekStart + 7))
const stats = computed(() => [
  [`${noun.value} امروز`, bookings.value.filter((b) => b.e > today && b.s < today + 1).length],
  ['تأییدشده در این هفته', inWeek.value.filter((b) => b.status === 'confirmed').length],
  ['منتظر تأیید در این هفته', inWeek.value.filter((b) => b.status === 'pending').length],
  ['کل موارد تأیید نشده', bookings.value.filter((b) => b.status === 'pending').length],
])

const start = ref(today)
const service = ref('')
const calOpen = ref(false)
const startLabel = computed(() => {
  const j = jOf(start.value)
  return `${weekDays[wdOf(start.value)]} ${fa(j.jd)} ${monthNames[j.jm - 1]} ${fa(j.jy)}`
})
const sel = ref(null)
const approve = async (id) => {
  await dashboardApi.setStatus(id, 'confirmed')
  const b = bookings.value.find((x) => x.id === id)
  if (b) b.status = 'confirmed'
}
const reject = async (id) => {
  await dashboardApi.cancelBooking(id)
  bookings.value = bookings.value.filter((x) => x.id !== id)
}
const pick = (d) => { start.value = d; calOpen.value = false }
const STAT_ICONS = ['calcheck', 'checkcircle', 'clock', 'users']
const KIND_ICON = { 'timed-fixed': 'clock', 'timed-duration': 'clock', capacity: 'users' }
const KIND_FA = { 'timed-fixed': 'نوبت‌های ثابت', 'timed-duration': 'بر اساس مدت فعالیت', capacity: 'ظرفیت‌محور' }
</script>

<template>
  <p v-if="!ready" class="tm-load">{{ loadError || 'در حال دریافت اطلاعات…' }}</p>

  <template v-else>
    <div class="tm-stats">
      <div v-for="([label, n], i) in stats" :key="label" class="tm-stat tm-glass tm-glow" :style="{ '--i': i }">
        <i class="tm-stat__ic"><NavIcon :name="STAT_ICONS[i]" /></i>
        <div><span>{{ label }}</span><b><CountUp :value="n" /></b></div>
      </div>
    </div>

    <YearCalendar v-if="calOpen" :selected="start" :today="today" @select="pick" @close="calOpen = false" />

    <BookingModal v-if="sel" :sel="sel" :cfg="cfg" :bookings="bookings" @close="sel = null" @approve="approve" @reject="reject" />

    <section v-if="kind" class="tm-card tm-glass tm-glow">
      <div class="tm-card__head">
        <div class="tm-datebar">
          <button class="tm-datebar__arrow" aria-label="روز قبل" @click="start--"><NavIcon name="chevr" /></button>
          <button class="tm-datebar__date" aria-haspopup="dialog" @click="calOpen = true">
            <NavIcon name="calendar" />
            <span>{{ startLabel }}</span>
          </button>
          <button class="tm-datebar__arrow" aria-label="روز بعد" @click="start++"><NavIcon name="chevl" /></button>
          <button v-if="start !== today" class="tm-datebar__today" @click="start = today">امروز</button>
        </div>
        <span class="tm-tag"><NavIcon :name="KIND_ICON[kind]" />{{ KIND_FA[kind] }}</span>
      </div>

      <div class="tm-chips" role="group" aria-label="فیلتر فعالیت‌ها">
        <button class="tm-chip" :class="{ on: !service }" @click="service = ''">همه</button>
        <button v-for="it in cfg.items" :key="it.name" class="tm-chip" :class="{ on: service === it.name }" @click="service = service === it.name ? '' : it.name">
          {{ it.name }}<i :style="{ background: it.color }" />
        </button>
      </div>
      <WeekTable :cfg="cfg" :bookings="bookings" :kind="kind" :today="today" :start="start" :service="service" :closures="closures" :blocks="blocks" :days="days" @open="sel = $event" />
    </section>

    <section v-else class="tm-empty tm-glass">
      <NavIcon name="calendar" />
      <h2>رزروهای بازه‌ای روی تقویم نمایش داده می‌شوند</h2>
      <p>برای این نوع کسب‌وکار جدول ساعتی نداریم. روزها، هفته‌ها و ماه‌های رزروشده را در تقویم ببینید.</p>
      <RouterLink to="/calendar" class="tm-btn">رفتن به تقویم و زمان‌بندی</RouterLink>
    </section>
  </template>
</template>
