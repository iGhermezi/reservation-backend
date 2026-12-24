<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import HeroSearch from '../sections/home/hero/HeroSearch.vue'
import LatestListingCard from '../sections/home/latest-listings/LatestListingCard.vue'
import { fetchAllListings } from '../services/listingsApi'
import { useProvinceFilter } from '../composables/useProvinceFilter'
import { categories } from '../data/categories'
import { formatNumber } from '../utils/formatters'

const route = useRoute()
const router = useRouter()
const { matches } = useProvinceFilter()
const all = ref([])
const loading = ref(true)
const error = ref('')
const sheet = ref(route.query.filters === '1')

const sorts = { newest: 'جدیدترین', popular: 'پرطرفدارترین', rating: 'بالاترین امتیاز', cheap: 'ارزان‌ترین', expensive: 'گران‌ترین' }
const ratings = { 4: '۴ به بالا', 4.5: '۴٫۵ به بالا', 4.8: '۴٫۸ به بالا' }
const ages = { 1: 'امروز', 3: '۳ روز اخیر', 7: 'هفته اخیر' }

// همه فیلترها در آدرس صفحه می‌مانند (قابل اشتراک و دکمه برگشت)
const param = (key) => computed({
  get: () => String(route.query[key] ?? ''),
  set: (value) => router.replace({ query: { ...route.query, [key]: value || undefined } })
})
const q = param('q'), category = param('category'), sort = param('sort'), min = param('min'),
  max = param('max'), rating = param('rating'), age = param('age'), discount = param('discount')

const toNumber = (text) => Number(text.replace(/[۰-۹]/g, (d) => '۰۱۲۳۴۵۶۷۸۹'.indexOf(d)).replace(/\D/g, ''))
const normalize = (text) => text.replace(/ي/g, 'ی').replace(/ك/g, 'ک').replace(/\u200c/g, ' ').toLowerCase()

const results = computed(() => {
  const words = normalize(q.value).split(' ').filter(Boolean)
  const low = toNumber(min.value), high = toNumber(max.value)
  const list = all.value.filter((item) => {
    const text = normalize([item.title, item.categoryLabel, item.category, item.city, item.area].join(' '))
    return words.every((word) => text.includes(word))
      && matches(item.province)
      && (!category.value || item.slug === category.value)
      && (!low || item.price >= low)
      && (!high || (item.price && item.price <= high))
      && (!rating.value || item.rating >= Number(rating.value))
      && (!age.value || Date.now() - new Date(item.createdAt) <= Number(age.value) * 86400000 + 60000)
      && (!discount.value || item.discountPercent > 0)
  })
  const time = (item) => (item.createdAt ? Date.parse(item.createdAt) : 0)
  const by = {
    newest: (a, b) => time(b) - time(a),
    popular: (a, b) => b.reviewsCount - a.reviewsCount,
    rating: (a, b) => b.rating - a.rating,
    cheap: (a, b) => (a.price ?? Infinity) - (b.price ?? Infinity),
    expensive: (a, b) => (b.price ?? 0) - (a.price ?? 0)
  }
  return list.sort(by[sort.value] ?? by.newest)
})

const chips = computed(() => [
  q.value && ['q', `«${q.value}»`],
  category.value && ['category', categories.find((c) => c.slug === category.value)?.label],
  min.value && ['min', `از ${formatNumber(toNumber(min.value))}`],
  max.value && ['max', `تا ${formatNumber(toNumber(max.value))}`],
  rating.value && ['rating', `امتیاز ${ratings[rating.value]}`],
  age.value && ['age', ages[age.value]],
  discount.value && ['discount', 'تخفیف‌دار']
].filter(Boolean))

const remove = (key) => router.replace({ query: { ...route.query, [key]: undefined } })
const clear = () => router.replace({ query: sort.value ? { sort: sort.value } : {} })
const search = ({ query }) => (q.value = query)

