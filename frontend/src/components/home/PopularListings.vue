<script setup>
import { computed, ref } from 'vue'
import IconStar from '../icons/IconStar.vue'
import IconChevronLeft from '../icons/IconChevronLeft.vue'
import PopularCard from './PopularCard.vue'
import { usePopularListings } from '../../composables/usePopularListings'

const { listings, loading, error } = usePopularListings(10)

const track = ref(null)
const activeIndex = ref(0)

const dots = computed(() => listings.value.map((item) => item.id))

function maxScroll(el) {
  return el.scrollWidth - el.clientWidth
}

// the last dot is reached at the very end of the track, even though
// more than one card is visible at a time
function onScroll() {
  const el = track.value
  if (!el || listings.value.length < 2) return
  const max = maxScroll(el)
  const ratio = max > 0 ? Math.abs(el.scrollLeft) / max : 0
  activeIndex.value = Math.round(ratio * (listings.value.length - 1))
}

function goTo(index) {
  const el = track.value
  if (!el) return
  const total = listings.value.length
  const target = total > 1 ? (index / (total - 1)) * maxScroll(el) : 0
  // RTL: scrollLeft goes negative
  el.scrollTo({ left: -target, behavior: 'smooth' })
}

// forward the like to your backend from here later
function onLike(payload) {
  // e.g. likeListing(payload.id, payload.liked)
  void payload
}
</script>

<template>
  <section class="popular" aria-labelledby="popular-title">
    <div class="popular__inner">
      <header class="popular__head">
        <IconStar class="popular__star" />
        <h2 id="popular-title" class="popular__title">محبوب‌ترین‌ها</h2>

        <RouterLink to="/listings?sort=popular" class="popular__all">
          مشاهده همه
          <IconChevronLeft class="popular__all-icon" />
        </RouterLink>
      </header>

      <p v-if="loading" class="popular__state">در حال بارگذاری...</p>
      <p v-else-if="error" class="popular__state popular__state--error">{{ error }}</p>

      <template v-else>
        <ul ref="track" class="popular__track" @scroll.passive="onScroll">
          <li v-for="item in listings" :key="item.id" class="popular__item">
            <PopularCard :listing="item" @like="onLike" />
          </li>
        </ul>

        <div class="popular__dots">
          <button
            v-for="(id, index) in dots"
            :key="id"
            class="popular__dot"
            :class="{ 'popular__dot--active': index === activeIndex }"
            type="button"
            :aria-label="`مورد ${index + 1}`"
            @click="goTo(index)"
          ></button>
        </div>
      </template>
    </div>
  </section>
</template>

<style scoped>
.popular {
  --gap: 18px;
  --visible: 2.5; /* cards on screen: two and a half */
  --peek-gaps: 2; /* full gaps among the visible cards */

  padding: 40px 0 72px;
  background: linear-gradient(180deg, #efe5d3 0%, #f6efe3 100%);
  color: var(--text-dark);
}

.popular__inner {
  padding-inline: var(--page-gutter);
}

.popular__head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 20px;
}

.popular__star {
  font-size: 30px;
  color: #e3a63b;
  fill: #e3a63b;
}

.popular__title {
  font-size: clamp(20px, 2vw, 26px);
  font-weight: 800;
  color: #151b36;
}

.popular__all {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-inline-start: auto;
  padding: 9px 18px;
  border-radius: var(--radius-pill);
  font-size: 13px;
  color: #3a3f58;
  background: rgba(255, 255, 255, 0.55);
  border: 1px solid rgba(255, 255, 255, 0.8);
  box-shadow: 0 6px 16px rgba(70, 52, 24, 0.1);
  transition: transform 0.25s ease, background 0.25s ease;
}

.popular__all:hover {
  transform: translateY(-1px);
  background: rgba(255, 255, 255, 0.85);
}

.popular__all-icon {
  font-size: 16px;
}

.popular__state {
  padding: 32px 0;
  text-align: center;
  color: #6c7088;
}

.popular__state--error {
  color: #b4374a;
}

.popular__track {
  display: flex;
  gap: var(--gap);
  margin-inline: calc(var(--page-gutter) * -1);
  padding: 8px var(--page-gutter) 28px;
  overflow-x: auto;
  scroll-snap-type: x mandatory;
  scroll-padding-inline: var(--page-gutter);
  scrollbar-width: none;
}

.popular__track::-webkit-scrollbar {
  display: none;
}

/*
  The track is as wide as the page, so the row shows 2 full cards and half of
  the third one: visible width = content + gutter, split into 2.5 cards.
*/
.popular__item {
  flex: 0 0
    calc(
      (100% + var(--page-gutter) - var(--peek-gaps) * var(--gap)) / var(--visible)
    );
  min-width: 0;
  scroll-snap-align: start;
}

.popular__dots {
  display: flex;
  justify-content: center;
  gap: 8px;
}

.popular__dot {
  width: 8px;
  height: 8px;
  padding: 0;
  border-radius: var(--radius-pill);
  background: #c9bfae;
  transition: width 0.3s ease, background 0.3s ease;
}

.popular__dot--active {
  width: 26px;
  background: #1c2a5a;
}

/* tablet: one and a half */
@media (max-width: 1100px) {
  .popular {
    --visible: 1.5;
    --peek-gaps: 1;
  }
}

/* phone: one card and a small peek of the next one */
@media (max-width: 700px) {
  .popular {
    --gap: 14px;
    --visible: 1;
    --peek-gaps: 0;
    padding-top: 28px;
  }

  .popular__item {
    flex-basis: 88%;
  }
}
</style>