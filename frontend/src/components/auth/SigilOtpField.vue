<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { toEnglishDigits } from '../../utils/phone.js'

const props = defineProps({
  length: { type: Number, default: 6, validator: (v) => v === 4 || v === 6 },
  destination: { type: String, default: '' },
  verify: { type: Function, required: true },
})
const emit = defineEmits(['verified'])

const EASE = 'cubic-bezier(0.22, 1, 0.36, 1)'
const DEFAULT_ERR = 'کد وارد شده اشتباه است.'

const uid = `sg-${Math.random().toString(36).slice(2, 8)}`
const titleId = `${uid}-title`
const errId = `${uid}-err`

const n = computed(() => props.length)
const blank = () => Array.from({ length: props.length }, () => '')

const vals = ref(blank())
const phase = ref('idle')
const focused = ref(null)
const status = ref('')
const errorMsg = ref('')
const reduced = ref(false)
const busy = computed(() => phase.value === 'checking' || phase.value === 'ok')

let pending = []
let running = []
let timers = []
let redirecting = false

const rowEl = ref(null)
const cursorEl = ref(null)
const sealSvgEl = ref(null)
const sealRingEl = ref(null)
const sealCheckEl = ref(null)
const sealPulseEl = ref(null)
const cellEls = []
const inputEls = []
const winEls = []
const digitEls = []
const flashEls = []
const sparkEls = []
const arcEls = []

const setPhase = (p) => { phase.value = p }
function later(fn, ms) {
  const id = window.setTimeout(fn, ms)
  timers.push(id)
  return id
}
function clearTimers() {
  timers.forEach((t) => window.clearTimeout(t))
  timers = []
}
function play(el, frames, opts) {
  if (!el) return null
  const a = el.animate(frames, opts)
  running.push(a)
  return a
}
function say(msg) {
  status.value = ''
  requestAnimationFrame(() => { status.value = msg })
}

function commit(next, anims) {
  vals.value = next
  pending.push(...anims)
}
function firstEmpty() {
  const i = vals.value.findIndex((v) => !v)
  return i === -1 ? n.value - 1 : i
}
function focusCell(i) {
  const el = inputEls[Math.max(0, Math.min(n.value - 1, i))]
  if (!el) return
  el.focus({ preventScroll: true })
  el.select()
}

watch(vals, () => {
  const list = pending
  pending = []
  if (reduced.value) return
  for (const { i, prev, next, delay } of list) {
    const win = winEls[i]
    const digit = digitEls[i]
    if (prev && win && digit) {
      const ghost = digit.cloneNode(false)
      ghost.textContent = prev
      ghost.setAttribute('data-ghost', '')
      win.appendChild(ghost)
      const out = ghost.animate(
        [
          { transform: 'translateY(0)', opacity: 1 },
          { transform: 'translateY(26%)', opacity: 0 },
        ],
        { duration: 280, delay, easing: 'cubic-bezier(0.4, 0, 1, 1)', fill: 'backwards' },
      )
      const drop = () => ghost.remove()
      out.finished.then(drop, drop)
    }
    if (!next) continue
    play(digit, [
      { transform: 'translateY(-30%)', opacity: 0 },
      { transform: 'translateY(0)', opacity: 1 },
    ], { duration: 440, delay, easing: EASE, fill: 'backwards' })
    play(arcEls[i], [{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }],
      { duration: 720, delay, easing: 'cubic-bezier(0.35, 0, 0.15, 1)' })
    play(sparkEls[i], [
      { opacity: 0, offset: 0 },
      { opacity: 1, offset: 0.12 },
      { opacity: 1, offset: 0.72 },
      { opacity: 0, offset: 1 },
    ], { duration: 760, delay, easing: 'linear' })
    play(flashEls[i], [
      { transform: 'scale(0.92)', opacity: 0 },
      { transform: 'scale(1.02)', opacity: 0.7, offset: 0.5 },
      { transform: 'scale(1.16)', opacity: 0 },
    ], { duration: 900, delay: delay + 120, easing: EASE })
  }
}, { flush: 'post' })

