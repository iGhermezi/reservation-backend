<script setup>
import sceneImage from '../../../assets/images/hero-scene.png'
import HeroNeonLines from './HeroNeonLines.vue'
</script>

<template>
  <div class="scene">
    <div class="scene__frame">
      <img
        class="scene__image"
        :src="sceneImage"
        width="1347"
        height="1167"
        alt="نمای سه‌بعدی از اقامت، کالا، خودرو، زیبایی، سلامت و خدمات"
        decoding="async"
      />

      <HeroNeonLines />
    </div>
  </div>
</template>

<style scoped>
.scene {
  pointer-events: none;
}

.scene__frame {
  position: relative;
  aspect-ratio: 1347 / 1167;
  -webkit-mask-image:
    linear-gradient(to left, transparent 0, #000 9%),
    linear-gradient(to bottom, transparent 0, #000 7%),
    linear-gradient(to top, transparent 0, #000 12%);
  -webkit-mask-composite: source-in;
  mask-image:
    linear-gradient(to left, transparent 0, #000 9%),
    linear-gradient(to bottom, transparent 0, #000 7%),
    linear-gradient(to top, transparent 0, #000 12%);
  mask-composite: intersect;
  animation: scene-float 9s ease-in-out infinite;
}

@keyframes scene-float {
  0%,
  100% {
    transform: translateY(0);
  }

  50% {
    transform: translateY(-10px);
  }
}

@media (prefers-reduced-motion: reduce) {
  .scene__frame {
    animation: none;
  }
}

.scene__image {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
</style>
