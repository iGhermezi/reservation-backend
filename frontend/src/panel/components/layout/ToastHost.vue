<script setup>
import { toasts } from '../../composables/toast.js'
</script>

<template>
  <div class="tm-toasts" aria-live="polite">
    <TransitionGroup name="tm-toast">
      <div v-for="t in toasts" :key="t.id" class="tm-toast" :class="t.kind">{{ t.text }}</div>
    </TransitionGroup>
  </div>
</template>
