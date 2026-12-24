<script setup>
import { ref, computed } from 'vue'
import heroUrl from '../../../assets/business/steps-hero.jpg'
import bgUrl from '../../../assets/business/bg.jpg'

const props = defineProps({
  step: { type: Number, default: 1 },
  total: { type: Number, default: 15 },
})
const emit = defineEmits(['next', 'prev'])

const canNext = computed(() => props.step < props.total)
const canPrev = computed(() => props.step > 1)
const dx = ref(0)
const dragging = ref(false)
let startX = 0
let moved = false

function onDown(e) {
  if (!canNext.value) return
  dragging.value = true
  moved = false
  startX = e.clientX
  e.currentTarget.setPointerCapture?.(e.pointerId)
}
function onMove(e) {
  if (!dragging.value) return
  const d = e.clientX - startX
  if (Math.abs(d) > 6) moved = true
  dx.value = Math.max(-150, Math.min(0, d))
}
function onUp() {
  if (!dragging.value) return
  dragging.value = false
  const go = !moved || dx.value <= -60
  dx.value = 0
  if (go) emit('next')
}
function onKey(e) {
  if (e.key === 'Enter' || e.key === ' ') {
    e.preventDefault()
    if (canNext.value) emit('next')
  }
}

let tx = 0
let ty = 0
function onTouchStart(e) {
  tx = e.touches[0].clientX
  ty = e.touches[0].clientY
}
function onTouchEnd(e) {
  const t = e.changedTouches[0]
  const ddx = t.clientX - tx
  const ddy = t.clientY - ty
  if (Math.abs(ddx) < 70 || Math.abs(ddy) > 60) return
  if (ddx < 0 && canNext.value) emit('next')
  else if (ddx > 0 && canPrev.value) emit('prev')
}
</script>

<template>
  <div class="sf-shell" dir="rtl" :style="{ '--bg': `url(${bgUrl})` }">
    <div class="sf-wrap">
      <div class="sf-frame">
        <div class="sf-stage" @touchstart.passive="onTouchStart" @touchend.passive="onTouchEnd">
          <svg class="sf-waves" viewBox="0 0 1000 600" preserveAspectRatio="none" aria-hidden="true">
            <path d="M0 420 C 160 380 240 470 380 440 S 640 330 780 380 S 940 470 1000 430 L1000 600 L0 600Z" fill="rgba(150,172,210,.10)" />
            <path d="M0 500 C 140 470 260 540 420 510 S 700 440 840 480 S 960 540 1000 520 L1000 600 L0 600Z" fill="rgba(150,172,210,.12)" />
          </svg>

          <div class="sf-text">
            <slot />
          </div>

          <div class="sf-media">
            <img :src="heroUrl" alt="میز کار با لپ‌تاپ" draggable="false" />
            <span class="sf-media-gloss" aria-hidden="true" />
          </div>

          <div class="sf-tab sf-tab-top" aria-hidden="true" />

          <div class="sf-tab sf-tab-right">
            <button
              v-if="canNext"
              type="button"
              class="sf-next"
              :class="{ dragging }"
              :style="{ transform: `translate(${dx}px, -50%)` }"
              aria-label="مرحله بعد"
              @pointerdown="onDown"
              @pointermove="onMove"
              @pointerup="onUp"
              @pointercancel="onUp"
              @keydown="onKey"
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">
                <path d="M9 6l6 6-6 6" />
              </svg>
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style>
.sf-shell {
  --cream-top: #fbf6ea;
  --cream-mid: #f6eedd;
  --cream-low: #eee3cd;
  --ink: #1a2036;
  --gold: #e8b04b;
  --gold-2: #f7dfa3;
  --f: 22px;
  --tw: clamp(7rem, 20%, 12rem);
  --arrow-gap: 4.4rem;

  position: relative;
  min-height: 100vh;
  min-height: 100dvh;
  display: grid;
  place-items: center;
  padding: calc(var(--header-h) + clamp(0.9rem, 3vh, 2rem)) clamp(0.6rem, 3vw, 2rem) clamp(0.9rem, 3vh, 2rem);
  overflow: hidden;
  font-family: var(--font-fa, 'Vazirmatn'), Tahoma, sans-serif;
  color: #fff;
  background: #efe6d8 var(--bg) left bottom / cover no-repeat;
}
.sf-wrap {
  position: relative;
  z-index: 1;
  width: min(1120px, 100%);
}

