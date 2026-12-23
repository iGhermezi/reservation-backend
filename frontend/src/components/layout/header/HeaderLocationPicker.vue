<script setup>
import { computed } from 'vue'
import { provinces } from '../../../data/provinces'
import { useProvinceFilter } from '../../../composables/useProvinceFilter'
import IconPin from '../../icons/IconPin.vue'
import IconChevron from '../../icons/IconChevron.vue'

const { selected, apply } = useProvinceFilter()
const label = computed(() => {
  if (!selected.value.length) return 'همه استان‌ها'
  return selected.value.length === 1 ? selected.value[0] : 'چند استان'
})
const pick = (event) => apply(event.target.value ? [event.target.value] : [])
</script>

<template>
  <label class="location">
    <IconPin class="location__pin" />
    <span>{{ label }}</span>
    <IconChevron class="location__chevron" />
    <select class="location__select" aria-label="انتخاب استان" :value="selected[0] ?? ''" @change="pick">
      <option value="">همه استان‌ها</option>
      <option v-for="name in provinces" :key="name" :value="name">{{ name }}</option>
    </select>
  </label>
</template>

<style scoped>
.location {
  display: none;
  position: relative;
}

.location__select {
  position: absolute;
  inset: 0;
  opacity: 0;
  color: #000;
}

@media (max-width: 1023px) {
  .location {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
    padding: 10px 14px;
    border-radius: var(--radius-pill);
    border: 1px solid transparent;
    font-size: 14px;
    font-weight: 500;
    background:
      linear-gradient(rgba(6, 14, 38, 0.7), rgba(6, 14, 38, 0.7)) padding-box,
      linear-gradient(120deg, rgba(169, 196, 255, 0.45), rgba(227, 182, 118, 0.35)) border-box;
  }

  .location__pin {
    font-size: 20px;
    color: var(--gold-soft);
  }

  .location__chevron {
    font-size: 16px;
  }
}

@media (max-width: 600px) {
  .location {
    gap: 5px;
    padding: 8px 11px;
    font-size: 13px;
  }

  .location__pin {
    font-size: 18px;
  }

  .location__chevron {
    font-size: 14px;
  }
}
</style>
