<script setup>
import { useRoute } from 'vue-router'
import AppShell from './components/layout/AppShell.vue'
import ToastHost from './components/layout/ToastHost.vue'

const route = useRoute()
</script>

<template>
  <template v-if="route.meta.bare">
    <RouterView />
    <ToastHost />
  </template>
  <AppShell v-else />
</template>
