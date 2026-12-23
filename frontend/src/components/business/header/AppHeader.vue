<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import AppLogo from './AppLogo.vue'
import HeaderNav from './HeaderNav.vue'
import HeaderLocationPicker from './HeaderLocationPicker.vue'

const scrolled = ref(false)

function onScroll() {
  scrolled.value = window.scrollY > 24
}

onMounted(() => {
  onScroll()
  window.addEventListener('scroll', onScroll, { passive: true })
})

onBeforeUnmount(() => {
  window.removeEventListener('scroll', onScroll)
})
</script>

<template>
  <header class="header" :class="{ 'header--scrolled': scrolled }">
    <div class="header__inner">
      <AppLogo />

      <span class="header__divider" aria-hidden="true"></span>

      <HeaderNav />

      <HeaderLocationPicker />

    </div>
  </header>
</template>

<style scoped>
.header {
  --text-main: #1a2036;
  --text-muted: rgba(26, 32, 54, 0.66);
  --line: rgba(26, 32, 54, 0.12);
  --gold: #c68a2e;
  --gold-soft: #b98b4e;

  position: fixed;
  inset-inline: 0;
  top: 0;
  z-index: 50;
  height: var(--header-h);
  border-bottom: 1px solid var(--line);
  background: linear-gradient(180deg, rgba(252, 247, 236, 0.86), rgba(246, 238, 221, 0.66));
  -webkit-backdrop-filter: blur(14px) saturate(1.3);
  backdrop-filter: blur(14px) saturate(1.3);
  box-shadow: inset 0 -1px 0 rgba(255, 255, 255, 0.7);
  transition: background 0.3s ease, box-shadow 0.3s ease;
}

.header__inner {
  height: 100%;
  padding: 0 var(--page-gutter);
  display: flex;
  align-items: center;
  gap: clamp(16px, 2.4vw, 36px);
}

.header__divider {
  width: 1px;
  height: 34px;
  background: var(--line);
}

@media (max-width: 1180px) {
  .header__inner { gap: 16px; }
}

@media (max-width: 1023px) {
  .header__inner {
    padding-inline: clamp(16px, 3.4vw, 36px);
    gap: 10px;
  }
}

@media (max-width: 600px) {
  .header__inner {
    padding-inline: 10px;
    gap: 6px;
  }
}

.header--scrolled {
  background: rgba(248, 241, 227, 0.94);
  box-shadow: 0 10px 30px rgba(26, 32, 54, 0.14);
}
</style>
