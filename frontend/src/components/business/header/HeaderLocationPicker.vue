<script setup>
import IconPin from '../icons/IconPin.vue'
import IconChevron from '../icons/IconChevron.vue'

defineProps({
  city: {
    type: String,
    default: 'تهران'
  }
})
</script>

<template>
  <button class="location" type="button" aria-label="انتخاب شهر">
    <IconPin class="location__pin" />
    <span>{{ city }}</span>
    <IconChevron class="location__chevron" />
  </button>
</template>

<style scoped>
.location { display: none; }
</style>
