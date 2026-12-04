<script setup>
import IconPin from '../../icons/IconPin.vue'
import IconChevron from '../../icons/IconChevron.vue'

defineProps({
  city: {
    type: String,
    default: 'تهران'
  }
})
</script>

<template>
  <button class="location" type="button" aria-label="انتخاب شهر">
    <IconPin class="location__pin" />
    <span>{{ city }}</span>
    <IconChevron class="location__chevron" />
  </button>
</template>

<style scoped>
.location {
  display: none;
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