.sf-frame {
  --pad: clamp(9px, 1.3vw, 16px);
  padding: var(--pad);
  border-radius: clamp(1.6rem, 3.4vw, 2.5rem);
  background: linear-gradient(180deg, var(--cream-top), var(--cream-mid) 55%, var(--cream-low));
  box-shadow:
    inset 0 2px 0 rgba(255, 255, 255, 0.95),
    inset 0 -8px 16px -8px rgba(184, 137, 63, 0.3),
    0 0 0 1px rgba(26, 32, 54, 0.1),
    0 40px 70px -26px rgba(16, 24, 52, 0.7),
    0 14px 26px -14px rgba(16, 24, 52, 0.5);
  animation: sf-in 0.8s cubic-bezier(0.2, 0.8, 0.2, 1) backwards;
}

.sf-stage {
  position: relative;
  isolation: isolate;
  overflow: hidden;
  direction: ltr;
  display: flex;
  align-items: stretch;
  height: clamp(28rem, calc(100dvh - var(--header-h) - 6rem), 42rem);
  border-radius: clamp(1.15rem, 2.6vw, 1.9rem);
  background:
    radial-gradient(60rem 30rem at 12% -10%, rgba(232, 176, 75, 0.2), transparent 60%),
    radial-gradient(40rem 30rem at 100% 110%, rgba(110, 140, 215, 0.28), transparent 60%),
    linear-gradient(155deg, #26356a 0%, #1a2548 52%, #121a38 100%);
  box-shadow: inset 0 3px 14px rgba(0, 0, 0, 0.5);
  touch-action: pan-y;
}
.sf-waves {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  z-index: -1;
}

.sf-text {
  flex: 1;
  min-width: 0;
  direction: rtl;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: flex-start;
  text-align: right;
  padding: 2.4rem 1.6rem 2rem 2.6rem;
}

.sf-media {
  position: relative;
  flex: 0 0 auto;
  width: calc(50% - var(--tw) / 2 - 16px - var(--arrow-gap));
  margin: 1.2rem var(--arrow-gap) 1.2rem 0;
  border-radius: clamp(1.1rem, 2.2vw, 1.7rem);
  overflow: hidden;
  background: #2b2622;
  box-shadow:
    0 0 0 1px rgba(255, 244, 224, 0.35),
    0 26px 40px -16px rgba(0, 0, 0, 0.65),
    0 8px 14px -6px rgba(0, 0, 0, 0.4);
}
.sf-media img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: 38% 62%;
  user-select: none;
}
.sf-media-gloss {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background:
    linear-gradient(135deg, rgba(255, 255, 255, 0.16), transparent 32%),
    linear-gradient(0deg, rgba(10, 12, 24, 0.3), transparent 38%);
}

.sf-tab {
  position: absolute;
  z-index: 3;
  background: var(--tc);
  pointer-events: none;
}
.sf-tab::before,
.sf-tab::after {
  content: '';
  position: absolute;
  width: var(--f);
  height: var(--f);
  pointer-events: none;
}

