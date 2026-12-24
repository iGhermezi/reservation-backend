<script setup>
import { useRoute } from 'vue-router'
import { categories } from '../../../data/categories'
import { computed } from 'vue'
import IconFlame from '../../../components/icons/IconFlame.vue'
import CardSlider from '../../../components/common/CardSlider.vue'
import LatestListingCard from './LatestListingCard.vue'
import { useLatestListings } from '../../../composables/useLatestListings'
import { useProvinceFilter } from '../../../composables/useProvinceFilter'

const { listings, loading, error } = useLatestListings(10)
const { matches } = useProvinceFilter()
const route = useRoute()
const category = computed(() => String(route.query.category ?? ''))

const visible = computed(() => listings.value.filter((item) => matches(item.province) && (!category.value || item.slug === category.value)))

</script>

<template>
  <section id="latest" class="latest" aria-labelledby="latest-title">
    <div class="latest__inner">
      <header class="latest__head">
        <h2 id="latest-title" class="latest__title">جدیدترین آگهی‌ها</h2>
        <IconFlame class="latest__flame" />
        <span class="latest__rule" aria-hidden="true"></span>
        <RouterLink v-if="category" :to="{ name: 'home', hash: '#latest' }" class="latest__link">
          حذف دسته‌ی {{ categories.find((c) => c.slug === category)?.label }} ✕
        </RouterLink>
        <RouterLink :to="{ name: 'listings', query: { category: category || undefined } }" class="latest__link">نمایش همه</RouterLink>
      </header>

      <p v-if="loading" class="latest__state">در حال بارگذاری...</p>
      <p v-else-if="error" class="latest__state latest__state--error">{{ error }}</p>
      <p v-else-if="!visible.length" class="latest__state">آگهی‌ای با این فیلترها پیدا نشد.</p>

      <template v-else>
        <CardSlider :items="visible">
          <template #default="{ item }">
            <LatestListingCard :listing="item" />
          </template>
        </CardSlider>
      </template>
    </div>
  </section>
</template>

<style scoped>
.latest__link { flex-shrink: 0; font-size: 13px; font-weight: 600; color: #1c2a5a; }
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

/* tablet: wide horizontal cards, the next one peeks in */
@media (max-width: 1023px) {
  .latest {
    padding-top: 16px;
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
}
</style>