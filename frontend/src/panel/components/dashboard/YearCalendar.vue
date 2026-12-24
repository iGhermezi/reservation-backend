<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import * as M from '../../data/bookingsModel.js'
import { monthLength, monthNames, weekShort } from '../../data/jalali.js'

const props = defineProps({
  selected: { type: Number, required: true },
  today: { type: Number, required: true },
  min: { type: Number, default: 0 },
})
const emit = defineEmits(['select', 'close'])
const { fa, dnOfJ, jOf, wdOf } = M

const year = ref(jOf(props.selected).jy)
const mode = ref('months')
const pageStart = ref(0)

const months = computed(() =>
  monthNames.map((name, i) => {
    const m = i + 1, first = dnOfJ(year.value, m, 1)
    const days = Array.from({ length: monthLength(year.value, m) }, (_, k) => {
      const d = first + k
      return { d, n: fa(k + 1), past: d < props.today, off: d < props.min, now: d === props.today, sel: d === props.selected, fri: wdOf(d) === 6 }
    })
    return { name, pad: wdOf(first), days }
  }),
)

const years = computed(() => Array.from({ length: 12 }, (_, i) => pageStart.value + i))
function openYears() { pageStart.value = year.value - 5; mode.value = 'years' }
function pickYear(y) { year.value = y; mode.value = 'months' }

const dlg = ref(null)
const onKey = (e) => { if (e.key === 'Escape') emit('close') }
onMounted(async () => { window.addEventListener('keydown', onKey); await nextTick(); dlg.value?.focus() })
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <Teleport to="body">
    <div class="tm-cal-back" @click.self="emit('close')">
      <section ref="dlg" class="tm-cal" role="dialog" aria-modal="true" aria-label="تقویم سالانه" tabindex="-1">
        <header class="tm-cal__head">

          <button class="tm-cal__nav" :aria-label="mode === 'months' ? 'سال قبل' : '۱۲ سال قبل'" @click="mode === 'months' ? year-- : (pageStart -= 12)">›</button>
          <button v-if="mode === 'months'" class="tm-cal__year" aria-label="انتخاب سال" @click="openYears">{{ fa(year) }}</button>
          <strong v-else class="tm-cal__year static">انتخاب سال</strong>
          <button class="tm-cal__nav" :aria-label="mode === 'months' ? 'سال بعد' : '۱۲ سال بعد'" @click="mode === 'months' ? year++ : (pageStart += 12)">‹</button>
          <button class="tm-cal__x" aria-label="بستن" @click="emit('close')">×</button>
        </header>

        <div v-if="mode === 'years'" class="tm-cal__years">
          <button v-for="y in years" :key="y" :class="{ on: y === year, now: y === jOf(today).jy }" @click="pickYear(y)">{{ fa(y) }}</button>
        </div>

        <div v-else class="tm-cal__months">
          <div v-for="m in months" :key="m.name" class="tm-mo">
            <h3>{{ m.name }}</h3>
            <div class="tm-mo__grid">
              <span v-for="w in weekShort" :key="w" class="tm-mo__w">{{ w }}</span>
              <i v-for="p in m.pad" :key="'p' + p" />
              <button
                v-for="day in m.days" :key="day.d" class="tm-mo__d"
                :class="{ past: day.past, now: day.now, sel: day.sel, fri: day.fri }" :disabled="day.off"
                @click="emit('select', day.d)"
              >{{ day.n }}</button>
            </div>
          </div>
        </div>
      </section>
    </div>
  </Teleport>
</template>
