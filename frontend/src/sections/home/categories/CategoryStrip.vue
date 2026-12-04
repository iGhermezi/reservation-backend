<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import IconChevronLeft from '../../../components/icons/IconChevronLeft.vue'
import { categories } from '../../../data/categories'
import { useCategorySelection } from '../../../composables/useCategorySelection'

// Tablet + phone only: the categories as soft, organic tiles you swipe through.
const { selectedCategory, toggleCategory } = useCategorySelection()

const root = ref(null)
const track = ref(null)
const atStart = ref(true)
const atEnd = ref(false)
const shown = ref(false)

function update() {
  const el = track.value
  if (!el) return
  const max = el.scrollWidth - el.clientWidth
  const pos = Math.abs(el.scrollLeft)
  atStart.value = pos < 4
  atEnd.value = pos > max - 4
}

// direction: 1 = towards the end of the row, -1 = back to the start
function step(direction) {
  const el = track.value
  if (!el) return
  const sign = getComputedStyle(el).direction === 'rtl' ? -1 : 1
  el.scrollBy({ left: sign * direction * el.clientWidth * 0.7, behavior: 'smooth' })
}

let resizeObserver = null
let viewObserver = null

onMounted(() => {
  update()

  if (typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(update)
    resizeObserver.observe(track.value)
  }

  viewObserver = new IntersectionObserver(
    ([entry]) => {
      if (entry.isIntersecting) {
        shown.value = true
        viewObserver.disconnect()
      }
    },
    { threshold: 0.15 }
  )
  viewObserver.observe(root.value)
})

onBeforeUnmount(() => {
  if (resizeObserver) resizeObserver.disconnect()
  if (viewObserver) viewObserver.disconnect()
})
</script>

<template>
  <section ref="root" class="strip" :class="{ 'strip--in': shown }" aria-label="دسته‌بندی‌ها">
    <button
      class="strip__arrow strip__arrow--prev"
      :class="{ 'strip__arrow--off': atStart }"
      type="button"
      aria-label="دسته‌های قبلی"
      @click="step(-1)"
    >
      <IconChevronLeft />
    </button>

    <ul ref="track" class="strip__track" @scroll.passive="update">
      <li v-for="(category, index) in categories" :key="category.slug" class="strip__item">
        <button
          class="tile"
          :class="{ 'tile--active': selectedCategory === category.slug }"
          type="button"
          :aria-pressed="selectedCategory === category.slug"
          :style="{ '--n': index }"
          @click="toggleCategory(category.slug)"
        >
          <span class="tile__icon-wrap">
            <component :is="category.icon" class="tile__icon" />
          </span>
          <span class="tile__label">{{ category.label }}</span>
        </button>
      </li>
    </ul>

    <button
      class="strip__arrow strip__arrow--next"
      :class="{ 'strip__arrow--off': atEnd }"
      type="button"
      aria-label="دسته‌های بعدی"
      @click="step(1)"
    >
      <IconChevronLeft />
    </button>
  </section>
</template>

<style scoped>
.strip {
  position: relative;
  z-index: 4;
  /* the tiles sit half on the dark wave edge, half on the cream page */
  margin-top: -34px;
  padding-bottom: 6px;
  background: #efe5d3;
  color: var(--text-dark);
}

.strip__track {
  display: flex;
  justify-content: safe center;
  gap: 14px;
  padding: 10px var(--page-gutter) 26px;
  overflow-x: auto;
  overflow-y: hidden;
  scroll-snap-type: x proximity;
  scroll-padding-inline: var(--page-gutter);
  scrollbar-width: none;
}

.strip__track::-webkit-scrollbar {
  display: none;
}

.strip__item {
  flex: 0 0 auto;
  scroll-snap-align: start;
}

/* ---------- tile ---------- */
.tile {
  position: relative;
  display: grid;
  place-items: center;
  align-content: center;
  gap: 8px;
  width: 96px;
  height: 104px;
  /* every corner a little different: soft, hand-shaped */
  border-radius: 34px 40px 32px 42px / 38px 32px 42px 34px;
  background: linear-gradient(160deg, #fffaf1 0%, #f1e6d1 100%);
  box-shadow:
    0 16px 26px -14px rgba(70, 52, 24, 0.45),
    0 0 0 1px rgba(255, 255, 255, 0.75),
    inset 0 1px 0 #fff;
  color: #1c2a5a;
  opacity: 0;
  transform: translateY(18px) scale(0.94);
  transition:
    opacity 0.6s ease calc(var(--n) * 70ms),
    transform 0.7s cubic-bezier(0.2, 0.8, 0.2, 1) calc(var(--n) * 70ms),
    background 0.35s ease,
    box-shadow 0.35s ease;
}

.strip--in .tile {
  opacity: 1;
  transform: none;
}

.tile__icon {
  font-size: 34px;
  color: #1c2a5a;
  transition: color 0.3s ease, transform 0.35s ease, filter 0.3s ease;
}

.tile__label {
  font-size: 13px;
  font-weight: 600;
  color: #2a3150;
  transition: color 0.3s ease;
}

.tile:active .tile__icon {
  transform: scale(0.92);
}

.tile--active {
  background: linear-gradient(160deg, #263876 0%, #0c1737 100%);
  box-shadow:
    0 20px 32px -14px rgba(12, 23, 55, 0.7),
    inset 0 1px 0 rgba(255, 255, 255, 0.14);
}

.tile--active .tile__icon {
  color: #f1cf98;
  filter: drop-shadow(0 4px 10px rgba(227, 182, 118, 0.55));
  transform: translateY(-2px);
}

.tile--active .tile__label {
  color: #f6ecd8;
}

/* thin gold arc around the selected tile */
.tile--active::after {
  content: '';
  position: absolute;
  inset: -5px;
  border-radius: inherit;
  border: 2px solid transparent;
  border-top-color: #e3b676;
  border-inline-end-color: rgba(227, 182, 118, 0.35);
  pointer-events: none;
  animation: tile-ring 7s linear infinite;
}

@keyframes tile-ring {
  to {
    transform: rotate(360deg);
  }
}

/* ---------- arrows (tablet only, phones just swipe) ---------- */
.strip__arrow {
  position: absolute;
  top: calc(50% - 8px);
  z-index: 2;
  display: none;
  place-items: center;
  width: 38px;
  height: 38px;
  margin-top: -19px;
  border-radius: 50%;
  font-size: 20px;
  color: #1c2a5a;
  background: rgba(255, 250, 241, 0.92);
  box-shadow: 0 10px 20px -8px rgba(70, 52, 24, 0.45);
  transition: opacity 0.25s ease, transform 0.25s ease;
}

.strip__arrow--prev {
  inset-inline-start: calc(var(--page-gutter) - 22px);
}

.strip__arrow--prev :deep(svg) {
  transform: scaleX(-1);
}

.strip__arrow--next {
  inset-inline-end: calc(var(--page-gutter) - 22px);
}

.strip__arrow--off {
  opacity: 0;
  pointer-events: none;
}

.strip__arrow:hover {
  transform: scale(1.08);
}

@media (min-width: 601px) {
  .strip__arrow {
    display: grid;
  }

  .tile {
    width: 116px;
    height: 124px;
    gap: 10px;
  }

  .tile__icon {
    font-size: 40px;
  }

  .tile__label {
    font-size: 14px;
  }
}

/* wide screens use the list inside the hero */
@media (min-width: 1024px) {
  .strip {
    display: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  .tile {
    opacity: 1;
    transform: none;
    transition: background 0.2s ease;
  }

  .tile--active::after {
    animation: none;
  }
}
</style>
