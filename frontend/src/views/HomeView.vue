<script setup>
import HeroSection from '../components/home/HeroSection.vue'
import LatestListings from '../components/home/LatestListings.vue'
import HowItWorks from '../components/home/HowItWorks.vue'
import PopularListings from '../components/home/PopularListings.vue'
import FaqSection from '../components/home/FaqSection.vue'
</script>

<template>
  <div class="home-page">
    <HeroSection />
    <LatestListings />
    <HowItWorks />
    <PopularListings />
    <FaqSection />
  </div>
</template>