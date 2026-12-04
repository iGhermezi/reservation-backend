<script setup>
import AppHeader from '../components/layout/header/AppHeader.vue'
import SiteFooter from '../components/layout/footer/SiteFooter.vue'
</script>

<template>
  <div class="layout">
    <AppHeader />

    <main class="layout__main">
      <RouterView />
    </main>

    <SiteFooter />
  </div>
</template>

<style scoped>
.layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.layout__main {
  flex: 1;
  width: 100%;
}
</style>