function placeCursor(i, glide) {
  const cur = cursorEl.value
  const cell = cellEls[i]
  if (!cur || !cell || !cell.offsetWidth) return
  cur.style.width = `${cell.offsetWidth}px`
  cur.style.height = `${cell.offsetHeight}px`
  const to = `translate3d(${cell.offsetLeft}px, ${cell.offsetTop}px, 0)`
  if (glide) {
    cur.style.transform = to
  } else {
    cur.style.transition = 'none'
    cur.style.transform = to
    void cur.offsetWidth
    cur.style.transition = ''
  }
  cur.setAttribute('data-moving', '')
  window.setTimeout(() => cur.removeAttribute('data-moving'), glide && !reduced.value ? 420 : 0)
}
function onResize() {
  if (focused.value !== null) placeCursor(focused.value, false)
}

async function check(entered) {
  setPhase('checking')
  say('در حال بررسی کد...')
  const started = Date.now()
  let failure = null
  try {
    await props.verify(entered)
  } catch (e) {
    failure = e
  }
  const wait = Math.max(0, (reduced.value ? 300 : 1100) - (Date.now() - started))
  later(() => {
    if (failure) {
      errorMsg.value = failure?.message || DEFAULT_ERR
      setPhase('error')
      say(errorMsg.value)
    } else {
      setPhase('ok')
      say('کد تایید شد. وارد شدید.')
      emit('verified', entered)
    }
  }, wait)
}

function maybeSubmit() {

  later(() => {
    const p = phase.value
    if (vals.value.every(Boolean) && p !== 'checking' && p !== 'ok' && p !== 'error') {
      check(vals.value.join(''))
    }
  }, reduced.value ? 0 : 320)
}

function onSubmit() {
  const p = phase.value
  if (p === 'checking' || p === 'ok') return
  if (!vals.value.every(Boolean)) {
    focusCell(firstEmpty())
    return
  }
  check(vals.value.join(''))
}

watch(phase, (p) => {
  if (p === 'error') focusCell(0)
  if (p !== 'ok' || reduced.value) return
  const row = rowEl.value
  if (!row) return
  const box = row.getBoundingClientRect()
  const cx = box.left + box.width / 2
  const cy = box.top + box.height / 2
  const mid = (n.value - 1) / 2
  cellEls.slice(0, n.value).forEach((cell, i) => {
    if (!cell) return
    const r = cell.getBoundingClientRect()
    play(cell, [
      { transform: 'translate3d(0, 0, 0) scale(1)', opacity: 1 },
      { transform: `translate3d(${cx - (r.left + r.width / 2)}px, ${cy - (r.top + r.height / 2)}px, 0) scale(0.34)`, opacity: 0 },
    ], { duration: 640, delay: (mid - Math.abs(i - mid)) * 70, easing: 'cubic-bezier(0.7, 0, 0.3, 1)', fill: 'forwards' })
  })
  play(sealSvgEl.value, [
    { transform: 'scale(0.4)', opacity: 0 },
    { transform: 'scale(1)', opacity: 1 },
  ], { duration: 720, delay: 460, easing: EASE, fill: 'both' })
  play(sealRingEl.value, [{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }],
    { duration: 700, delay: 520, easing: 'cubic-bezier(0.65, 0, 0.35, 1)', fill: 'both' })
  play(sealCheckEl.value, [{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }],
    { duration: 420, delay: 1060, easing: EASE, fill: 'both' })
  play(sealPulseEl.value, [
    { transform: 'scale(0.86)', opacity: 0.8 },
    { transform: 'scale(2.1)', opacity: 0 },
  ], { duration: 1250, delay: 1120, easing: EASE })
}, { flush: 'post' })

function reset(refocus = false) {
  clearTimers()
  running.forEach((a) => a.cancel())
  running = []
  pending = []
  vals.value = blank()
  errorMsg.value = ''
  setPhase('idle')
  status.value = ''
  if (refocus) requestAnimationFrame(() => focusCell(0))
}
watch(() => props.length, () => reset(false))
defineExpose({ reset })

function leaveError() {
  if (phase.value !== 'error') return false
  vals.value = blank()
  setPhase('filling')
  return true
}

