<script setup>
import { desktopCopy, mobileCopy } from '../../../data/heroCopy'
</script>

<template>
  <div class="copy">
    <div class="copy__desktop">
      <h1 class="copy__title">
        <span class="copy__line copy__line--cream">{{ desktopCopy.lineOne }}</span>
        <span class="copy__line copy__line--blue">{{ desktopCopy.lineTwo }}</span>
      </h1>

    </div>

    <div class="copy__mobile">
      <p class="copy__eyebrow">{{ mobileCopy.eyebrow }}</p>

      <h1 class="copy__title copy__title--mobile">
        <span class="copy__line copy__line--cream">{{ mobileCopy.titleLight }}</span>
        <span class="copy__line copy__line--gold">{{ mobileCopy.titleGold }}</span>
      </h1>

      <p class="copy__subtitle copy__subtitle--mobile">{{ mobileCopy.subtitle }}</p>
    </div>
  </div>
</template>

<style scoped>
.copy__mobile {
  display: none;
}

.copy__title {
  font-size: clamp(34px, 3.7vw, 62px);
  font-weight: 800;
  line-height: 1.3;
  letter-spacing: -0.01em;
}

.copy__line {
  display: block;
  width: fit-content;
  padding-bottom: 0.08em;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

/* laptop / desktop headline: scales with the screen instead of a fixed 45px */
.copy__desktop .copy__line {
  margin-bottom: 20px;
  font-size: clamp(28px, 2.95vw, 45px);
  text-wrap: balance;
}

.copy__line--cream {
  background-image: linear-gradient(180deg, #fff6e6 10%, #cdb99f 100%);
}

.copy__line--blue {
  background-image: linear-gradient(90deg, #d8e6ff 0%, #8fb2ff 45%, #5f8cff 100%);
  filter: drop-shadow(0 6px 22px rgba(60, 120, 255, 0.35));
}

.copy__line--gold {
  background-image: linear-gradient(180deg, #f6dcae, #d3a361);
}

.copy__subtitle {
  margin-top: 22px;
  max-width: 30ch;
  font-size: clamp(16px, 1.4vw, 21px);
  line-height: 2;
  color: var(--text-muted);
}

/* tablet + phone */
@media (max-width: 1023px) {
  .copy__desktop {
    display: none;
  }

  .copy__mobile {
    display: block;
  }

  .copy__eyebrow {
    font-size: clamp(17px, 2.6vw, 22px);
    font-weight: 500;
    color: #c4cde6;
  }

  .copy__title--mobile {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 0 14px;
    margin-top: 2px;
    font-size: clamp(40px, 8.2vw, 66px);
    line-height: 1.25;
  }

  .copy__title--mobile .copy__line {
    font-size: inherit;
  }

  .copy__subtitle--mobile {
    margin-top: 14px;
    max-width: none;
    font-size: clamp(14px, 2.1vw, 19px);
    line-height: 1.9;
  }
}

/* phone */
@media (max-width: 600px) {
  .copy__eyebrow {
    font-size: 16px;
  }

  .copy__title--mobile {
    gap: 0 10px;
    font-size: clamp(34px, 11.4vw, 46px);
  }

  .copy__subtitle--mobile {
    margin-top: 10px;
    font-size: 13.5px;
  }
}
</style>
