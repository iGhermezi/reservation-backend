<script setup>
import AppLogo from './AppLogo.vue'
import HeaderNav from './HeaderNav.vue'
import HeaderActions from './HeaderActions.vue'
import LocationPicker from './LocationPicker.vue'
</script>

<template>
  <header class="header">
    <div class="header__inner">
      <AppLogo />

      <span class="header__divider" aria-hidden="true"></span>

      <HeaderNav />

      <HeaderActions />

      <LocationPicker />
    </div>
  </header>
</template>

<style scoped>
.header {
  position: absolute;
  inset-inline: 0;
  top: 0;
  z-index: 50;
  height: var(--header-h);
  border-bottom: 1px solid var(--line);
  background: linear-gradient(180deg, rgba(4, 10, 31, 0.7), rgba(4, 10, 31, 0.22));
  backdrop-filter: blur(10px);
}

.header__inner {
  height: 100%;
  padding: 0 var(--page-gutter);
  display: flex;
  align-items: center;
  gap: clamp(20px, 2.4vw, 36px);
}

.header__divider {
  width: 1px;
  height: 34px;
  background: var(--line);
}

@media (max-width: 900px) {
  .header {
    border-bottom: none;
    background: transparent;
    backdrop-filter: none;
  }

  .header__inner {
    padding: 0 16px;
    gap: 10px;
  }

  .header__divider {
    display: none;
  }
}
</style>
