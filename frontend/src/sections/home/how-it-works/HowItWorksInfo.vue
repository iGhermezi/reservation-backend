<script setup>
import IconChevronLeft from '../../../components/icons/IconChevronLeft.vue'
import HowItWorksControls from './HowItWorksControls.vue'
import { formatNumber } from '../../../utils/formatters'

defineProps({
  slides: {
    type: Array,
    required: true
  },
  active: {
    type: Number,
    required: true
  },
  autoplay: {
    type: Boolean,
    default: true
  },
  paused: {
    type: Boolean,
    default: false
  },
  interval: {
    type: Number,
    default: 5200
  }
})

defineEmits(['select', 'next', 'advance'])
</script>

<template>
  <div class="info">
    <p class="info__eyebrow">چطور کار می‌کند؟</p>
    <h2 class="info__title">رزرو، ساده‌تر از همیشه</h2>

    <Transition name="steps" mode="out-in">
      <ol :key="active" class="info__list">
        <li
          v-for="(step, index) in slides[active].steps"
          :key="step"
          class="info__item"
          :style="{ '--i': index }"
        >
          <span class="info__num">{{ formatNumber(index + 1) }}</span>
          <span class="info__text">{{ step }}</span>
          <IconChevronLeft class="info__arrow" />
        </li>
      </ol>
    </Transition>

    <div class="info__controls">
      <HowItWorksControls
        :slides="slides"
        :active="active"
        :autoplay="autoplay"
        :paused="paused"
        :interval="interval"
        @select="$emit('select', $event)"
        @next="$emit('next')"
        @advance="$emit('advance')"
      />
    </div>
  </div>
</template>

<style scoped>
.info {
  display: flex;
  flex-direction: column;
  min-width: 0;
  justify-content: center;
  padding: 56px 48px 40px 72px;
  color: var(--text-dark);
}

.info__eyebrow {
  font-size: 13px;
  font-weight: 500;
  color: #8a6a35;
}

.info__title {
  margin-top: 6px;
  font-size: clamp(24px, 2.4vw, 32px);
  font-weight: 800;
  line-height: 1.5;
  color: #151b36;
}

.info__list {
  display: flex;
  flex-direction: column;
  gap: 0;
  margin-top: 22px;
}

.info__item {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px 4px;
  border-bottom: 1px solid rgba(21, 27, 54, 0.09);
  font-size: 15px;
  color: #2a3150;
  animation: info-rise 0.6s cubic-bezier(0.2, 0.8, 0.2, 1) both;
  animation-delay: calc(var(--i) * 90ms);
  transition: transform 0.25s ease, background 0.25s ease;
}

.info__item:hover {
  transform: translateX(-4px);
}

.info__num {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  font-size: 13px;
  font-weight: 700;
  color: var(--panel);
  background: color-mix(in srgb, var(--panel) 16%, #fff);
  transition: color 1s ease, background 1s ease;
}

.info__arrow {
  margin-inline-start: auto;
  font-size: 20px;
  color: #a2a6b8;
}

.info__controls {
  margin-top: auto;
  padding-top: 32px;
}

.steps-leave-active {
  transition: opacity 0.25s ease;
}

.steps-leave-to {
  opacity: 0;
}

@keyframes info-rise {
  from {
    opacity: 0;
    transform: translateY(14px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (max-width: 900px) {
  .info {
    padding: 36px 22px 32px;
  }
}
</style>