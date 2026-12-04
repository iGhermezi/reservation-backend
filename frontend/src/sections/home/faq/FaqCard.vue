<script setup>
import { formatNumber } from '../../../utils/formatters'

defineProps({
  item: {
    type: Object,
    required: true
  },
  decorative: {
    type: Boolean,
    default: false
  }
})

const dots = [
  { duration: 4.2, delay: 0, size: 5 },
  { duration: 3.55, delay: -0.9, size: 4 },
  { duration: 4.85, delay: -1.8, size: 6 },
  { duration: 3.9, delay: -2.6, size: 4.5 },
  { duration: 5.1, delay: -3.4, size: 5.5 },
  { duration: 3.7, delay: -1.35, size: 4 },
  { duration: 4.45, delay: -2.15, size: 5 }
]
</script>

<template>
  <article
    class="orbit-card"
    :tabindex="decorative ? undefined : 0"
    :aria-hidden="decorative || undefined"
    :style="{ '--orbit-color': item.color }"
  >
    <span
      v-for="(dot, index) in dots"
      :key="index"
      class="orbit-card__dot"
      aria-hidden="true"
      :style="{
        width: dot.size + 'px',
        height: dot.size + 'px',
        animationDuration: dot.duration + 's',
        animationDelay: dot.delay + 's'
      }"
    ></span>

    <span class="orbit-card__badge">{{ formatNumber(item.number) }}</span>
    <h3 class="orbit-card__question">{{ item.question }}</h3>
    <p class="orbit-card__answer">{{ item.answer }}</p>
  </article>
</template>

<style scoped>
.orbit-card {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: center;
  flex-shrink: 0;
  gap: 8px;
  width: 20rem;
  height: 11rem;
  padding: 18px 22px;
  direction: rtl;
  text-align: start;
  border-radius: 16px;
  border: 1px solid rgba(169, 196, 255, 0.16);
  background: linear-gradient(160deg, rgba(15, 29, 70, 0.92), rgba(7, 15, 40, 0.96));
  outline: none;
  transition: border-color 0.45s ease, box-shadow 0.45s ease;
}

.orbit-card:hover,
.orbit-card:focus-visible {
  border-color: color-mix(in srgb, var(--orbit-color) 60%, rgba(169, 196, 255, 0.16));
  box-shadow:
    0 22px 44px -22px color-mix(in srgb, var(--orbit-color) 55%, transparent),
    inset 0 0 0 1px color-mix(in srgb, var(--orbit-color) 16%, transparent);
}

.orbit-card__dot {
  position: absolute;
  top: 0;
  left: 0;
  z-index: 2;
  border-radius: 50%;
  background: var(--orbit-color);
  box-shadow: 0 0 10px 2px color-mix(in srgb, var(--orbit-color) 70%, transparent);
  offset-path: inset(0 round 16px);
  offset-rotate: 0deg;
  offset-anchor: 50% 50%;
  opacity: 0;
  pointer-events: none;
  animation: orbit-card-travel linear infinite paused;
  transition: opacity 0.35s ease;
}

.orbit-card:hover .orbit-card__dot,
.orbit-card:focus-visible .orbit-card__dot {
  opacity: 1;
  animation-play-state: running;
}

.orbit-card__badge {
  align-self: flex-start;
  padding: 1px 10px;
  border-radius: var(--radius-pill);
  font-size: 12px;
  font-weight: 700;
  color: var(--orbit-color);
  background: color-mix(in srgb, var(--orbit-color) 14%, transparent);
}

.orbit-card__question {
  display: -webkit-box;
  overflow: hidden;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  font-size: 15.5px;
  font-weight: 700;
  line-height: 1.7;
  color: #f6ecd8;
}

.orbit-card__answer {
  display: -webkit-box;
  overflow: hidden;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  font-size: 13px;
  line-height: 1.75;
  color: var(--text-muted);
}

/* phone: slightly smaller cards so the next one always peeks in */
@media (max-width: 600px) {
  .orbit-card {
    width: 17.5rem;
    height: 10.5rem;
    padding: 16px 18px;
  }

  .orbit-card__question {
    font-size: 14.5px;
  }

  .orbit-card__answer {
    font-size: 12.5px;
  }
}

@keyframes orbit-card-travel {
  to {
    offset-distance: 100%;
  }
}

@supports not (offset-path: inset(0 round 16px)) {
  .orbit-card__dot {
    display: none;
  }
}
</style>