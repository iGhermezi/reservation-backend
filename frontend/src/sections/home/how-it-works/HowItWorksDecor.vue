<script setup>
defineProps({
  slides: {
    type: Array,
    required: true
  },
  active: {
    type: Number,
    required: true
  }
})
</script>

<template>
  <div class="decor" aria-hidden="true">
    <div
      v-for="(slide, index) in slides"
      :key="slide.id"
      class="orbit"
      :class="index === active ? 'is-active' : 'is-away'"
      :style="{ '--i': index }"
    >
      <div
        v-for="item in slide.decor"
        :key="item.src"
        class="deco"
        :style="{
          '--x': item.x + '%',
          '--y': item.y + '%',
          '--w': item.w + '%',
          '--r': item.r + 'deg',
          '--d': item.d + 's'
        }"
      >
        <img
          class="deco__img"
          :src="item.src"
          alt=""
          draggable="false"
          :style="{ animationDuration: item.bob + 's' }"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.decor {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

/* same circle as the main objects; pieces far from the centre travel farther */
.orbit {
  position: absolute;
  inset: 0;
  transform-origin: 50% 50%;
  transform: rotate(calc((var(--i) - var(--turn)) * var(--step)));
  transition: transform 1.7s cubic-bezier(0.62, 0.02, 0.22, 1);
}

.deco {
  position: absolute;
  left: var(--x);
  top: var(--y);
  width: var(--w);
  min-width: 56px;
  opacity: 0;
  filter: blur(12px);
  /* upright again, with a small stagger so every piece swings a bit on its own */
  transform: rotate(calc((var(--turn) - var(--i)) * var(--step) + var(--r)));
  transition:
    transform 1.7s cubic-bezier(0.62, 0.02, 0.22, 1) calc(var(--d) + 0.05s),
    opacity 0.9s ease,
    filter 0.9s ease;
}

.is-active .deco {
  opacity: 1;
  filter: blur(0);
  transition:
    transform 1.7s cubic-bezier(0.62, 0.02, 0.22, 1) calc(var(--d) + 0.05s),
    opacity 0.6s ease calc(0.3s + var(--d)),
    filter 0.7s ease calc(0.25s + var(--d));
}

.deco__img {
  display: block;
  width: 100%;
  height: auto;
  filter: drop-shadow(0 20px 16px rgba(20, 25, 60, 0.3));
}

.is-active .deco__img {
  animation: deco-bob ease-in-out 1.8s infinite;
}

@keyframes deco-bob {
  0%,
  100% {
    transform: translateY(0) rotate(0deg);
  }

  50% {
    transform: translateY(-13px) rotate(3deg);
  }
}

@media (max-width: 1023px) {
  .deco {
    width: calc(var(--w) * 1.15);
    min-width: 44px;
  }
}

/* phone: the floating bits shrink together with the art */
@media (max-width: 600px) {
  .deco {
    width: var(--w);
    min-width: 24px;
  }

  .deco__img {
    filter: drop-shadow(0 8px 8px rgba(20, 25, 60, 0.3));
  }

  @keyframes deco-bob {
    0%,
    100% {
      transform: translateY(0) rotate(0deg);
    }

    50% {
      transform: translateY(-6px) rotate(3deg);
    }
  }
}
</style>