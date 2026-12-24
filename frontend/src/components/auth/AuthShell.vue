<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import { useGlassHeadline, fallbackBackground } from '../../composables/useGlassHeadline'

const props = defineProps({
  title: { type: String, default: 'Welcome' },
})

const words = computed(() => props.title.trim().split(/\s+/).filter(Boolean))
const fallback = fallbackBackground()

const rootRef = ref(null)
const canvasRef = ref(null)
const titleRef = ref(null)
const { glass, onPointerMove, rebuild } = useGlassHeadline({ rootRef, canvasRef, titleRef })

watch(() => props.title, () => nextTick(rebuild))
</script>

<template>
  <div
    ref="rootRef"
    class="auth-shell"
    dir="rtl"
    :data-glass="glass ? 'true' : 'false'"
    @pointermove="onPointerMove"
  >
    <div class="auth-fallback" :style="{ background: fallback }" aria-hidden="true" />
    <canvas ref="canvasRef" class="auth-canvas" aria-hidden="true" />

    <main class="auth-side">
      <div ref="titleRef" class="auth-glass-title" dir="ltr" aria-hidden="true">
        <template v-for="(w, i) in words" :key="i">
          <span class="ghr-word">{{ w }}</span>
          <template v-if="i < words.length - 1">{{ ' ' }}</template>
        </template>
      </div>
      <div class="auth-card">
        <slot />
      </div>
    </main>
  </div>
</template>

<style>
.auth-shell {
  --ink: #1a2036;
  --gold: #e8b04b;
  font-family: var(--font-fa, 'Vazirmatn'), Tahoma, sans-serif;
  position: relative;
  overflow: hidden;
  box-sizing: border-box;
  min-height: 100vh;
  min-height: 100dvh;
  display: flex;
  justify-content: center;
  padding: clamp(1.5rem, 7vh, 4.5rem) 1.25rem 2rem;
  background: #0d1220;
  color: #fff;
}
.auth-fallback,
.auth-canvas {
  position: absolute;
  inset: 0;
}
.auth-canvas {
  display: block;
  width: 100%;
  height: 100%;
  max-width: none;
  opacity: 0;
  transition: opacity 700ms cubic-bezier(0.23, 1, 0.32, 1);
}
.auth-shell[data-glass='true'] .auth-canvas { opacity: 1; }

.auth-side {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 26rem;
  display: flex;
  flex-direction: column;
  animation: auth-fade 0.7s ease backwards;
}

.auth-glass-title {
  margin: 0 0 clamp(1rem, 3.5vh, 2rem);
  font-family: 'Playfair Display', Georgia, 'Times New Roman', serif;
  font-size: clamp(3.25rem, calc(9vw + 1rem), 6.5rem);
  font-weight: 800;
  white-space: nowrap;
  line-height: 1.05;
  letter-spacing: -0.025em;
  text-align: center;
  color: #fff;
  user-select: none;
  transition: color 900ms cubic-bezier(0.23, 1, 0.32, 1);
}
.auth-shell[data-glass='true'] .auth-glass-title { color: transparent; }

.auth-card {
  position: relative;
  animation: auth-in 0.7s cubic-bezier(0.2, 0.8, 0.2, 1) backwards;
  padding: 1.75rem 1.4rem 1.6rem;
  border-radius: 1.6rem;
  background:
    linear-gradient(160deg, rgba(255, 244, 224, 0.16), rgba(255, 244, 224, 0.03) 60%),
    rgba(22, 28, 50, 0.38);
  backdrop-filter: blur(22px) saturate(1.2);
  -webkit-backdrop-filter: blur(22px) saturate(1.2);
  border: 1px solid rgba(255, 236, 200, 0.2);
  box-shadow:
    inset 0 1px 0 rgba(255, 240, 210, 0.35),
    0 24px 60px -24px rgba(4, 8, 20, 0.7);
}

.auth-head { text-align: center; margin-bottom: 1.25rem; }
.auth-title { font-size: 1.3rem; font-weight: 700; margin: 0 0 0.3rem; }
.auth-sub { font-size: 0.82rem; color: rgba(255, 255, 255, 0.7); margin: 0; }

