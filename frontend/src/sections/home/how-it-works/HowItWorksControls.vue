<script setup>
import IconArrow from '../../../components/icons/IconArrow.vue'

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
  <div class="controls">
    <div class="pill" role="tablist" aria-label="مراحل رزرو">
      <button
        v-for="(slide, index) in slides"
        :key="slide.id"
        class="tab"
        :class="{ 'tab--active': index === active }"
        type="button"
        role="tab"
        :aria-selected="index === active"
        :aria-label="slide.label"
        @click="$emit('select', index)"
      >
        <img class="tab__img" :src="slide.image" alt="" draggable="false" />
      </button>

      <span class="pill__divider" aria-hidden="true"></span>

      <button class="next" type="button" aria-label="مرحله‌ی بعد" @click="$emit('next')">
        <IconArrow />
      </button>
    </div>

    <div v-if="autoplay" class="progress" aria-hidden="true">
      <span
        :key="active"
        class="progress__bar"
        :class="{ 'progress__bar--paused': paused }"
        :style="{ animationDuration: interval + 'ms' }"
        @animationend="$emit('advance')"
      ></span>
    </div>
  </div>
</template>

<style scoped>
.pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px;
  border-radius: var(--radius-pill);
  background: #fff;
  box-shadow:
    0 18px 40px -14px rgba(40, 30, 10, 0.28),
    0 0 0 1px rgba(21, 27, 54, 0.05);
}

.tab {
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border-radius: 50%;
  transition: background 0.3s ease;
}

.tab__img {
  width: 30px;
  height: 30px;
  object-fit: contain;
  filter: saturate(0.55) opacity(0.7);
  transition: filter 0.3s ease, transform 0.3s ease;
}

.tab:hover .tab__img,
.tab--active .tab__img {
  filter: none;
  transform: scale(1.14);
}

.tab--active {
  background: color-mix(in srgb, var(--panel) 14%, #fff);
}

.pill__divider {
  width: 1px;
  height: 24px;
  margin-inline: 4px;
  background: rgba(21, 27, 54, 0.1);
}

.next {
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border-radius: 50%;
  font-size: 22px;
  color: #fff;
  background: linear-gradient(160deg, #2a3150, #12172e);
  transition: transform 0.25s ease;
}

.next:hover {
  transform: translateX(-3px);
}

.progress {
  width: 100%;
  max-width: 260px;
  height: 3px;
  margin-top: 16px;
  overflow: hidden;
  border-radius: 3px;
  background: rgba(21, 27, 54, 0.08);
}

.progress__bar {
  display: block;
  height: 100%;
  background: var(--panel);
  transform: scaleX(0);
  transform-origin: right;
  animation: progress-fill linear forwards;
}

.progress__bar--paused {
  animation-play-state: paused;
}

@keyframes progress-fill {
  to {
    transform: scaleX(1);
  }
}
</style>