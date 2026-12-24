<script setup>
import { useRoute } from 'vue-router'
const route = useRoute()
</script>

<template>
  <section class="tm-empty tm-glass">
    <h2>{{ route.meta.title }}</h2>
    <p>این بخش هنوز ساخته نشده است.</p>
  </section>
</template>
