<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { monthNames, weekShort, monthLength, firstColumn, today, stamp, parse, pretty } from '../../../data/jalali.js'

const props = defineProps({
  modelValue: { type: String, default: '' },
  label: { type: String, default: '' },
  min: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue'])

const root = ref(null)
const trigger = ref(null)
const open = ref(false)
const vy = ref(1)
const vm = ref(1)

const now = today()
const fa = (n) => Number(n).toLocaleString('fa-IR', { useGrouping: false })

const years = computed(() => {
  const list = []
  const from = Math.min(now.y - 1, vy.value)
  const to = Math.max(now.y + 10, vy.value)
  for (let y = from; y <= to; y++) list.push(y)
  return list
})

const cells = computed(() => {
  const blanks = Array.from({ length: firstColumn(vy.value, vm.value) }, () => null)
  const days = Array.from({ length: monthLength(vy.value, vm.value) }, (_, i) => i + 1)
  return [...blanks, ...days]
})

const isOff = (d) => !!props.min && stamp(vy.value, vm.value, d) < props.min
const isOn = (d) => stamp(vy.value, vm.value, d) === props.modelValue
const isToday = (d) => vy.value === now.y && vm.value === now.m && d === now.d

function openIt() {
  const p = parse(props.modelValue) || parse(props.min) || now
  vy.value = p.y
  vm.value = p.m
  open.value = true
}
function toggle() {
  if (open.value) open.value = false
  else openIt()
}
function shift(n) {
  let m = vm.value + n
  let y = vy.value
  if (m > 12) { m = 1; y++ }
  if (m < 1) { m = 12; y-- }
  vm.value = m
  vy.value = y
}
function pick(d) {
  if (isOff(d)) return
  emit('update:modelValue', stamp(vy.value, vm.value, d))
  open.value = false
  trigger.value?.focus()
}
function goToday() {
  vy.value = now.y
  vm.value = now.m
}
function clear() {
  emit('update:modelValue', '')
  open.value = false
}
function outside(e) {
  if (open.value && !root.value?.contains(e.target)) open.value = false
}
function esc(e) {
  if (e.key === 'Escape' && open.value) {
    open.value = false
    trigger.value?.focus()
  }
}

watch(() => props.min, (m) => {
  if (m && props.modelValue && props.modelValue < m) emit('update:modelValue', '')
})

onMounted(() => document.addEventListener('pointerdown', outside))
onBeforeUnmount(() => document.removeEventListener('pointerdown', outside))
</script>

<template>
  <div ref="root" class="sc-tin sc-fld jd" @keydown="esc">
    <span>{{ label }}</span>
    <button
      ref="trigger" type="button" class="jd-trigger" :class="{ empty: !modelValue, open }"
      aria-haspopup="dialog" :aria-expanded="open" @click="toggle"
    >
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <rect x="4" y="5" width="16" height="15" rx="3.5" />
        <path d="M8.5 3v4M15.5 3v4M4 10h16" />
      </svg>
      {{ modelValue ? pretty(modelValue) : 'انتخاب تاریخ' }}
    </button>

    <div v-if="open" class="jd-pop" role="dialog" :aria-label="label">
      <div class="jd-bar">
        <button type="button" class="jd-step" aria-label="ماه قبل" @click="shift(-1)">
          <svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6" /></svg>
        </button>
        <select v-model.number="vm" aria-label="ماه">
          <option v-for="(n, i) in monthNames" :key="n" :value="i + 1">{{ n }}</option>
        </select>
        <select v-model.number="vy" aria-label="سال">
          <option v-for="y in years" :key="y" :value="y">{{ fa(y) }}</option>
        </select>
        <button type="button" class="jd-step" aria-label="ماه بعد" @click="shift(1)">
          <svg viewBox="0 0 24 24"><path d="M15 6l-6 6 6 6" /></svg>
        </button>
      </div>

      <div class="jd-grid">
        <span v-for="w in weekShort" :key="w" class="jd-wd">{{ w }}</span>
        <template v-for="(d, i) in cells" :key="i">
          <span v-if="d === null" />
          <button
            v-else type="button" class="jd-day"
            :class="{ on: isOn(d), today: isToday(d) }" :disabled="isOff(d)" :aria-pressed="isOn(d)"
            @click="pick(d)"
          >{{ fa(d) }}</button>
        </template>
      </div>

      <div class="jd-foot">
        <button type="button" @click="goToday">امروز</button>
        <button type="button" @click="clear">پاک کردن</button>
      </div>
    </div>
  </div>
</template>

<style>
.jd { position: relative; }
.jd-trigger {
  display: flex; align-items: center; justify-content: center; gap: .55rem; width: 100%; padding: .55rem .8rem;
  border: 0; border-radius: 1.1rem; color: #fff; font-size: .95rem;
  background: rgba(255,255,255,.07); box-shadow: inset 0 0 0 1px rgba(169,196,255,.2); transition: box-shadow .25s;
}
.jd-trigger.empty { color: rgba(210,220,250,.45); }
.jd-trigger.open, .jd-trigger:focus-visible { box-shadow: inset 0 0 0 1.5px var(--gold); outline: 0; }
.jd-trigger svg { width: 1.05rem; flex: none; fill: none; stroke: var(--gold-2); stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }

.jd-pop {
  position: absolute; z-index: 20; top: calc(100% + .4rem); inset-inline-start: 0; width: max(100%, 17rem); padding: .8rem; border-radius: 1.2rem;
  background: rgba(22,31,66,.96); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
  box-shadow: inset 0 0 0 1px rgba(169,196,255,.22), 0 26px 44px -16px rgba(0,0,0,.85);
  animation: jd-in .18s ease-out;
}
.jd-bar { display: flex; align-items: center; gap: .4rem; margin-bottom: .6rem; }
.jd-bar select {
  flex: 1; min-width: 0; padding: .4rem .3rem; border: 0; border-radius: .7rem; color: #fff; font-size: .85rem; text-align: center; color-scheme: dark;
  background: rgba(255,255,255,.08);
}
.jd-bar select:focus-visible { outline: 2px solid rgba(232,176,75,.7); }
.jd-step { flex: none; width: 2rem; height: 2rem; display: grid; place-items: center; border: 0; border-radius: 50%; background: rgba(255,255,255,.07); }
.jd-step:hover { background: rgba(232,176,75,.18); }
.jd-step svg { width: .9rem; fill: none; stroke: var(--gold-2); stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; }

.jd-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: .2rem; text-align: center; }
.jd-wd { padding: .25rem 0; font-size: .72rem; color: rgba(210,220,250,.5); }
.jd-day { aspect-ratio: 1; border: 0; border-radius: .7rem; background: none; color: #fff; font-size: .82rem; transition: background .2s; }
.jd-day:hover:not(:disabled) { background: rgba(232,176,75,.18); }
.jd-day.today { box-shadow: inset 0 0 0 1px rgba(247,223,163,.6); }
.jd-day.on { background: linear-gradient(160deg, var(--gold-2), var(--gold)); color: var(--ink); font-weight: 700; }
.jd-day:disabled { opacity: .25; cursor: not-allowed; }
.jd-day:focus-visible { outline: 2px solid rgba(232,176,75,.8); outline-offset: 1px; }

.jd-foot { display: flex; justify-content: space-between; margin-top: .6rem; }
.jd-foot button { padding: .3rem .5rem; border: 0; background: none; color: var(--gold-2); font-size: .8rem; }
.jd-foot button:hover { text-decoration: underline; }

@keyframes jd-in { from { opacity: 0; translate: 0 -6px; } }
</style>
