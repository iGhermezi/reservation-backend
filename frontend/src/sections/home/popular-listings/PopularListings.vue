<script setup>
import { useRoute } from 'vue-router'
import { categories } from '../../../data/categories'
import { computed } from 'vue'
import IconStar from '../../../components/icons/IconStar.vue'
import IconChevronLeft from '../../../components/icons/IconChevronLeft.vue'
import CardSlider from '../../../components/common/CardSlider.vue'
import PopularListingCard from './PopularListingCard.vue'
import { usePopularListings } from '../../../composables/usePopularListings'
import { useProvinceFilter } from '../../../composables/useProvinceFilter'

const { listings, loading, error } = usePopularListings(10)
const { matches } = useProvinceFilter()
const route = useRoute()
const category = computed(() => String(route.query.category ?? ''))

const visible = computed(() => listings.value.filter((item) => matches(item.location) && (!category.value || item.slug === category.value)))

function onLike(payload) {
  void payload
}
</script>

<template>
  <section class="popular" aria-labelledby="popular-title">
    <div class="popular__inner">
      <header class="popular__head">
        <IconStar class="popular__star" />
        <h2 id="popular-title" class="popular__title">محبوب‌ترین‌ها</h2>

        <RouterLink :to="{ name: 'listings', query: { sort: 'popular', category: category || undefined } }" class="popular__all">
          مشاهده همه
          <IconChevronLeft class="popular__all-icon" />
        </RouterLink>
      </header>

      <p v-if="loading" class="popular__state">در حال بارگذاری...</p>
      <p v-else-if="error" class="popular__state popular__state--error">{{ error }}</p>
      <p v-else-if="!visible.length" class="popular__state">آگهی‌ای با این فیلترها پیدا نشد.</p>

      <template v-else>
        <CardSlider :items="visible">
          <template #default="{ item }">
            <PopularListingCard :listing="item" @like="onLike" />
          </template>
        </CardSlider>
      </template>
    </div>
  </section>
</template>

<style scoped>
.popular {
  --gap: 18px;
  --visible: 2.5;
  --peek-gaps: 2;
  padding: 10px 0 150px;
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
@media (max-width: 1100px) {
  .popular {
    --visible: 1.5;
    --peek-gaps: 1;
  }
}
@media (max-width: 700px) {
  .popular {
    --gap: 14px;
    --visible: 1;
    --peek-gaps: 0;
    padding-top: 28px;
    padding-bottom: 120px;
  }
}

@media (max-width: 420px) {
  .popular__head {
    gap: 8px;
  }

  .popular__star {
    font-size: 26px;
  }

  .popular__all {
    padding: 7px 14px;
    font-size: 12.5px;
  }
}
</style>