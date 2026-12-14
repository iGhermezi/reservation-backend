<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StepFrame from '../../components/business/steps/StepFrame.vue'

const TOTAL = 15
const route = useRoute()
const router = useRouter()

const step = computed(() => {
  const n = parseInt(route.params.step ?? '1', 10)
  return Number.isFinite(n) ? Math.min(Math.max(n, 1), TOTAL) : 1
})

const go = (n) => router.push({ name: 'business-steps', params: { step: n } })
const next = () => router.push({ name: 'business-category' })
const prev = () => step.value > 1 && go(step.value - 1)
</script>

<template>
  <StepFrame :step="step" :total="TOTAL" @next="next" @prev="prev">
    <Transition name="sp" mode="out-in">
      <div v-if="step === 1" key="s1" class="sp-block">
        <span class="sp-dash" aria-hidden="true" />
        <h1 class="sp-headline">
        <span class="sp-line sp-lead">با تکمیل مراحل</span>
        <span class="sp-line sp-gold">پنل کاربری و صفحه</span>
        <span class="sp-line sp-gold">شخصی‌سازی‌شده</span>
        <span class="sp-line sp-lead">بسازید</span>
        </h1>
      </div>

    </Transition>
  </StepFrame>
</template>

<style>
.sp-dash {
  display: block;
  width: 3rem;
  height: 3px;
  margin-bottom: 1.1rem;
  border-radius: 3px;
  background: linear-gradient(90deg, #f6d58a, #e8b04b);
  box-shadow: 0 0 12px rgba(232, 176, 75, 0.6);
}
.sp-headline {
  margin: 0;
  font-family: var(--font-fa, 'Vazirmatn'), Tahoma, sans-serif;
  font-size: clamp(2rem, 8vw, 2.6rem);
  line-height: 1.35;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}
.sp-line { display: block; }

.sp-lead {
  font-size: 0.5em;
  font-weight: 500;
  line-height: 1.9;
  letter-spacing: 0;
  color: rgba(255, 247, 230, 0.86);
}
.sp-lead:first-child { margin-bottom: 0.1em; }
.sp-lead:last-child { margin-top: 0.15em; }

.sp-gold {
  font-weight: 800;
  background: linear-gradient(180deg, #fff6dc 0%, #f6d58a 42%, #e0a43f 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  -webkit-text-fill-color: transparent;
  filter: drop-shadow(0 2px 0 #8f6419) drop-shadow(0 10px 16px rgba(0, 0, 0, 0.38));
}

@media (min-width: 900px) {
  .sp-headline { font-size: clamp(2.3rem, 4vw, 3.6rem); }
}

.sp-enter-active, .sp-leave-active { transition: opacity 0.35s ease, translate 0.45s cubic-bezier(0.2, 0.8, 0.2, 1); }
.sp-enter-from { opacity: 0; translate: -26px 0; }
.sp-leave-to { opacity: 0; translate: 26px 0; }
@media (prefers-reduced-motion: reduce) {
  .sp-enter-active, .sp-leave-active { transition: none; }
}
</style>