function distribute(str, from) {
  const chars = str.slice(0, n.value).split('')
  const start = chars.length >= n.value ? 0 : from
  const next = [...vals.value]
  const anims = []
  let i = start
  for (const ch of chars) {
    if (i >= n.value) break
    anims.push({ i, prev: next[i], next: ch, delay: (i - start) * 62 })
    next[i] = ch
    i += 1
  }
  commit(next, anims)
  setPhase('filling')
  focusCell(Math.min(i, n.value - 1))
  maybeSubmit()
}

function onChange(i, e) {
  const el = e.target

  nextTick(() => { el.value = vals.value[i] ?? '' })

  const wasError = leaveError()
  const old = wasError ? '' : vals.value[i]
  const typed = toEnglishDigits(el.value).replace(/\D/g, '')
  if (!typed) {
    if (old) commit(vals.value.map((v, k) => (k === i ? '' : v)), [{ i, prev: old, next: '', delay: 0 }])
    return
  }
  let ch = typed
  if (old && typed.length === old.length + 1) ch = typed.startsWith(old) ? typed.slice(old.length) : typed.slice(0, 1)
  if (ch.length > 1) {
    distribute(ch, wasError ? 0 : i)
    return
  }
  const at = wasError ? 0 : i
  const next = vals.value.map((v, k) => (k === at ? ch : v))
  commit(next, [{ i: at, prev: wasError ? '' : old, next: ch, delay: 0 }])
  setPhase('filling')
  if (at < n.value - 1) {
    const after = next.findIndex((v, k) => k > at && !v)
    const before = next.findIndex((v) => !v)
    focusCell(after !== -1 ? after : before !== -1 ? before : at + 1)
  }
  maybeSubmit()
}

function clearAt(i) {
  const old = vals.value[i]
  if (!old) return
  commit(vals.value.map((v, k) => (k === i ? '' : v)), [{ i, prev: old, next: '', delay: 0 }])
}

function onKeyDown(i, e) {
  if (e.metaKey || e.ctrlKey || e.altKey) return
  switch (e.key) {
    case 'Backspace':
      e.preventDefault()
      if (leaveError()) { focusCell(0); return }
      if (vals.value[i]) clearAt(i)
      else if (i > 0) { clearAt(i - 1); focusCell(i - 1) }
      setPhase('filling')
      break
    case 'Delete':
      e.preventDefault()
      if (leaveError()) { focusCell(0); return }
      clearAt(i)
      break
    case 'ArrowLeft': e.preventDefault(); focusCell(i - 1); break
    case 'ArrowRight': e.preventDefault(); focusCell(i + 1); break
    case 'Home': e.preventDefault(); focusCell(0); break
    case 'End': e.preventDefault(); focusCell(firstEmpty()); break
    default: break
  }
}

function onPaste(i, e) {
  const only = toEnglishDigits(e.clipboardData.getData('text')).replace(/\D/g, '')
  if (!only) return
  e.preventDefault()
  const wasError = leaveError()
  distribute(only, wasError ? 0 : i)
}

function onFocus(i) {
  inputEls[i]?.select()
  const target = firstEmpty()
  let landed = i
  if (!redirecting && !vals.value.every(Boolean) && i > target) {
    redirecting = true
    focusCell(target)
    requestAnimationFrame(() => { redirecting = false })
    landed = target
  }
  placeCursor(landed, focused.value !== null)
  focused.value = landed
}
function onBlur() {
  window.setTimeout(() => {
    if (!rowEl.value?.contains(document.activeElement)) focused.value = null
  }, 0)
}

let mq = null
const onMq = () => { reduced.value = mq.matches }
onMounted(() => {
  mq = window.matchMedia('(prefers-reduced-motion: reduce)')
  onMq()
  mq.addEventListener('change', onMq)
  window.addEventListener('resize', onResize)
})
onBeforeUnmount(() => {
  mq?.removeEventListener('change', onMq)
  window.removeEventListener('resize', onResize)
  clearTimers()
  running.forEach((a) => a.cancel())
})
</script>

