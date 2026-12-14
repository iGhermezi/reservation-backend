<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import SetupFrame from '../../components/business/setup/SetupFrame.vue'
import ScheduleEmpty from '../../components/business/schedule/ScheduleEmpty.vue'
import { draft, pruneSchedule } from '../../stores/setupDraft.js'
import { toMin, weekDays } from '../../data/scheduleRules.js'
import '../../components/business/schedule/schedule.css'

const router = useRouter()

pruneSchedule()
const c = draft.capacity
const breaks = [0, 5, 10, 15, 30]

draft.items.forEach((n) => { c.classes[n] ??= { s: '16:00', e: '18:00', d: [] } })

const fa = (n) => Number(n).toLocaleString('fa-IR')
const mins = (v) => (v ? `${fa(v)} دقیقه` : 'ندارد')

const timeOk = (n) => toMin(c.classes[n].e) > toMin(c.classes[n].s)
const hasDays = (n) => c.classes[n].d.length > 0

function toggle(n, j) {
  const d = c.classes[n].d
  const at = d.indexOf(j)
  if (at >= 0) d.splice(at, 1)
  else d.push(j)
}

const issue = computed(() => {
  for (const n of draft.items) {
    if (!timeOk(n)) return 'ساعت پایان هر کلاس باید بعد از شروعش باشد.'
    if (!hasDays(n)) return 'برای هر کلاس حداقل یک روز انتخاب کنید.'
  }
  return ''
})
const ready = computed(() => draft.items.length > 0 && !issue.value)
</script>

<template>
  <SetupFrame
    :current="3"
    title="کلاس‌ها کِی برگزار می‌شوند؟"
    sub="برای هر کلاس ساعت شروع و پایان و روزهای هفته را جدا مشخص کنید."
  >
    <div class="sc-head">
      <h2>برنامه‌ی کلاس</h2>
      <span>زمان‌بندی هر کلاس</span>
    </div>

    <ScheduleEmpty v-if="!draft.items.length" />

    <template v-else>
      <div class="sc-field">
        <span class="sc-lab">زمان استراحت</span>
        <div class="sc-chips" role="radiogroup" aria-label="زمان استراحت">
          <button
            v-for="b in breaks" :key="b" type="button" role="radio"
            class="sc-chip" :class="{ on: c.brk === b }" :aria-checked="c.brk === b"
            @click="c.brk = b"
          >{{ mins(b) }}</button>
        </div>
      </div>

      <div class="sc-field">
        <span class="sc-lab">ساعت و روزهای هفته، به تفکیک کلاس</span>
        <div class="sc-items">
          <div v-for="(n, i) in draft.items" :key="n" class="sc-item">
            <div class="sc-ih">
              <span class="sc-num">{{ fa(i + 1) }}</span>
              <b>{{ n }}</b>
              <em :class="{ warn: !hasDays(n) || !timeOk(n) }">
                {{ hasDays(n) ? `${fa(c.classes[n].d.length)} روز در هفته` : 'روزی انتخاب نشده' }}
              </em>
            </div>
            <div class="sc-pair">
              <label class="sc-tin">
                <span>ساعت شروع</span>
                <input v-model="c.classes[n].s" type="time" dir="ltr" />
              </label>
              <label class="sc-tin" :class="{ bad: !timeOk(n) }">
                <span>ساعت پایان</span>
                <input v-model="c.classes[n].e" type="time" dir="ltr" />
              </label>
            </div>
            <div class="sc-days">
              <button
                v-for="(d, j) in weekDays" :key="d" type="button"
                class="sc-day" :class="{ on: c.classes[n].d.includes(j) }" :aria-pressed="c.classes[n].d.includes(j)"
                @click="toggle(n, j)"
              >{{ d }}</button>
            </div>
          </div>
        </div>
      </div>

      <p class="sc-hint" :class="{ err: issue }">
        <template v-if="issue">{{ issue }}</template>
        <template v-else>
          همه‌ی کلاس‌ها تنظیم شدند<template v-if="c.brk">؛ استراحت بین جلسه‌ها <b>{{ fa(c.brk) }} دقیقه</b></template>.
        </template>
      </p>
    </template>

    <div class="sc-foot">
      <button type="button" class="sc-back" @click="router.push({ name: 'business-schedule' })">بازگشت</button>
      <button type="button" class="sc-next" :disabled="!ready" @click="router.push({ name: 'business-pricing' })">ادامه</button>
    </div>
  </SetupFrame>
</template>