.auth-form { display: flex; flex-direction: column; gap: 0.8rem; }
.auth-field { position: relative; display: flex; align-items: center; }
.auth-field svg {
  position: absolute; right: 1rem; top: 50%; transform: translateY(-50%);
  width: 1.1rem; height: 1.1rem; color: rgba(255, 255, 255, 0.55);
  transition: color 0.3s; pointer-events: none;
}
.auth-field:focus-within svg { color: #f3cf86; }
.auth-input {
  width: 100%; height: 3rem; box-sizing: border-box;
  padding: 0 2.9rem 0 1rem;
  border-radius: 0.85rem; border: 1px solid rgba(255, 255, 255, 0.16);
  background: rgba(10, 14, 30, 0.4); color: #fff;
  font: inherit; font-size: 0.9rem; outline: none;
  transition: background 0.3s, border-color 0.3s, box-shadow 0.3s;
}
.auth-input::placeholder { color: rgba(255, 255, 255, 0.5); }
.auth-input:focus {
  background: rgba(10, 14, 30, 0.55);
  border-color: rgba(232, 176, 75, 0.7);
  box-shadow: 0 0 0 3px rgba(232, 176, 75, 0.15);
}
.auth-input.ltr { direction: ltr; text-align: right; letter-spacing: 0.04em; }
.auth-input.ltr::placeholder { letter-spacing: 0; direction: rtl; }

.auth-btn {
  width: 100%; height: 3rem; margin-top: 0.4rem;
  border: 0; border-radius: 0.85rem; cursor: pointer;
  background: linear-gradient(#f7dfa3, var(--gold)); color: var(--ink);
  font: inherit; font-size: 0.92rem; font-weight: 700;
  display: flex; align-items: center; justify-content: center; gap: 0.4rem;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.6), 0 10px 24px -12px rgba(184, 137, 63, 0.8);
  transition: transform 0.2s, box-shadow 0.3s, filter 0.3s;
}
.auth-btn:hover:not(:disabled) { filter: brightness(1.04); box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.6), 0 14px 28px -12px rgba(184, 137, 63, 0.9); }
.auth-btn:active:not(:disabled) { transform: translateY(1px); }
.auth-btn:disabled { cursor: wait; opacity: 0.85; }
.auth-spinner {
  width: 1.1rem; height: 1.1rem; border-radius: 50%;
  border: 2px solid rgba(26, 32, 54, 0.75); border-top-color: transparent;
  animation: auth-spin 0.7s linear infinite;
}

.auth-divider {
  display: flex; align-items: center; gap: 0.75rem;
  margin: 1.25rem 0 1rem; font-size: 0.75rem; color: rgba(255, 255, 255, 0.55);
}
.auth-divider::before, .auth-divider::after {
  content: ''; flex: 1; border-top: 1px solid rgba(255, 255, 255, 0.18);
}
.auth-hint { text-align: center; font-size: 0.8rem; color: rgba(255, 255, 255, 0.65); margin: 0; }
.auth-hint a, .auth-hint button {
  color: #f3cf86; background: none; border: 0; padding: 0;
  font: inherit; cursor: pointer; text-decoration: none; font-weight: 700;
}
.auth-hint a:hover, .auth-hint button:hover { text-decoration: underline; }
.auth-error {
  margin: 0; font-size: 0.78rem; color: #ffd0d0;
  background: rgba(255, 80, 80, 0.18); border-radius: 0.6rem; padding: 0.5rem 0.75rem;
}