<template>
  <section
    class="sg"
    dir="rtl"
    :data-state="phase"
    :data-reduced="reduced ? '' : null"
    aria-label="تایید شماره موبایل"
  >
    <span class="sg-flood" aria-hidden="true" />

    <form class="sg-form" novalidate @submit.prevent="onSubmit">
      <h2 :id="titleId" class="sg-title">
        <span class="sg-swap sg-swap--idle">کد تایید را وارد کنید</span>
        <span class="sg-swap sg-swap--ok" :aria-hidden="phase !== 'ok'">شماره‌ات تایید شد</span>
      </h2>
      <p class="sg-sub">
        <span class="sg-swap sg-swap--idle">
          کد {{ n }} رقمی ارسال‌شده به <b dir="ltr">{{ destination }}</b> را وارد کنید.
        </span>
        <span class="sg-swap sg-swap--ok" :aria-hidden="phase !== 'ok'">با موفقیت وارد شدید.</span>
      </p>

      <div class="sg-wrap">
        <div
          ref="rowEl"
          class="sg-row"
          dir="ltr"
          role="group"
          :aria-labelledby="titleId"
          :aria-describedby="errId"
        >
          <span
            ref="cursorEl"
            class="sg-cursor"
            :data-on="focused !== null && !busy ? '' : null"
            :data-digit="focused !== null && vals[focused] ? '' : null"
            aria-hidden="true"
          />
          <label
            v-for="(v, i) in vals"
            :key="i"
            :ref="(el) => (cellEls[i] = el)"
            class="sg-cell"
            :data-filled="v ? '' : null"
          >
            <span class="sr-only">رقم {{ i + 1 }} از {{ n }}</span>
            <input
              :ref="(el) => (inputEls[i] = el)"
              class="sg-input"
              type="text"
              inputmode="numeric"
              pattern="[0-9]*"
              :maxlength="n"
              :autocomplete="i === 0 ? 'one-time-code' : 'off'"
              enterkeyhint="done"
              :value="v"
              :disabled="busy"
              :aria-invalid="phase === 'error' ? 'true' : null"
              @input="onChange(i, $event)"
              @keydown="onKeyDown(i, $event)"
              @paste="onPaste(i, $event)"
              @focus="onFocus(i)"
              @blur="onBlur"
            />
            <span :ref="(el) => (winEls[i] = el)" class="sg-win" aria-hidden="true">
              <span :ref="(el) => (digitEls[i] = el)" class="sg-digit">{{ v }}</span>
            </span>
            <span :ref="(el) => (flashEls[i] = el)" class="sg-flash" aria-hidden="true" />
            <svg :ref="(el) => (sparkEls[i] = el)" class="sg-spark" viewBox="0 0 60 70" aria-hidden="true" focusable="false">
              <rect :ref="(el) => (arcEls[i] = el)" class="sg-arc" x="0.9" y="0.9" width="58.2" height="68.2" rx="15.4" pathLength="1" stroke-linecap="round" />
            </svg>
          </label>
        </div>

        <span class="sg-scan" aria-hidden="true" />

        <div class="sg-seal" aria-hidden="true">
          <span ref="sealPulseEl" class="sg-pulse" />
          <svg ref="sealSvgEl" class="sg-seal-svg" viewBox="0 0 64 64" fill="none" focusable="false">
            <rect class="sg-plate" x="5" y="5" width="54" height="54" rx="18" />
            <rect ref="sealRingEl" class="sg-ring" x="5" y="5" width="54" height="54" rx="18" pathLength="1" stroke-linecap="round" />
            <path ref="sealCheckEl" class="sg-check" d="M20 33 L28.5 41.5 L45 23.5" pathLength="1" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </div>
      </div>

      <p :id="errId" class="sg-err">{{ phase === 'error' ? errorMsg : '' }}</p>

      <div class="sg-actions">
        <div class="sg-foot" :aria-hidden="phase === 'ok'">
          <slot name="footer" :phase="phase" />
        </div>
      </div>

      <button type="submit" class="sr-only" :disabled="busy">تایید کد</button>
    </form>

    <p class="sr-only" role="status" aria-live="polite">{{ status }}</p>
  </section>
</template>