onMounted(async () => {
  try {
    all.value = await fetchAllListings()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="page">
    <div class="page__top">
      <h1>همه آگهی‌ها</h1>
      <HeroSearch :initial="q" @submit="search" @filter="sheet = !sheet" />
    </div>

    <div class="page__body">
      <aside class="filters" :class="{ 'filters--open': sheet }" aria-label="فیلترها">
        <div class="filters__head">
          <h2>فیلترها</h2>
          <button v-if="chips.length" type="button" class="link" @click="clear">حذف همه</button>
        </div>

        <fieldset>
          <legend>دسته‌بندی</legend>
          <button v-for="c in categories" :key="c.slug" type="button" class="pill" :aria-pressed="category === c.slug"
            @click="category = category === c.slug ? '' : c.slug">{{ c.label }}</button>
        </fieldset>
        <fieldset>
          <legend>محدوده قیمت (تومان)</legend>
          <input v-model.lazy="min" inputmode="numeric" placeholder="از" aria-label="حداقل قیمت" />
          <input v-model.lazy="max" inputmode="numeric" placeholder="تا" aria-label="حداکثر قیمت" />
        </fieldset>
        <fieldset>
          <legend>امتیاز</legend>
          <button v-for="(label, key) in ratings" :key="key" type="button" class="pill" :aria-pressed="rating === key"
            @click="rating = rating === key ? '' : key">{{ label }}</button>
        </fieldset>
        <fieldset>
          <legend>زمان ثبت</legend>
          <button v-for="(label, key) in ages" :key="key" type="button" class="pill" :aria-pressed="age === key"
            @click="age = age === key ? '' : key">{{ label }}</button>
        </fieldset>
        <label class="check">
          <input type="checkbox" :checked="discount === '1'" @change="discount = $event.target.checked ? '1' : ''" />
          فقط تخفیف‌دارها
        </label>

        <button type="button" class="filters__done" @click="sheet = false">
          نمایش {{ formatNumber(results.length) }} آگهی
        </button>
      </aside>

      <section>
        <div class="bar">
          <p aria-live="polite">{{ formatNumber(results.length) }} آگهی</p>
          <button type="button" class="pill bar__toggle" @click="sheet = true">فیلترها</button>
          <label>مرتب‌سازی
            <select :value="sort || 'newest'" @change="sort = $event.target.value">
              <option v-for="(label, key) in sorts" :key="key" :value="key">{{ label }}</option>
            </select>
          </label>
        </div>

        <div v-if="chips.length" class="chips">
          <button v-for="[key, label] in chips" :key="key" type="button" class="pill" @click="remove(key)">{{ label }} ✕</button>
        </div>

        <p v-if="loading" class="state">در حال بارگذاری...</p>
        <p v-else-if="error" class="state">{{ error }}</p>
        <div v-else-if="!results.length" class="state">
          <p>آگهی‌ای با این مشخصات پیدا نشد. فیلترها یا استان را تغییر دهید.</p>
          <button type="button" class="link" @click="clear">حذف فیلترها</button>
        </div>
        <TransitionGroup v-else name="list" tag="ul" class="grid">
          <li v-for="item in results" :key="item.id"><LatestListingCard :listing="item" /></li>
        </TransitionGroup>
      </section>
    </div>
  </div>
</template>

<style scoped>
.page { min-height: 100vh; background: #f6efe3; color: var(--text-dark); }
.page__top {
  position: relative; z-index: 5; padding: calc(var(--header-h) + 24px) var(--page-gutter) 32px;
  background: linear-gradient(180deg, var(--bg-deep), var(--bg-mid)); color: var(--text-main);
  border-radius: 0 0 36px 36px;
}
h1 { font-size: clamp(20px, 2.4vw, 28px); text-align: center; margin-bottom: 16px; }
.page__top :deep(.search) { width: min(100%, 760px); margin: 0 auto; }
.page__body { display: grid; grid-template-columns: 260px minmax(0, 1fr); gap: 24px; align-items: start; padding: 28px var(--page-gutter) 64px; }
.filters {
  position: sticky; top: calc(var(--header-h) + 12px); max-height: calc(100vh - var(--header-h) - 24px); overflow-y: auto;
  padding: 18px; border-radius: 24px; background: #fcf8ef; box-shadow: 0 14px 32px rgba(70, 52, 24, 0.1);
}
.filters__head, .bar { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
h2 { font-size: 16px; }
fieldset { display: flex; flex-wrap: wrap; gap: 8px; border: 0; margin-top: 16px; }
legend { font-size: 13px; font-weight: 700; margin-bottom: 8px; }
.pill {
  padding: 5px 13px; border-radius: var(--radius-pill); border: 1px solid #d8cbb2; background: #fff9ee;
  font-size: 12.5px; color: #151b36; cursor: pointer; transition: background 0.2s, border-color 0.2s, color 0.2s;
}
.pill:hover { border-color: #1c2a5a; }
.pill[aria-pressed='true'] { background: #101d45; border-color: #101d45; color: #f6ecd8; }
input:not([type]), select { border: 1px solid #d8cbb2; border-radius: 12px; background: #fff; padding: 6px 10px; font-size: 13px; }
fieldset input { flex: 1; width: 0; }
.check { display: flex; gap: 8px; margin-top: 18px; font-size: 13px; cursor: pointer; }
.check input { accent-color: #101d45; }
.link { border: 0; background: none; color: #8a6428; font-size: 12.5px; cursor: pointer; }
.filters__done, .bar__toggle { display: none; }
.bar { flex-wrap: wrap; margin-bottom: 12px; font-size: 13px; }
.bar select { margin-inline-start: 6px; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 380px), 1fr)); gap: 16px; }
.grid li { container-type: inline-size; }
.state { padding: 56px 0; text-align: center; color: #6c7088; }
.list-enter-active, .list-move { transition: opacity 0.25s, transform 0.25s; }
.list-enter-from { opacity: 0; transform: translateY(8px); }
@media (max-width: 900px) {
  .page__body { grid-template-columns: minmax(0, 1fr); }
  .bar__toggle { display: block; }
  .filters {
    position: fixed; inset: auto 0 0; top: auto; z-index: 60; max-height: 80vh; border-radius: 28px 28px 0 0;
    box-shadow: 0 -12px 40px rgba(4, 10, 31, 0.35); transform: translateY(110%); visibility: hidden;
    transition: transform 0.3s, visibility 0.3s;
  }
  .filters--open { transform: none; visibility: visible; }
  .filters__done { display: block; width: 100%; margin-top: 18px; padding: 11px; border: 0; border-radius: var(--radius-pill); background: #101d45; color: #f6ecd8; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
</style>
