<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import HeroShaderBackground from './HeroShaderBackground.vue'
import HeroContent from './HeroContent.vue'
import HeroSearch from './HeroSearch.vue'
import HeroCategories from './HeroCategories.vue'
import HeroScene from './HeroScene.vue'
import HeroWave from './HeroWave.vue'
import IconChevron from '../../../components/icons/IconChevron.vue'
import { useCategorySelection } from '../../../composables/useCategorySelection'

const router = useRouter()
const { selectedCategory, toggleCategory } = useCategorySelection()
const root = ref(null)

function goSearch({ query }) {
  router.push({
    name: 'home',
    query: {
      ...(query ? { q: query } : {}),
      ...(selectedCategory.value ? { category: selectedCategory.value } : {})
    }
  })
}

function scrollDown() {
  if (!root.value) return
  window.scrollTo({ top: root.value.offsetHeight - 24, behavior: 'smooth' })
}
</script>

<template>
  <section ref="root" class="hero">
    <HeroShaderBackground class="hero__shader" />
    <div class="hero__veil"></div>

    <div class="hero__inner">
      <div class="hero__text">
        <HeroContent />

        <HeroSearch @submit="goSearch" />

        <HeroCategories :active="selectedCategory" @select="toggleCategory" />
      </div>
    </div>

    <HeroScene class="hero__scene" />

    <HeroWave class="hero__wave" />

    <!-- tablet + phone only -->
    <button class="hero__scroll" type="button" aria-label="رفتن به پایین صفحه" @click="scrollDown">
      <span class="hero__mouse" aria-hidden="true"><i></i></span>
      <span>اسکرول کنید</span>
      <IconChevron class="hero__scroll-icon" />
    </button>
  </section>
</template>

<style scoped>
.hero {
  --text-w: min(42vw, 620px);
  position: relative;
  z-index: 2;
  isolation: isolate;
  overflow-x: clip;
  min-height: max(100vh, 720px);
  background: var(--bg-deep);
}

.hero__shader {
  position: absolute;
  inset: 0;
  z-index: -2;
}

.hero__veil {
  position: absolute;
  inset: 0;
  z-index: -1;
  background:
    radial-gradient(ellipse 60% 70% at 22% 55%, rgba(40, 90, 220, 0.16), transparent 70%),
    linear-gradient(to left, rgba(4, 10, 31, 0.55) 0%, rgba(4, 10, 31, 0) 55%),
    linear-gradient(to top, rgba(4, 10, 31, 0.75) 0%, rgba(4, 10, 31, 0) 28%);
}

.hero__inner {
  position: relative;
  z-index: 4;
  display: flex;
  align-items: center;
  min-height: max(100vh, 720px);
  padding: calc(var(--header-h) + 40px) var(--page-gutter) calc(var(--wave-h) + 28px);
}

.hero__text {
  width: var(--text-w);
}

/* the text blocks rise one after another when the page opens */
.hero__text > * {
  animation: hero-rise 0.9s cubic-bezier(0.2, 0.8, 0.2, 1) backwards;
}

.hero__text > :nth-child(2) {
  animation-delay: 0.12s;
}

.hero__text > :nth-child(3) {
  animation-delay: 0.24s;
}

.hero__scene {
  position: absolute;
  inset-inline-end: 0;
  top: calc(50% + 14px);
  z-index: 1;
  width: min(
    calc(100vw - var(--text-w) - var(--page-gutter) - 24px),
    calc((100vh - var(--header-h) + 20px) * 1.154),
    1250px
  );
  transform: translateY(-50%);
}

.hero__wave {
  position: absolute;
  inset-inline: 0;
  bottom: -1px;
  z-index: 3;
}

.hero__scroll {
  display: none;
}

@keyframes hero-rise {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
}

@keyframes hero-wheel {
  0% {
    opacity: 0;
    transform: translateY(0);
  }

  30% {
    opacity: 1;
  }

  100% {
    opacity: 0;
    transform: translateY(9px);
  }
}

/* ---------- tablet + phone: text first, the 3D scene below it ---------- */
@media (max-width: 1023px) {
  .hero {
    --text-w: 100%;
    min-height: 0;
  }

  .hero__veil {
    background:
      radial-gradient(ellipse 90% 40% at 70% 78%, rgba(40, 90, 220, 0.2), transparent 70%),
      linear-gradient(to bottom, rgba(4, 10, 31, 0.45), rgba(4, 10, 31, 0) 40%);
  }

  .hero__inner {
    min-height: 0;
    align-items: flex-start;
    justify-content: center;
    padding: calc(var(--header-h) + 26px) var(--page-gutter) 0;
  }

  .hero__text {
    width: min(100%, 680px);
  }

  .hero__scene {
    position: relative;
    inset: auto;
    z-index: 1;
    width: min(100%, 800px);
    margin: -22px auto 0;
    transform: none;
  }

  .hero__scroll {
    position: absolute;
    inset-inline-end: var(--page-gutter);
    bottom: calc(var(--wave-h) + 6px);
    z-index: 5;
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 9px 16px 9px 14px;
    border-radius: var(--radius-pill);
    border: 1px solid var(--line);
    font-size: 13px;
    color: var(--text-main);
    background: rgba(8, 18, 46, 0.55);
    backdrop-filter: blur(10px);
    box-shadow: 0 10px 24px rgba(0, 4, 20, 0.35);
  }

  .hero__mouse {
    position: relative;
    width: 16px;
    height: 24px;
    border-radius: 10px;
    border: 1.5px solid var(--gold-soft);
  }

  .hero__mouse i {
    position: absolute;
    top: 4px;
    left: 50%;
    width: 3px;
    height: 5px;
    margin-left: -1.5px;
    border-radius: 3px;
    background: var(--gold);
    animation: hero-wheel 1.8s ease-in-out infinite;
  }

  .hero__scroll-icon {
    font-size: 15px;
    color: var(--gold-soft);
  }
}

/* ---------- phone: the scene is allowed to bleed past the edges ---------- */
@media (max-width: 600px) {
  .hero__inner {
    padding-top: calc(var(--header-h) + 14px);
  }

  .hero__scene {
    width: 128%;
    margin: -34px -14% 0;
  }

  .hero__scroll {
    gap: 8px;
    padding: 7px 12px 7px 10px;
    font-size: 12px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .hero__text > *,
  .hero__mouse i {
    animation: none;
  }
}
</style>
