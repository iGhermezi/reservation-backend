<script setup>
import { computed, ref } from 'vue'
import IconGrid from '../icons/IconGrid.vue'
import IconChevron from '../icons/IconChevron.vue'
import { categories } from '../../data/categories'
import { useClickOutside } from '../../composables/useClickOutside'

const props = defineProps({
  modelValue: {
    type: String,
    default: ''
  }
})

const emit = defineEmits(['update:modelValue'])

const open = ref(false)
const root = ref(null)

useClickOutside(root, () => {
  open.value = false
})

const currentLabel = computed(() => {
  const found = categories.find((item) => item.slug === props.modelValue)
  return found ? found.label : 'همه دسته‌بندی‌ها'
})

function choose(slug) {
  emit('update:modelValue', slug)
  open.value = false
}
</script>

<template>
  <div ref="root" class="select">
    <button
      class="select__button"
      type="button"
      :aria-expanded="open"
      @click="open = !open"
    >
      <IconGrid class="select__grid" />
      <span class="select__label">{{ currentLabel }}</span>
      <IconChevron class="select__chevron" :class="{ 'select__chevron--open': open }" />
    </button>

    <Transition name="panel">
      <ul v-if="open" class="select__panel">
        <li>
          <button
            class="select__option"
            :class="{ 'select__option--active': !modelValue }"
            type="button"
            @click="choose('')"
          >
            همه دسته‌بندی‌ها
          </button>
        </li>

        <li v-for="category in categories" :key="category.slug">
          <button
            class="select__option"
            :class="{ 'select__option--active': modelValue === category.slug }"
            type="button"
            @click="choose(category.slug)"
          >
            <component :is="category.icon" class="select__option-icon" />
            {{ category.label }}
          </button>
        </li>
      </ul>
    </Transition>
  </div>
</template>

<style scoped>
.select {
  position: relative;
  flex-shrink: 0;
}

.select__button {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 0 20px;
  height: 100%;
  font-size: 15px;
  color: var(--text-main);
  transition: color 0.25s ease;
}

.select__button:hover {
  color: var(--gold);
}

.select__grid {
  font-size: 20px;
  color: var(--blue-soft);
}

.select__label {
  white-space: nowrap;
}

.select__chevron {
  font-size: 16px;
  transition: transform 0.25s ease;
}

.select__chevron--open {
  transform: rotate(180deg);
}

.select__panel {
  position: absolute;
  top: calc(100% + 14px);
  inset-inline-end: 0;
  z-index: 20;
  min-width: 220px;
  padding: 8px;
  border-radius: var(--radius-md);
  border: 1px solid var(--line);
  background: rgba(8, 17, 44, 0.92);
  backdrop-filter: blur(18px);
  box-shadow: 0 26px 60px rgba(0, 4, 20, 0.6);
}

.select__option {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 10px 12px;
  border-radius: 10px;
  font-size: 14px;
  color: var(--text-muted);
  text-align: start;
  transition: background 0.2s ease, color 0.2s ease;
}

.select__option:hover,
.select__option--active {
  background: rgba(111, 155, 255, 0.12);
  color: var(--text-main);
}

.select__option-icon {
  font-size: 20px;
  color: var(--gold-soft);
}

.panel-enter-active,
.panel-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.panel-enter-from,
.panel-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>
