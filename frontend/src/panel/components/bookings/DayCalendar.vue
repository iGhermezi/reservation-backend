<script setup>
import { computed, ref } from 'vue'
import * as M from '../../data/bookingsModel.js'
import { monthLength, monthNames, weekShort } from '../../data/jalali.js'
import { weekDays } from '../../data/scheduleRules.js'
import { blocksOn, dayOff } from '../../data/schedule.js'
import DayEditorModal from './DayEditorModal.vue'
import NavIcon from '../layout/NavIcon.vue'

const props = defineProps({ state: { type: Object, required: true }, today: { type: Number, required: true } })
const emit = defineEmits(['changed'])
const { fa, dnOfJ, jOf, wdOf } = M

const cur = ref({ y: jOf(props.today).jy, m: jOf(props.today).jm })
const step = (n) => { let m = cur.value.m + n, y = cur.value.y; if (m > 12) { m = 1; y++ } if (m < 1) { m = 12; y-- } cur.value = { y, m } }
const sel = ref(0)

const cells = computed(() => {
  const { y, m } = cur.value, first = dnOfJ(y, m, 1), st = props.state
  const days = Array.from({ length: monthLength(y, m) }, (_, k) => {
    const d = first + k
    return {
      d, n: fa(k + 1), past: d < props.today, now: d === props.today, fri: wdOf(d) === 6,
      off: dayOff(st.cfg, st.closures, d, st.days),
      custom: !!st.days?.[d] || (st.cfg.model === 'timed' && blocksOn(st.blocks, d).length > 0),
    }
  })
  return { pad: wdOf(first), days }
})
const title = computed(() => `${monthNames[cur.value.m - 1]} ${fa(cur.value.y)}`)
const customCount = computed(() => Object.keys(props.state.days ?? {}).filter((d) => +d >= props.today).length)
const onSaved = () => { sel.value = 0; emit('changed') }
</script>

<template>
  <section class="tm-sec tm-dc">
    <h3>تقویم روزها</h3>
    <p class="tm-note">تنظیمات بالا برای همه‌ی روزها یکسان است. روی هر روز بزنید تا فقط همان روز را تغییر دهید: ساعت شروع و پایان، مدت نوبت‌ها، تعطیلی یا بازبودن روز و تعطیلی ساعتی.</p>

    <div class="tm-dc__bar">
      <button class="tm-datebar__arrow" aria-label="ماه قبل" @click="step(-1)"><NavIcon name="chevr" /></button>
      <strong>{{ title }}</strong>
      <button class="tm-datebar__arrow" aria-label="ماه بعد" @click="step(1)"><NavIcon name="chevl" /></button>
    </div>

    <div class="tm-dc__grid">
      <span v-for="w in weekShort" :key="w" class="tm-dc__w">{{ w }}</span>
      <i v-for="p in cells.pad" :key="'p' + p" />
      <button
        v-for="c in cells.days" :key="c.d" class="tm-dc__d" :disabled="c.past"
        :class="{ now: c.now, off: c.off, custom: c.custom, fri: c.fri }"
        :aria-label="`${weekDays[wdOf(c.d)]} ${c.n} ${monthNames[cur.m - 1]}${c.off ? '، تعطیل' : ''}${c.custom ? '، تنظیم اختصاصی' : ''}`"
        @click="sel = c.d"
      >{{ c.n }}</button>
    </div>

    <div class="tm-legend">
      <span><i class="tm-sw dcnow" />امروز</span>
      <span><i class="tm-sw dcoff" />تعطیل</span>
      <span><i class="tm-sw dccustom" />تنظیم اختصاصی</span>
      <span v-if="customCount" class="dim">{{ fa(customCount) }} روز آینده تنظیم اختصاصی دارد.</span>
    </div>

    <DayEditorModal v-if="sel" :key="sel" :state="state" :dn="sel" :today="today" @close="sel = 0" @changed="emit('changed')" @saved="onSaved" />
  </section>
</template>
