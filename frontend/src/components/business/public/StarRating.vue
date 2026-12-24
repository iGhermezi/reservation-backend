<script setup>
import { onMounted, ref } from 'vue'
import { fetchRating, sendRating } from '../../../services/fakeApi'

const props = defineProps({ slug: { type: String, required: true } })
const rating = ref({ average: 0, count: 0, mine: 0 })
const fa = (n) => n.toLocaleString('fa-IR', { maximumFractionDigits: 1 })

onMounted(async () => (rating.value = await fetchRating(props.slug)))
const rate = async (n) => (rating.value = await sendRating(props.slug, n))
</script>

<template>
  <article class="pp-card stars">
    <h3>امتیاز این صفحه</h3>
    <p>میانگین {{ fa(rating.average) }} از ۵ ({{ fa(rating.count) }} رأی)</p>
    <div dir="rtl">
      <button v-for="n in 5" :key="n" type="button" :class="{ on: n <= rating.mine }" :aria-label="`${n} ستاره`" @click="rate(n)">★</button>
    </div>
  </article>
</template>

<style scoped>
.stars { text-align: center; }
button { background: none; border: 0; cursor: pointer; font-size: 36px; color: #ccc; }
button.on { color: #e8b04b; }
</style>