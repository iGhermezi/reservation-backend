<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'

// Vue version of the shadcn "Marquee": an endless row that moves by itself,
// repeats its content to fill wide screens and stops on hover.
const props = defineProps({
  // pixels per second
  speed: {
    type: Number,
    default: 40
  },
  // space between items (px)
  gap: {
    type: Number,
    default: 18
  },
  // run the other way
  reverse: {
    type: Boolean,
    default: false
  },
  pauseOnHover: {
    type: Boolean,
    default: true
  },
  label: {
    type: String,
    default: ''
  }
})

const root = ref(null)
const group = ref(null)
const copies = ref(1)
const duration = ref(40)

let observer = null

function measure() {
  if (!root.value || !group.value) return

  const rootWidth = root.value.clientWidth
  const groupWidth = group.value.getBoundingClientRect().width
  const base = (groupWidth - (copies.value - 1) * props.gap) / copies.value
  if (base <= 0 || rootWidth <= 0) return

  // repeat the items until one group is at least as wide as the screen
  const need = Math.max(1, Math.ceil((rootWidth + props.gap) / (base + props.gap)))
  if (need !== copies.value) copies.value = need

  const total = need * base + (need - 1) * props.gap
  duration.value = Math.max(5, (total + props.gap) / props.speed)
}

onMounted(() => {
  measure()
  if (typeof ResizeObserver === 'undefined') return
  observer = new ResizeObserver(measure)
  observer.observe(root.value)
  observer.observe(group.value)
})

onBeforeUnmount(() => {
  if (observer) observer.disconnect()
})
</script>

<template>
  <div
    ref="root"
    class="marquee"
    :class="{ 'marquee--pause': pauseOnHover, 'marquee--reverse': reverse }"
    :style="{ '--gap': gap + 'px', '--duration': duration + 's' }"
    role="group"
    :aria-label="label || undefined"
  >
    <div ref="group" class="marquee__group">
      <template v-for="n in copies" :key="n">
        <slot :clone="n > 1" />
      </template>
    </div>

    <!-- the second group makes the loop seamless; screen readers skip it -->
    <div class="marquee__group" aria-hidden="true" inert>
      <template v-for="n in copies" :key="n">
        <slot :clone="true" />
      </template>
    </div>
  </div>
</template>

<style scoped>
.marquee {
  display: flex;
  overflow: hidden;
  /* the track always runs left; cards set their own dir="rtl" */
  direction: ltr;
  /* soft fade at both edges */
  -webkit-mask-image: linear-gradient(to right, transparent, #000 7%, #000 93%, transparent);
  mask-image: linear-gradient(to right, transparent, #000 7%, #000 93%, transparent);
}

.marquee__group {
  display: flex;
  flex-shrink: 0;
  gap: var(--gap);
  margin-right: var(--gap);
  animation: marquee-left var(--duration) linear infinite;
}

.marquee--reverse .marquee__group {
  animation-direction: reverse;
}

.marquee--pause:hover .marquee__group,
.marquee:focus-within .marquee__group {
  animation-play-state: paused;
}

@keyframes marquee-left {
  from {
    transform: translateX(0);
  }

  to {
    transform: translateX(calc(-100% - var(--gap)));
  }
}

/* no motion wanted: a normal row you can scroll yourself */
@media (prefers-reduced-motion: reduce) {
  .marquee {
    overflow-x: auto;
    -webkit-mask-image: none;
    mask-image: none;
    scrollbar-width: thin;
  }

  .marquee__group {
    animation: none;
  }

  .marquee__group[inert] {
    display: none;
  }
}
</style>