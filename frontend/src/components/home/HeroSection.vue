<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import ShaderBackground from './ShaderBackground.vue'
import HeroContent from './HeroContent.vue'
import HeroSearch from './HeroSearch.vue'
import HeroCategories from './HeroCategories.vue'
import HeroScene from './HeroScene.vue'
import HeroWave from './HeroWave.vue'

const router = useRouter()
const selectedCategory = ref('')

function selectCategory(slug) {
  selectedCategory.value = selectedCategory.value === slug ? '' : slug
}

function goSearch({ query }) {
  router.push({
    name: 'home',
    query: {
      ...(query ? { q: query } : {}),
      ...(selectedCategory.value ? { category: selectedCategory.value } : {})
    }
  })
}
</script>

<template>
  <section class="hero">
    <ShaderBackground class="hero__shader" />
    <div class="hero__veil"></div>

    <div class="hero__inner">
      <div class="hero__text">
        <HeroContent />

        <HeroSearch v-model:category="selectedCategory" @submit="goSearch" />

        <HeroCategories :active="selectedCategory" @select="selectCategory" />
      </div>
    </div>

    <HeroScene class="hero__scene" />

    <HeroWave class="hero__wave" />
  </section>
</template>

<style scoped>
.hero {
  --text-w: min(42vw, 620px);
  position: relative;
  isolation: isolate;
  overflow: hidden;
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
  z-index: 2;
  display: flex;
  align-items: center;
  min-height: max(100vh, 720px);
  padding: calc(var(--header-h) + 40px) var(--page-gutter) calc(var(--wave-h) + 28px);
}

.hero__text {
  width: var(--text-w);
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

@media (max-width: 900px) {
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
    padding: calc(var(--header-h) + 22px) 20px 0;
  }

  .hero__scene {
    position: relative;
    inset: auto;
    z-index: 1;
    width: 128%;
    margin: -34px -14% 0 -14%;
    transform: none;
  }
}
</style>
