<script setup>
import { categories } from '../../../data/categories'

defineProps({
  active: {
    type: String,
    default: ''
  }
})

defineEmits(['select'])
</script>

<template>
  <ul class="cats">
    <li v-for="category in categories" :key="category.slug" class="cats__cell">
      <button
        class="cats__item"
        :class="{ 'cats__item--active': active === category.slug }"
        type="button"
        @click="$emit('select', category.slug)"
      >
        <component :is="category.icon" class="cats__icon" />
        <span class="cats__label">{{ category.label }}</span>
      </button>
    </li>
  </ul>
</template>

<style scoped>
.cats {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  max-width: 100%;
  margin-top: clamp(26px, 3vw, 40px);
}

.cats__cell {
  position: relative;
}

.cats__cell + .cats__cell::before {
  content: '';
  position: absolute;
  inset-inline-start: 0;
  top: 18%;
  height: 64%;
  width: 1px;
  background: var(--line);
}

.cats__item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 8px 4px;
  font-size: 14px;
  color: var(--text-muted);
  transition: color 0.25s ease;
}

.cats__icon {
  font-size: 32px;
  color: var(--gold-soft);
  transition: transform 0.3s ease, color 0.3s ease, filter 0.3s ease;
}

.cats__item:hover,
.cats__item--active {
  color: var(--text-main);
}

.cats__item:hover .cats__icon,
.cats__item--active .cats__icon {
  transform: translateY(-3px);
  color: #f4d39c;
  filter: drop-shadow(0 6px 12px rgba(227, 182, 118, 0.4));
}

/* tablet + phone use the tile strip below the hero instead */
@media (max-width: 1023px) {
  .cats {
    display: none;
  }
}
</style>