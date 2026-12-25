<script setup>
import HeroSection from '../sections/home/hero/HeroSection.vue'
import CategoryStrip from '../sections/home/categories/CategoryStrip.vue'
import LatestListings from '../sections/home/latest-listings/LatestListings.vue'
import HowItWorks from '../sections/home/how-it-works/HowItWorks.vue'
import FaqSection from '../sections/home/faq/FaqSection.vue'
</script>

<template>
  <div class="home-page">
    <HeroSection />
    <CategoryStrip />
    <LatestListings />
    <HowItWorks />
    <FaqSection />
  </div>
</template>