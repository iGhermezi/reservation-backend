<script setup>
import { computed } from 'vue'
import AppMarquee from '../../../components/common/AppMarquee.vue'
import FaqCard from './FaqCard.vue'
import { faqs } from '../../../data/faqs'
const cards = computed(() =>
  faqs.map((item, index) => ({ ...item, number: index + 1 })).reverse()
)
</script>

<template>
  <section id="faq" class="faq" aria-labelledby="faq-title">
    <header class="faq__head">
      <p class="faq__eyebrow">سوالات متداول</p>
      <h2 id="faq-title" class="faq__title">جواب سوال‌هات همین‌جاست</h2>
    </header>

    <AppMarquee :speed="36" :gap="20" reverse label="سوالات متداول">
      <template #default="{ clone }">
        <FaqCard
          v-for="item in cards"
          :key="item.id"
          :item="item"
          :decorative="clone"
        />
      </template>
    </AppMarquee>
  </section>
</template>

<style scoped>
.faq {
  position: relative;
  z-index: 2;
  margin-top: -56px;
  padding: 88px 0 0;
  border-radius: clamp(36px, 5vw, 80px) clamp(36px, 5vw, 80px) 0 0;
  background:
    radial-gradient(ellipse 70% 60% at 80% 0%, rgba(40, 90, 220, 0.22), transparent 70%),
    radial-gradient(ellipse 60% 50% at 10% 100%, rgba(227, 182, 118, 0.1), transparent 70%),
    #050d26;
}

.faq__head {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-bottom: 52px;
  padding-inline: var(--page-gutter);
  text-align: center;
}

.faq__eyebrow {
  padding: 4px 16px;
  border-radius: var(--radius-pill);
  border: 1px solid rgba(227, 182, 118, 0.35);
  font-size: 13px;
  font-weight: 500;
  color: var(--gold);
}

.faq__title {
  margin-top: 18px;
  font-size: clamp(28px, 3.4vw, 46px);
  font-weight: 800;
  line-height: 1.4;
  background: linear-gradient(90deg, #fff1da 0%, #a9c4ff 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.faq__subtitle {
  margin-top: 10px;
  max-width: 44ch;
  font-size: 15px;
  line-height: 1.9;
  color: var(--text-muted);
}

@media (max-width: 1023px) {
  .faq {
    margin-top: -40px;
    padding: 64px 0 0;
  }

  .faq__head {
    margin-bottom: 36px;
  }
}

@media (max-width: 600px) {
  .faq {
    margin-top: -32px;
    padding: 52px 0 0;
  }

  .faq__head {
    margin-bottom: 26px;
  }

  .faq__title {
    font-size: clamp(23px, 7vw, 30px);
  }
}
</style>