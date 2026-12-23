<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import SetupFrame from '../../components/business/setup/SetupFrame.vue'
import ScheduleEmpty from '../../components/business/schedule/ScheduleEmpty.vue'
import { draft, pruneSchedule } from '../../stores/setupDraft.js'
import { UNITS } from '../../data/scheduleRules.js'
import '../../components/business/schedule/schedule.css'

const router = useRouter()

pruneSchedule()
const u = draft.range.units

draft.items.forEach((n) => { u[n] ??= [] })

const fa = (n) => Number(n).toLocaleString('fa-IR')

function toggle(n, id) {
  const at = u[n].indexOf(id)
  if (at >= 0) u[n].splice(at, 1)
  else u[n].push(id)
}

const missing = computed(() => draft.items.filter((n) => !u[n].length).length)
const ready = computed(() => draft.items.length > 0 && !missing.value)
</script>

<template>
  <SetupFrame
    :current="3"
    title="هر مورد را چطور اجاره می‌دهید؟"
    sub="برای هر کالا یا خدمت، همه‌ی انواعی که قبول می‌کنید را انتخاب کنید؛ می‌تواند بیش از یکی باشد."
  >
    <div class="sc-head">
      <h2>نوع رزرو هر مورد</h2>
      <span>یک یا چند نوع</span>
    </div>

    <ScheduleEmpty v-if="!draft.items.length" />

    <template v-else>
      <div class="sc-items">
        <div v-for="(n, i) in draft.items" :key="n" class="sc-item" :class="{ bad: !u[n].length }">
          <div class="sc-ih">
            <span class="sc-num">{{ fa(i + 1) }}</span>
            <b>{{ n }}</b>
            <em :class="{ warn: !u[n].length }">{{ u[n].length ? `${fa(u[n].length)} نوع` : 'حداقل یک نوع انتخاب کنید' }}</em>
          </div>
          <div class="sc-chips">
            <button
              v-for="t in UNITS" :key="t.id" type="button"
              class="sc-chip" :class="{ on: u[n].includes(t.id) }" :aria-pressed="u[n].includes(t.id)"
              @click="toggle(n, t.id)"
            >{{ t.label }}</button>
          </div>
        </div>
      </div>

      <p class="sc-hint" :class="{ err: missing }">
        <template v-if="missing">برای هر مورد حداقل یک نوع رزرو انتخاب کنید.</template>
        <template v-else>هر مورد در صفحه‌ی بعد برای هر نوعی که انتخاب کردید قوانین جدا می‌گیرد.</template>
      </p>
    </template>

    <div class="sc-foot">
      <button type="button" class="sc-back" @click="router.push({ name: 'business-schedule' })">بازگشت</button>
      <button type="button" class="sc-next" :disabled="!ready" @click="router.push({ name: 'business-schedule-rules' })">ادامه</button>
    </div>
  </SetupFrame>
</template>
