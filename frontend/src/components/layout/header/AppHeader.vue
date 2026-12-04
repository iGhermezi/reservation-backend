<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import AppLogo from './AppLogo.vue'
import HeaderNav from './HeaderNav.vue'
import HeaderActions from './HeaderActions.vue'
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

      <!-- only visible on tablet / phone; sits next to the logo -->
      <HeaderLocationPicker />

      <HeaderActions />
    </div>
  </header>
</template>

<style scoped>
.header {
  position: fixed;
  inset-inline: 0;
  top: 0;
  z-index: 50;
  height: var(--header-h);
  border-bottom: 1px solid var(--line);
  background: linear-gradient(180deg, rgba(4, 10, 31, 0.7), rgba(4, 10, 31, 0.22));
  backdrop-filter: blur(10px);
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

/* small laptops: tighter spacing so the nav never wraps or overflows */
@media (max-width: 1180px) {
  .header__inner {
    gap: 16px;
  }
}

/* tablet + phone */
@media (max-width: 1023px) {
  .header {
    border-bottom: none;
    background: transparent;
    backdrop-filter: none;
  }

  .header__inner {
    padding-inline: clamp(16px, 3.4vw, 36px);
    gap: 10px;
  }

  .header__divider {
    display: none;
  }
}

@media (max-width: 600px) {
  .header__inner {
    padding-inline: 14px;
    gap: 8px;
  }
}

.header--scrolled {
  border-bottom: 1px solid var(--line);
  background: rgba(4, 10, 31, 0.9);
  backdrop-filter: blur(14px);
  box-shadow: 0 10px 30px rgba(0, 4, 20, 0.4);
}
</style>