@media (min-width: 900px) {
  .auth-shell {
    display: block;
    padding: 0;
    background: #f6f0e7;
    color: var(--ink);
  }
  .auth-fallback {
    right: auto;
    width: 44%;
    border-radius: 0 46% 40% 0 / 0 34% 42% 0;
  }
  .auth-side {
    box-sizing: border-box;
    width: 50%;
    max-width: none;
    margin-left: 50%;
    min-height: 100vh;
    min-height: 100dvh;
    padding: clamp(2rem, 7vh, 4.5rem) clamp(2rem, 4vw, 4rem) 3rem;
    justify-content: flex-start;
    align-items: center;
  }
  .auth-glass-title {
    color: var(--ink);
    font-size: clamp(5rem, 9.4vw, 9.5rem);
    margin-bottom: clamp(0.4rem, 1.6vh, 1.1rem);
    padding-block: 0.04em;
  }
  .auth-card {
    width: 100%;
    max-width: 23rem;
    padding: 0;
    border: 0;
    border-radius: 0;
    background: none;
    box-shadow: none;
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
  .auth-title { color: var(--ink); }
  .auth-sub { color: rgba(26, 32, 54, 0.62); font-size: 0.86rem; }

  .auth-field::after {
    content: '';
    position: absolute;
    inset: 1px 1px 52% 1px;
    border-radius: 0.95rem 0.95rem 1.4rem 1.4rem / 0.95rem 0.95rem 0.7rem 0.7rem;
    background: linear-gradient(180deg, rgba(255, 255, 255, 0.85), rgba(255, 255, 255, 0.05));
    pointer-events: none;
    opacity: 0.8;
    transition: opacity 0.3s;
  }
  .auth-field::before {
    content: '';
    position: absolute;
    inset: 6px 10px -8px;
    border-radius: 1.2rem;
    background: radial-gradient(70% 100% at 50% 100%, rgba(232, 176, 75, 0.45), transparent 75%);
    filter: blur(10px);
    opacity: 0;
    transition: opacity 0.4s;
    pointer-events: none;
  }
  .auth-field:focus-within::before { opacity: 1; }
  .auth-field:focus-within::after { opacity: 1; }

  .auth-input {
    height: 3.2rem;
    color: var(--ink);
    border-radius: 1rem;
    border: 1px solid rgba(255, 255, 255, 0.9);
    background:
      linear-gradient(180deg, rgba(255, 255, 255, 0.6), rgba(255, 248, 236, 0.28)),
      rgba(255, 255, 255, 0.18);
    backdrop-filter: blur(18px) saturate(1.7);
    -webkit-backdrop-filter: blur(18px) saturate(1.7);
    box-shadow:
      inset 0 1px 0 #fff,
      inset 0 -12px 18px -14px rgba(201, 154, 85, 0.5),
      inset 0 0 0 1px rgba(201, 154, 85, 0.14),
      0 14px 26px -18px rgba(70, 48, 16, 0.45);
    position: relative;
    z-index: 1;
  }
  .auth-field svg { z-index: 2; }
  .auth-input::placeholder { color: rgba(26, 32, 54, 0.4); }
  .auth-input:focus {
    background:
      linear-gradient(180deg, rgba(255, 255, 255, 0.85), rgba(255, 248, 236, 0.5)),
      rgba(255, 255, 255, 0.3);
    border-color: rgba(232, 176, 75, 0.85);
    box-shadow:
      inset 0 1px 0 #fff,
      inset 0 -12px 18px -14px rgba(201, 154, 85, 0.55),
      0 0 0 4px rgba(232, 176, 75, 0.18),
      0 16px 28px -16px rgba(184, 137, 63, 0.55);
  }
  .auth-field svg { color: rgba(26, 32, 54, 0.4); }
  .auth-field:focus-within svg { color: #b8893f; }

  .auth-btn {
    position: relative;
    height: 3.2rem;
    border-radius: 1rem;
    overflow: hidden;
    background: linear-gradient(180deg, #fbe7b0 0%, #f0c46a 48%, #dfa23e 100%);
    box-shadow:
      inset 0 1px 0 rgba(255, 255, 255, 0.85),
      inset 0 -8px 14px -8px rgba(160, 105, 25, 0.5),
      0 0 0 1px rgba(184, 137, 63, 0.35),
      0 16px 28px -14px rgba(184, 137, 63, 0.9);
    isolation: isolate;
  }
  .auth-btn::before {
    content: '';
    position: absolute;
    inset: 1px 1px 50% 1px;
    border-radius: 0.95rem 0.95rem 1.2rem 1.2rem / 0.95rem 0.95rem 0.6rem 0.6rem;
    background: linear-gradient(180deg, rgba(255, 255, 255, 0.6), rgba(255, 255, 255, 0));
    pointer-events: none;
    z-index: -1;
  }
  .auth-btn::after {
    content: '';
    position: absolute;
    inset: 0;
    background: linear-gradient(105deg, transparent 35%, rgba(255, 255, 255, 0.7) 50%, transparent 65%);
    transform: translateX(-130%);
    pointer-events: none;
    z-index: -1;
  }
  .auth-btn:hover:not(:disabled)::after { transform: translateX(130%); transition: transform 0.8s ease; }

  .auth-divider { color: rgba(26, 32, 54, 0.45); }
  .auth-divider::before, .auth-divider::after { border-top-color: rgba(184, 137, 63, 0.22); }
  .auth-hint { color: rgba(26, 32, 54, 0.6); }
  .auth-hint a, .auth-hint button { color: #a87420; }
  .auth-error { color: #9b2c2c; background: rgba(220, 60, 60, 0.08); }
}

@keyframes auth-fade { from { opacity: 0; } }
@keyframes auth-in {
  from { transform: translateY(18px); opacity: 0; }
}
@keyframes auth-spin { to { transform: rotate(360deg); } }

@media (prefers-reduced-motion: reduce) {
  .auth-side, .auth-card { animation: none; }
  .auth-canvas, .auth-glass-title { transition: none; }
}
</style>
