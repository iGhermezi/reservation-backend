<script setup>
import { computed } from 'vue'

const props = defineProps({
  downloadUrl: { type: String, default: '#' },
})

const href = computed(() => props.downloadUrl)
</script>

<template>
  <footer class="footer">
    <div class="footer__inner">
      <img
        class="footer__banner"
        src="/footer/footer-banner.webp"
        alt=""
        width="2172"
        height="724"
        draggable="false"
      />
      </div>
  </footer>
</template>

<style scoped>
.footer {
  /* continues the navy background of the FAQ section */
  padding: 40px var(--page-gutter) 56px;
  background: #050d26;
}

.footer__inner {
  position: relative;
  max-width: 1200px;
  margin-inline: auto;
}

.footer__banner {
  display: block;
  width: 100%;
  height: auto;
  user-select: none;
  pointer-events: none;
}

.footer__content {
  position: absolute;
  top: 50%;
  right: 22%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  transform: translateY(-50%);
  text-align: center;
}

.footer__title {
  font-size: clamp(18px, 3vw, 34px);
  font-weight: 800;
  color: #fff;
}

.footer__text {
  font-size: clamp(11px, 1.4vw, 16px);
  color: var(--text-muted);
}

.footer__btn {
  margin-top: 6px;
  padding: clamp(6px, 1vw, 12px) clamp(16px, 2.4vw, 30px);
  border-radius: var(--radius-pill);
  font-size: clamp(11px, 1.3vw, 15px);
  font-weight: 700;
  color: var(--text-dark);
  background: linear-gradient(180deg, #f7dba8, #dca85f);
  box-shadow:
    0 12px 28px -8px rgba(227, 182, 118, 0.55),
    inset 0 1px 0 rgba(255, 255, 255, 0.6);
  transition: transform 0.25s ease, filter 0.25s ease;
}

.footer__btn:hover {
  transform: translateY(-2px);
  filter: brightness(1.06);
}

@media (max-width: 640px) {
  .footer {
    padding-inline: 12px;
  }

  .footer__content {
    right: 16%;
    gap: 6px;
  }

  .footer__text {
    display: none;
  }
}
</style>