<style>
.sg {
  --sg-ease: cubic-bezier(0.22, 1, 0.36, 1);
  --sg-display: var(--font-fa, 'Vazirmatn'), Tahoma, sans-serif;

  --sg-text: #fff; --sg-muted: rgba(255, 255, 255, 0.7); --sg-strong: #fff;
  --sg-sunk: rgba(10, 14, 30, 0.4); --sg-line: rgba(255, 255, 255, 0.16);
  --sg-accent: #e8b04b; --sg-lift: #f3cf86;
  --sg-glow: rgba(232, 176, 75, 0.42); --sg-ring: rgba(232, 176, 75, 0.16);
  --sg-fill-bg: rgba(232, 176, 75, 0.1); --sg-fill-line: rgba(232, 176, 75, 0.55);
  --sg-ok: #1fe0c8; --sg-ok-glow: rgba(31, 224, 200, 0.34); --sg-ok-wash: rgba(31, 224, 200, 0.1);
  --sg-bad: #ff6b81; --sg-bad-bg: rgba(255, 77, 109, 0.1); --sg-bad-text: #ffd0d0;
  --sg-bad-digit: #ffc2cd; --sg-bad-ring: rgba(255, 77, 109, 0.18); --sg-bad-glow: rgba(255, 77, 109, 0.3);
  --sg-plate: rgba(10, 20, 30, 0.86); --sg-tick: #fff;
  --sg-scan: 243, 207, 134;

  position: relative;
  width: 100%;
  padding: 4px 0 2px;
  color: var(--sg-text);
  font-family: var(--sg-display);
  font-size: 16px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}
