<script setup>
defineProps({ title: { type: String, required: true } })
</script>

<template>
  <div class="tm-sec">
    <div class="tm-st__opt">
      <h3 class="tm-st__h">{{ title }}</h3>
      <slot />
    </div>
  </div>
</template>
