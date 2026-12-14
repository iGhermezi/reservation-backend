<script setup>
</script>

<template>
  <nav class="nav" aria-label="منوی اصلی">
    <RouterLink to="/" class="nav__link">صفحه اصلی</RouterLink>
    <RouterLink to="/#how" class="nav__link">از کجا شروع کنیم؟</RouterLink>
    <RouterLink to="/about" class="nav__link">درباره ما</RouterLink>
  </nav>
</template>

<style scoped>
.nav {
  min-width: 0;
  overflow-x: auto;
  scrollbar-width: none;
  display: flex;
  align-items: center;
  gap: clamp(20px, 2.4vw, 40px);
}

.nav__link {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 0;
  font-size: 15px;
  font-weight: 500;
  color: var(--text-muted);
  transition: color 0.25s ease;
}

.nav__link::after {
  content: '';
  position: absolute;
  inset-inline: 0;
  bottom: 0;
  height: 2px;
  border-radius: 2px;
  background: linear-gradient(90deg, var(--gold), transparent);
  transform: scaleX(0);
  transform-origin: right;
  transition: transform 0.3s ease;
}

.nav__link:hover {
  color: var(--text-main);
}

.nav__link:hover::after {
  transform: scaleX(1);
}

@media (max-width: 1180px) {
  .nav { gap: 18px; }
  .nav__link { font-size: 14px; }
}

@media (max-width: 600px) {
  .nav { gap: 10px; }
  .nav__link { font-size: 12px; white-space: nowrap; }
}
</style>