@media (min-width: 900px) {
  .sg {
    --sg-text: #1a2036; --sg-muted: rgba(26, 32, 54, 0.64); --sg-strong: rgba(26, 32, 54, 0.9);
    --sg-sunk: rgba(26, 32, 54, 0.035); --sg-line: rgba(26, 32, 54, 0.12);
    --sg-accent: #b8893f; --sg-lift: #e8b04b;
    --sg-glow: rgba(232, 176, 75, 0.34); --sg-ring: rgba(232, 176, 75, 0.2);
    --sg-fill-bg: rgba(232, 176, 75, 0.1); --sg-fill-line: rgba(184, 137, 63, 0.55);
    --sg-ok: #10b3a0; --sg-ok-glow: rgba(16, 179, 160, 0.22); --sg-ok-wash: rgba(16, 179, 160, 0.08);
    --sg-bad: #e0385a; --sg-bad-bg: rgba(224, 56, 90, 0.06); --sg-bad-text: #c0213f;
    --sg-bad-digit: #c0213f; --sg-bad-ring: rgba(224, 56, 90, 0.16); --sg-bad-glow: rgba(224, 56, 90, 0.26);
    --sg-plate: #fff; --sg-tick: #0b8e7f;
    --sg-scan: 232, 176, 75;

    padding: 28px 24px 22px;
    border-radius: 30px;
    overflow: hidden;
    background: linear-gradient(168deg, #ffffff, #faf5ea);
    box-shadow:
      inset 0 1px 0 #fff,
      0 34px 70px -34px rgba(70, 48, 16, 0.38),
      0 0 0 1px rgba(184, 137, 63, 0.18);
  }
}
.sg *, .sg *::before, .sg *::after { box-sizing: border-box; }

.sg-flood {
  position: absolute; inset: 0; z-index: 0; pointer-events: none; opacity: 0; transition: opacity 0.8s var(--sg-ease);
  background:
    radial-gradient(70% 44% at 50% 52%, var(--sg-ok-glow), transparent 72%),
    radial-gradient(120% 80% at 50% 50%, var(--sg-ok-wash), transparent 70%);
}
.sg[data-state='ok'] .sg-flood { opacity: 1; }
.sg-form { position: relative; z-index: 1; margin: 0; text-align: center; }
.sg-title, .sg-sub { position: relative; display: grid; }
.sg-swap { grid-area: 1 / 1; transition: opacity 0.5s var(--sg-ease), transform 0.5s var(--sg-ease); }
.sg-title { margin: 0 0 8px; font-size: 1.3rem; font-weight: 700; line-height: 1.5; }
.sg-sub { margin: 0 0 26px; font-size: 0.86rem; line-height: 1.8; color: var(--sg-muted); }
.sg-sub b { font-weight: 700; color: var(--sg-strong); letter-spacing: 0.04em; unicode-bidi: isolate; }
.sg-swap--ok { opacity: 0; transform: translateY(6px); pointer-events: none; }
.sg[data-state='ok'] .sg-swap--idle { opacity: 0; transform: translateY(-6px); }
.sg[data-state='ok'] .sg-swap--ok { opacity: 1; transform: none; transition-delay: 0.14s; }

.sg-wrap { position: relative; isolation: isolate; }
.sg-row { position: relative; display: flex; justify-content: center; gap: clamp(6px, 2vw, 11px); }
.sg-cell {
  position: relative; flex: 1 1 0; min-width: 0; max-width: 64px; aspect-ratio: 60 / 70; border-radius: 16px;
  background: var(--sg-sunk); box-shadow: inset 0 0 0 1px var(--sg-line); cursor: text;
  transition: box-shadow 0.28s var(--sg-ease), background-color 0.28s var(--sg-ease);
}
.sg-cell[data-filled] { background: var(--sg-fill-bg); box-shadow: inset 0 0 0 1px var(--sg-fill-line); }
.sg-input {
  position: absolute; inset: 0; z-index: 3; width: 100%; height: 100%; padding: 0; border: 0; border-radius: inherit;
  background: transparent; font-family: var(--sg-display); font-size: clamp(20px, 6vw, 28px); font-weight: 600;
  color: transparent; caret-color: transparent; text-align: center; outline: none; -webkit-tap-highlight-color: transparent;
}
.sg-input::selection { background: transparent; }
.sg-input:disabled { cursor: default; }
.sg[data-state='ok'] .sg-input { display: none; }
.sg-win { position: absolute; inset: 0; z-index: 2; overflow: hidden; border-radius: inherit; }
.sg-digit {
  position: absolute; inset: 0; display: grid; place-items: center; font-family: var(--sg-display);
  font-size: clamp(20px, 6vw, 28px); font-weight: 600; font-variant-numeric: tabular-nums; line-height: 1;
  color: var(--sg-text); transition: color 0.3s var(--sg-ease);
}
.sg-flash {
  position: absolute; inset: -6%; z-index: 1; pointer-events: none; border-radius: 19px; opacity: 0;
  background: radial-gradient(58% 58% at 50% 50%, var(--sg-glow), transparent 70%);
}
.sg-spark { position: absolute; inset: 0; z-index: 3; width: 100%; height: 100%; overflow: visible; pointer-events: none; opacity: 0; }
.sg-arc {
  fill: none; stroke: var(--sg-lift); stroke-width: 1.7; stroke-dasharray: 0.13 0.87; stroke-dashoffset: 1;
  filter: drop-shadow(0 0 4px var(--sg-accent));
}

.sg-cursor {
  position: absolute; left: 0; top: 0; z-index: 4; pointer-events: none; border-radius: 16px; opacity: 0;
  background: var(--sg-fill-bg); box-shadow: inset 0 0 0 1.5px var(--sg-accent), 0 0 0 4px var(--sg-ring);
  transition: opacity 0.22s linear, transform 0.42s var(--sg-ease);
}
.sg-cursor[data-on] { opacity: 1; }
.sg-cursor::before {
  content: ''; position: absolute; inset: -16%; border-radius: 23px;
  background: radial-gradient(60% 60% at 50% 50%, var(--sg-glow), transparent 72%);
}
.sg-cursor::after {
  content: ''; position: absolute; left: 50%; top: 30%; width: 2px; height: 40%; margin-left: -1px; border-radius: 2px;
  background: var(--sg-lift); animation: sg-blink 1.1s steps(1, end) infinite;
}
.sg-cursor[data-moving]::after, .sg-cursor[data-digit]::after { opacity: 0; animation: none; }
@keyframes sg-blink { 0%, 55% { opacity: 1; } 56%, 100% { opacity: 0; } }

.sg-scan {
  position: absolute; inset: -8px -12px; z-index: 4; pointer-events: none; opacity: 0; transform: translate3d(-100%, 0, 0);
  background: linear-gradient(100deg, transparent 34%, rgba(var(--sg-scan), 0.2) 47%, rgba(var(--sg-scan), 0.4) 50%, rgba(var(--sg-scan), 0.2) 53%, transparent 66%);
  -webkit-mask-image: linear-gradient(180deg, transparent, #000 22%, #000 78%, transparent);
  mask-image: linear-gradient(180deg, transparent, #000 22%, #000 78%, transparent);
}
.sg[data-state='checking'] .sg-scan { opacity: 1; animation: sg-sweep 0.75s cubic-bezier(0.5, 0, 0.5, 1) 2; }
@keyframes sg-sweep { from { transform: translate3d(-100%, 0, 0); } to { transform: translate3d(100%, 0, 0); } }
.sg[data-state='checking'] .sg-cell { background: var(--sg-fill-bg); box-shadow: inset 0 0 0 1px var(--sg-fill-line); }
.sg[data-state='checking'] .sg-digit { color: var(--sg-muted); }

.sg[data-state='error'] .sg-cell { background: var(--sg-bad-bg); box-shadow: inset 0 0 0 1.5px var(--sg-bad); }
.sg[data-state='error'] .sg-cursor { box-shadow: inset 0 0 0 1.5px var(--sg-bad), 0 0 0 4px var(--sg-bad-ring); background: var(--sg-bad-bg); }
.sg[data-state='error'] .sg-cursor::before { background: radial-gradient(60% 60% at 50% 50%, var(--sg-bad-glow), transparent 72%); }
.sg[data-state='error'] .sg-cursor::after { background: var(--sg-bad); }
.sg[data-state='error'] .sg-digit { color: var(--sg-bad-digit); }
.sg[data-state='error'] .sg-arc { stroke: var(--sg-bad); }
.sg-err {
  margin: 14px 0 0; min-height: 22px; font-size: 0.8rem; font-weight: 500; line-height: 22px; color: var(--sg-bad-text);
  opacity: 0; transform: translateY(-4px); transition: opacity 0.35s var(--sg-ease), transform 0.35s var(--sg-ease);
}
.sg[data-state='error'] .sg-err { opacity: 1; transform: none; }

.sg-seal {
  position: absolute; inset: 0; z-index: 5; display: grid; place-items: center; visibility: hidden; opacity: 0;
  pointer-events: none; transition: opacity 0.2s linear, visibility 0s linear 0.2s;
}
.sg[data-state='ok'] .sg-seal { visibility: visible; opacity: 1; transition: opacity 0.2s linear, visibility 0s; }
.sg[data-state='ok'][data-reduced] .sg-row { opacity: 0; transition: opacity 0.3s linear; }
.sg-seal-svg { width: 62px; height: 62px; overflow: visible; filter: drop-shadow(0 6px 22px var(--sg-ok-glow)); }
.sg-plate { fill: var(--sg-plate); }
.sg-ring { fill: none; stroke: var(--sg-ok); stroke-width: 2.4; stroke-dasharray: 1; stroke-dashoffset: 1; }
.sg-check { fill: none; stroke: var(--sg-tick); stroke-width: 4.4; stroke-dasharray: 1; stroke-dashoffset: 1; }
.sg[data-reduced] .sg-ring, .sg[data-reduced] .sg-check { stroke-dashoffset: 0; }
.sg-pulse { position: absolute; inset: 0; margin: auto; width: 62px; height: 62px; border-radius: 20px; box-shadow: 0 0 0 1.5px var(--sg-ok); opacity: 0; }

.sg-actions { display: grid; margin-top: 10px; min-height: 44px; }
.sg-foot { grid-area: 1 / 1; display: flex; align-items: center; justify-content: center; transition: opacity 0.4s var(--sg-ease), transform 0.4s var(--sg-ease); }
.sg-foot .auth-hint { width: 100%; }
.sg[data-state='ok'] .sg-foot { opacity: 0; transform: translateY(-8px); pointer-events: none; }
.sg .sr-only {
  position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden;
  clip: rect(0 0 0 0); clip-path: inset(50%); white-space: nowrap; border: 0;
}

@media (prefers-reduced-motion: reduce) {
  .sg *, .sg *::before, .sg *::after { animation-duration: 0.01ms !important; animation-iteration-count: 1 !important; transition-duration: 0.01ms !important; }
  .sg .sg-swap, .sg .sg-flood, .sg .sg-err, .sg .sg-foot, .sg .sg-row { transition-duration: 0.2s !important; }
  .sg .sg-cursor::after { opacity: 1; animation: none; }
  .sg .sg-scan { display: none; }
}
</style>
