<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import IconChevronLeft from '../icons/IconChevronLeft.vue'

const props = defineProps({ items: { type: Array, required: true } })
const track = ref(null)
const canNext = ref(false)
const canPrev = ref(false)
const near = ref('')
let observer

function update() {
  const el = track.value
  if (!el) return
  const pos = Math.abs(el.scrollLeft) // منفی است چون صفحه راست‌به‌چپ است
  canPrev.value = pos > 4
  canNext.value = pos < el.scrollWidth - el.clientWidth - 4
}
function move(dir) {
  const el = track.value
  const style = getComputedStyle(el)
  const page = el.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight) + parseFloat(style.columnGap)
  el.scrollBy({ left: -dir * page, behavior: 'smooth' })
}
function onMove(e) {
  const box = e.currentTarget.getBoundingClientRect()
  const x = e.clientX - box.left
  near.value = x < 180 ? 'left' : x > box.width - 180 ? 'right' : ''
}
onMounted(() => {
  observer = new ResizeObserver(update)
  observer.observe(track.value)
  update()
})
onBeforeUnmount(() => observer.disconnect())
watch(() => props.items, async () => {
  await nextTick()
  track.value.scrollTo({ left: 0 })
  update()
})
</script>

<template>
  <div class="slider" @pointermove="onMove" @pointerleave="near = ''">
    <ul ref="track" class="slider__track" @scroll.passive="update">
      <li v-for="item in items" :key="item.id" class="slider__item">
        <slot :item="item" />
      </li>
    </ul>
    <button v-if="canPrev" type="button" class="slider__arrow slider__arrow--prev"
      :class="{ 'is-near': near === 'right' }" aria-label="آگهی‌های قبلی" @click="move(-1)">
      <IconChevronLeft />
    </button>
    <button v-if="canNext" type="button" class="slider__arrow slider__arrow--next"
      :class="{ 'is-near': near === 'left' }" aria-label="آگهی‌های بعدی" @click="move(1)">
      <IconChevronLeft />
    </button>
  </div>
</template>

<style scoped>
.slider { --per: 3; --gap: 16px; position: relative; margin-inline: -12px; }
.slider__track {
  display: flex; gap: var(--gap); padding: 8px 12px 32px;
  overflow-x: auto; scrollbar-width: none;
  scroll-snap-type: x mandatory; scroll-padding-inline: 12px;
}
.slider__track::-webkit-scrollbar { display: none; }
.slider__item {
  flex: 0 0 calc((100% - (var(--per) - 1) * var(--gap)) / var(--per));
  min-width: 0; scroll-snap-align: start; container-type: inline-size;
}
.slider__arrow {
  position: absolute; top: calc(50% - 36px); z-index: 3;
  display: grid; place-items: center; width: 48px; height: 48px; border-radius: 50%;
  font-size: 22px; color: #f6ecd8; background: #101d45;
  border: 2px solid rgba(227, 182, 118, 0.7); box-shadow: 0 10px 24px rgba(12, 23, 55, 0.35);
  opacity: 0; pointer-events: none; transform: scale(0.85);
  transition: opacity 0.25s, transform 0.25s;
}
.slider__arrow.is-near, .slider__arrow:focus-visible { opacity: 1; pointer-events: auto; transform: scale(1); }
.slider__arrow--next { left: -6px; }
.slider__arrow--prev { right: -6px; }
.slider__arrow--prev svg { transform: scaleX(-1); }
/* لمسی: هاور نداریم، پس فلش‌ها همیشه دیده می‌شوند */
@media (hover: none) { .slider__arrow { opacity: 0.92; pointer-events: auto; transform: scale(0.9); } }
@media (max-width: 1023px) { .slider { --per: 2; } }
@media (max-width: 640px) { .slider { --per: 1; } }
</style>
