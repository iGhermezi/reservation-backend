<script setup>
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import IconChevron from '../../icons/IconChevron.vue'
import { categories } from '../../../data/categories'
import { useClickOutside } from '../../../composables/useClickOutside'

const route = useRoute()
const menuOpen = ref(false)
const dropdownRoot = ref(null)

useClickOutside(dropdownRoot, () => {
  menuOpen.value = false
})
</script>

<template>
  <nav class="nav" aria-label="منوی اصلی">
    <RouterLink
      to="/"
      class="nav__link"
      :class="{ 'nav__link--active': route.name === 'home' }"
    >
      صفحه اصلی
    </RouterLink>

    <div
      v-if="!['about', 'legal', 'public-page'].includes(route.name)"
      ref="dropdownRoot"
      class="nav__dropdown"
      @mouseenter="menuOpen = true"
      @mouseleave="menuOpen = false"
    >
      <button
        class="nav__link nav__trigger"
        type="button"
        :aria-expanded="menuOpen"
        @click="menuOpen = !menuOpen"
      >
        دسته‌بندی‌ها
        <IconChevron class="nav__chevron" :class="{ 'nav__chevron--open': menuOpen }" />
      </button>

      <Transition name="menu">
        <ul v-if="menuOpen" class="nav__menu">
          <li v-for="category in categories" :key="category.slug">
            <RouterLink
              :to="{ name: 'home', query: { category: category.slug }, hash: '#latest' }"
              class="nav__menu-link"
              @click="menuOpen = false"
            >
              <component :is="category.icon" class="nav__menu-icon" />
              {{ category.label }}
            </RouterLink>
          </li>
        </ul>
      </Transition>
    </div>

    <RouterLink to="/#how" class="nav__link">از کجا شروع کنیم؟</RouterLink>
    <RouterLink to="/about" class="nav__link" active-class="nav__link--active">درباره ما</RouterLink>
  </nav>
</template>

<style scoped>
.nav {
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

.nav__link:hover,
.nav__link--active {
  color: var(--text-main);
}

.nav__link:hover::after,
.nav__link--active::after {
  transform: scaleX(1);
}

.nav__dropdown {
  position: relative;
}

.nav__chevron {
  font-size: 14px;
  transition: transform 0.25s ease;
}

.nav__chevron--open {
  transform: rotate(180deg);
}

.nav__menu {
  position: absolute;
  top: 100%;
  inset-inline-start: -16px;
  min-width: 190px;
  padding: 8px;
  border-radius: var(--radius-md);
  border: 1px solid var(--line);
  background: var(--glass);
  backdrop-filter: blur(18px);
  box-shadow: 0 24px 50px rgba(0, 4, 20, 0.55);
}

.nav__menu-link {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border-radius: 10px;
  font-size: 14px;
  color: var(--text-muted);
  transition: background 0.2s ease, color 0.2s ease;
}

.nav__menu-link:hover {
  background: rgba(111, 155, 255, 0.12);
  color: var(--text-main);
}

.nav__menu-icon {
  font-size: 20px;
  color: var(--gold-soft);
}

.menu-enter-active,
.menu-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.menu-enter-from,
.menu-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}

@media (max-width: 1180px) {
  .nav {
    gap: 18px;
  }

  .nav__link {
    font-size: 14px;
  }
}

@media (max-width: 1023px) {
  .nav {
    display: none;
  }
}
</style>
