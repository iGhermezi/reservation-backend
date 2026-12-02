<script setup>
import { computed } from 'vue'
import ShowcaseDecor from './ShowcaseDecor.vue'

const props = defineProps({
  slides: {
    type: Array,
    required: true
  },
  // ever-growing counter: every change is one more counter-clockwise step
  turn: {
    type: Number,
    required: true
  }
})

const count = computed(() => props.slides.length)
const active = computed(() => ((props.turn % count.value) + count.value) % count.value)

function stateOf(index) {
  return index === active.value ? 'is-active' : 'is-away'
}
</script>

<template>
  <div class="art" :style="{ '--turn': turn, '--step': 360 / count + 'deg' }">
    <!-- the organic panel, glued to the right wall -->
    <div class="art__shadow">
      <div class="art__panel" :style="{ clipPath: slides[active].shape }"></div>
    </div>

    <Transition name="title" mode="out-in">
      <h3 :key="active" class="art__title">
        <span v-for="line in slides[active].titleLines" :key="line" class="art__line">
          {{ line }}
        </span>
      </h3>
    </Transition>

    <div class="art__stage">
      <!-- every slide sits on one big circle and the circle turns counter-clockwise -->
      <div
        v-for="(slide, index) in slides"
        :key="slide.id"
        class="orbit"
        :class="stateOf(index)"
        :style="{ '--i': index }"
      >
        <div class="obj" :style="{ '--tilt': slide.tilt + 'deg' }">
          <img class="obj__img" :src="slide.image" :alt="slide.alt" draggable="false" />
        </div>
      </div>

      <ShowcaseDecor :slides="slides" :active="active" />
    </div>
  </div>
</template>

<style scoped>
.art {
  position: relative;
  min-height: 560px;
}

/* ---------- panel ---------- */
.art__shadow {
  position: absolute;
  inset: 0;
  filter: drop-shadow(0 38px 38px var(--glow));
  transition: filter 1s ease;
}

.art__panel {
  position: absolute;
  inset: 0;
  background-color: var(--panel);
  transition:
    clip-path 1.4s cubic-bezier(0.55, 0, 0.2, 1),
    background-color 0.9s ease;
}

.art__panel::after {
  content: '';
  position: absolute;
  inset: 0;
  background:
    radial-gradient(ellipse 60% 50% at 80% 10%, rgba(255, 255, 255, 0.24), transparent 70%),
    radial-gradient(ellipse 70% 60% at 20% 100%, rgba(0, 0, 0, 0.14), transparent 70%);
}

/* ---------- title ---------- */
.art__title {
  position: absolute;
  top: 27%;
  inset-inline-start: 17%;
  z-index: 2;
  font-size: clamp(40px, 4.6vw, 74px);
  font-weight: 800;
  line-height: 1.3;
  color: var(--title);
  text-shadow: 0 10px 30px rgba(0, 0, 0, 0.14);
}

.art__line {
  display: block;
}

.title-enter-active {
  transition:
    opacity 0.5s ease 0.25s,
    transform 0.9s cubic-bezier(0.2, 0.8, 0.2, 1) 0.25s,
    filter 0.5s ease 0.25s;
}

.title-leave-active {
  transition:
    opacity 0.3s ease,
    transform 0.4s ease,
    filter 0.3s ease;
}

.title-enter-from {
  opacity: 0;
  transform: translateX(-90px) rotate(-4deg);
  filter: blur(12px);
}

.title-leave-to {
  opacity: 0;
  transform: translateX(90px) rotate(4deg);
  filter: blur(12px);
}

/* ---------- circular carousel ---------- */
.art__stage {
  position: absolute;
  inset: 0;
  z-index: 3;
  pointer-events: none;
}

/*
  The orbit covers the whole art area and turns around the centre of the panel,
  so everything circles inside the shape. Positive angle = clockwise, so (i - turn) * 120deg gets smaller on
  every step = the circle moves counter-clockwise, forever in the same direction.
*/
.orbit {
  position: absolute;
  inset: 0;
  transform-origin: 50% 50%;
  transform: rotate(calc((var(--i) - var(--turn)) * var(--step)));
  transition: transform 1.7s cubic-bezier(0.62, 0.02, 0.22, 1);
}

.obj {
  position: absolute;
  left: -7%;
  bottom: 6%;
  width: min(56%, 400px);
  aspect-ratio: 1;
  opacity: 0;
  filter: blur(14px);
  /* counter-rotate so the object stays upright (plus its own tilt) */
  transform: rotate(calc((var(--turn) - var(--i)) * var(--step) + var(--tilt)));
  transition:
    transform 1.7s cubic-bezier(0.62, 0.02, 0.22, 1) 0.08s,
    opacity 0.9s ease,
    filter 0.9s ease;
}

.is-active .obj {
  opacity: 1;
  filter: blur(0);
  transition:
    transform 1.7s cubic-bezier(0.62, 0.02, 0.22, 1) 0.08s,
    opacity 0.6s ease 0.3s,
    filter 0.7s ease 0.25s;
}

.obj__img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
  filter: drop-shadow(0 34px 30px rgba(15, 25, 60, 0.32));
}

.is-active .obj__img {
  animation: art-bob 6s ease-in-out 1.8s infinite;
}

@keyframes art-bob {
  0%,
  100% {
    transform: translateY(0) rotate(0deg);
  }

  50% {
    transform: translateY(-14px) rotate(2.5deg);
  }
}

@media (max-width: 900px) {
  .art {
    min-height: 460px;
  }

  .art__title {
    top: 14%;
    inset-inline-start: 14%;
    font-size: 44px;
  }

  .obj {
    left: 0;
    right: 0;
    bottom: 4%;
    margin-inline: auto;
    width: min(62%, 260px);
  }
}
</style>