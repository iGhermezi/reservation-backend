<script setup>
import { computed, ref } from 'vue'
import IconFlame from '../icons/IconFlame.vue'
import ListingCard from './ListingCard.vue'
import { useLatestListings } from '../../composables/useLatestListings'

const { listings, loading, error } = useLatestListings(10)

const track = ref(null)
const activeIndex = ref(0)

const dots = computed(() => listings.value.map((item) => item.id))

function onScroll() {
  const el = track.value
  if (!el || !el.children.length) return
  const step = el.children[0].getBoundingClientRect().width + 16
  activeIndex.value = Math.min(
    listings.value.length - 1,
    Math.max(0, Math.round(Math.abs(el.scrollLeft) / step))
  )
}

function goTo(index) {
  const target = track.value && track.value.children[index]
  if (target) {
    target.scrollIntoView({ behavior: 'smooth', inline: 'start', block: 'nearest' })
  }
}
</script>

<template>
  <section class="latest" aria-labelledby="latest-title">
    <div class="latest__inner">
      <header class="latest__head">
        <h2 id="latest-title" class="latest__title">جدیدترین آگهی‌ها</h2>
        <IconFlame class="latest__flame" />
      </header>

      <p v-if="loading" class="latest__state">در حال بارگذاری...</p>
      <p v-else-if="error" class="latest__state latest__state--error">{{ error }}</p>

      <template v-else>
        <ul ref="track" class="latest__track" @scroll.passive="onScroll">
          <li v-for="item in listings" :key="item.id" class="latest__item">
            <ListingCard :listing="item" />
          </li>
        </ul>

        <div class="latest__dots">
          <button
            v-for="(id, index) in dots"
            :key="id"
            class="latest__dot"
            :class="{ 'latest__dot--active': index === activeIndex }"
            type="button"
            :aria-label="`آگهی ${index + 1}`"
            @click="goTo(index)"
          ></button>
        </div>
      </template>
    </div>
  </section>
</template>

<style scoped>
.latest {
  padding: 40px 0 56px;
  background: linear-gradient(180deg, #efe5d3 0%, #f6efe3 100%);
  color: var(--text-dark);
}

.latest__inner {
  padding-inline: var(--page-gutter);
}

.latest__head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 20px;
}

.latest__title {
  font-size: clamp(20px, 2vw, 26px);
  font-weight: 800;
  color: #151b36;
}

.latest__flame {
  font-size: 28px;
  color: #e08a3c;
  fill: rgba(224, 138, 60, 0.25);
}

.latest__state {
  padding: 32px 0;
  text-align: center;
  color: #6c7088;
}

.latest__state--error {
  color: #b4374a;
}

.latest__track {
  display: flex;
  gap: 16px;
  margin-inline: calc(var(--page-gutter) * -1);
  padding: 8px var(--page-gutter) 24px;
  overflow-x: auto;
  scroll-snap-type: x mandatory;
  scroll-padding-inline: var(--page-gutter);
  scrollbar-width: none;
}

.latest__track::-webkit-scrollbar {
  display: none;
}

.latest__item {
  flex: 0 0 min(92%, 520px);
  scroll-snap-align: start;
}

.latest__dots {
  display: flex;
  justify-content: center;
  gap: 8px;
}

.latest__dot {
  width: 8px;
  height: 8px;
  padding: 0;
  border-radius: var(--radius-pill);
  background: #c9bfae;
  transition: width 0.3s ease, background 0.3s ease;
}

.latest__dot--active {
  width: 26px;
  background: #1c2a5a;
}

@media (max-width: 900px) {
  .latest {
    padding-top: 28px;
  }

  .latest__item {
    flex-basis: 90%;
  }
}
</style>