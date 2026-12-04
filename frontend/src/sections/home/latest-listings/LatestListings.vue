<script setup>
import { computed, ref, watch } from 'vue'
import IconFlame from '../../../components/icons/IconFlame.vue'
import LatestListingCard from './LatestListingCard.vue'
import { useLatestListings } from '../../../composables/useLatestListings'
import { useProvinceFilter } from '../../../composables/useProvinceFilter'

const { listings, loading, error } = useLatestListings(10)
const { matches } = useProvinceFilter()

const track = ref(null)
const activeIndex = ref(0)

const visible = computed(() => listings.value.filter((item) => matches(item.province)))
const dots = computed(() => visible.value.map((item) => item.id))

function onScroll() {
  const el = track.value
  if (!el || !el.children.length) return
  const step = el.children[0].getBoundingClientRect().width + 16
  activeIndex.value = Math.min(
    visible.value.length - 1,
    Math.max(0, Math.round(Math.abs(el.scrollLeft) / step))
  )
}

function goTo(index) {
  const target = track.value && track.value.children[index]
  if (target) {
    target.scrollIntoView({ behavior: 'smooth', inline: 'start', block: 'nearest' })
  }
}

watch(visible, () => {
  activeIndex.value = 0
  if (track.value) track.value.scrollTo({ left: 0 })
})
</script>

<template>
  <section class="latest" aria-labelledby="latest-title">
    <div class="latest__inner">
      <header class="latest__head">
        <h2 id="latest-title" class="latest__title">جدیدترین آگهی‌ها</h2>
        <IconFlame class="latest__flame" />
        <span class="latest__rule" aria-hidden="true"></span>
      </header>

      <p v-if="loading" class="latest__state">در حال بارگذاری...</p>
      <p v-else-if="error" class="latest__state latest__state--error">{{ error }}</p>
      <p v-else-if="!visible.length" class="latest__state">آگهی‌ای در استان‌های انتخاب‌شده پیدا نشد.</p>

      <template v-else>
        <ul ref="track" class="latest__track" @scroll.passive="onScroll">
          <li v-for="item in visible" :key="item.id" class="latest__item">
            <LatestListingCard :listing="item" />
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
  padding: 10px 0 65px ;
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

/* thin gold line that fades out after the heading */
.latest__rule {
  flex: 1;
  height: 1px;
  margin-inline-start: 8px;
  background: linear-gradient(to left, rgba(185, 139, 78, 0.55), transparent);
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
  margin-top: 20px;
  margin-inline: calc(var(--page-gutter) * -1);
  padding: 8px var(--page-gutter) 64px;
  overflow-x: auto;
  overflow-y: hidden;
  scroll-snap-type: x mandatory;
  scroll-padding-inline: var(--page-gutter);
  scrollbar-width: none;
}

.latest__track::-webkit-scrollbar {
  display: none;
}

.latest__item {
  flex: 0 0 min(92%, 520px);
  min-width: 0;
  scroll-snap-align: start;
}

.latest__dots {
  position: relative;
  z-index: 1;
  display: flex;
  justify-content: center;
  gap: 8px;
  margin-top: -44px;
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

/* tablet: wide horizontal cards, the next one peeks in */
@media (max-width: 1023px) {
  .latest {
    padding-top: 16px;
  }

  .latest__item {
    flex-basis: min(64%, 480px);
  }
}

/* phone: tall cards (picture on top) so two cards are almost visible at once */
@media (max-width: 600px) {
  .latest {
    padding-top: 10px;
    padding-bottom: 48px;
  }

  .latest__head {
    margin-bottom: 4px;
  }

  .latest__item {
    flex-basis: min(76%, 310px);
  }

  .latest__track {
    gap: 14px;
  }
}
</style>