.sf-tab-top {
  --tc: var(--cream-top);
  top: -1px;
  left: 50%;
  translate: -50% 0;
  width: var(--tw);
  height: 2.9rem;
  border-radius: 0 0 1.7rem 1.7rem;
}
.sf-tab-top::before {
  top: 0;
  left: calc(var(--f) * -1 + 0.5px);
  background: radial-gradient(circle at 0 100%, transparent var(--f), var(--tc) calc(var(--f) + 0.6px));
}
.sf-tab-top::after {
  top: 0;
  right: calc(var(--f) * -1 + 0.5px);
  background: radial-gradient(circle at 100% 100%, transparent var(--f), var(--tc) calc(var(--f) + 0.6px));
}

.sf-tab-right {
  --tc: var(--cream-mid);
  right: -1px;
  top: 50%;
  translate: 0 -50%;
  width: 3.4rem;
  height: 5.6rem;
  border-radius: 1.9rem 0 0 1.9rem;
  pointer-events: auto;
}
.sf-tab-right::before {
  right: 0;
  top: calc(var(--f) * -1 + 0.5px);
  background: radial-gradient(circle at 0 0, transparent var(--f), var(--tc) calc(var(--f) + 0.6px));
}
.sf-tab-right::after {
  right: 0;
  bottom: calc(var(--f) * -1 + 0.5px);
  background: radial-gradient(circle at 0 100%, transparent var(--f), var(--tc) calc(var(--f) + 0.6px));
}

.sf-next {
  position: absolute;
  right: 0.4rem;
  top: 50%;
  width: 2.6rem;
  height: 2.6rem;
  padding: 0;
  display: grid;
  place-items: center;
  border: 0;
  border-radius: 50%;
  cursor: grab;
  color: var(--gold-2);
  background: linear-gradient(160deg, #2c355a, #141a30);
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.28),
    inset 0 -4px 8px rgba(0, 0, 0, 0.35),
    0 0 0 1px rgba(232, 176, 75, 0.45),
    0 10px 18px -8px rgba(20, 26, 48, 0.9);
  touch-action: none;
  user-select: none;
  -webkit-tap-highlight-color: transparent;
  transition: transform 0.45s cubic-bezier(0.2, 1.2, 0.3, 1), box-shadow 0.3s;
  animation: sf-nudge 2.6s ease-in-out 1.2s infinite;
}
.sf-next.dragging { cursor: grabbing; transition: none; animation: none; }
.sf-next:hover { box-shadow: inset 0 1px 0 rgba(255,255,255,.3), inset 0 -4px 8px rgba(0,0,0,.35), 0 0 0 1px rgba(232,176,75,.8), 0 12px 22px -8px rgba(20,26,48,.95); }
.sf-next:focus-visible { outline: 3px solid rgba(232, 176, 75, 0.7); outline-offset: 3px; }
.sf-next svg { width: 1.2rem; height: 1.2rem; }

@media (max-width: 899px) {
  .sf-shell { --arrow-gap: 3.5rem; background-position: 10% 100%; }
  .sf-stage {
    flex-direction: column;
    height: clamp(30rem, calc(100dvh - var(--header-h) - 4.5rem), 44rem);
  }
  .sf-media {
    order: 1;
    width: auto;
    flex: 0 0 40%;
    margin: 3.3rem var(--arrow-gap) 0 1rem;
  }
  .sf-text {
    order: 2;
    flex: 1;
    justify-content: center;
    padding: 1rem 3.7rem 1.2rem 1.2rem;
  }
  .sf-tab-top { height: 2.5rem; }
}
@media (max-width: 420px) {
  .sf-shell { --f: 18px; }
  .sf-tab-right { width: 3rem; height: 5rem; }
  .sf-next { width: 2.3rem; height: 2.3rem; right: 0.35rem; }
}

@keyframes sf-in { from { opacity: 0; transform: translateY(18px) scale(0.985); } }
@keyframes sf-nudge {
  0%, 70%, 100% { translate: 0 0; }
  80% { translate: -5px 0; }
  90% { translate: 0 0; }
}
@media (prefers-reduced-motion: reduce) {
  .sf-frame, .sf-next { animation: none; }
}
</style>
