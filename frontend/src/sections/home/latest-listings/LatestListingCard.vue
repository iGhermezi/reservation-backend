<script setup>
import { ref } from 'vue'
import IconHeart from '../../../components/icons/IconHeart.vue'
import IconStar from '../../../components/icons/IconStar.vue'
import IconClock from '../../../components/icons/IconClock.vue'
import IconPin from '../../../components/icons/IconPin.vue'
import IconStays from '../../../components/icons/IconStays.vue'
import IconChevronLeft from '../../../components/icons/IconChevronLeft.vue'
import { formatPrice, formatNumber, timeAgo } from '../../../utils/formatters'

defineProps({
  listing: {
    type: Object,
    required: true
  }
})

const liked = ref(false)
const imageFailed = ref(false)
</script>

<template>
  <article class="card">
    <div class="card__body">
      <span v-if="listing.category" class="card__badge">{{ listing.category }}</span>

      <h3 class="card__title">{{ listing.title }}</h3>

      <p class="card__place">
        <IconPin class="card__place-icon" />
        {{ [listing.city, listing.area].filter(Boolean).join('، ') }}
      </p>

      <p class="card__rating">
        <IconStar class="card__star" />
        <strong>{{ formatNumber(listing.rating) }}</strong>
        <span>({{ formatNumber(listing.reviewsCount) }} نظر)</span>
      </p>

      <div class="card__footer">
        <p class="card__price">
          <span v-if="!listing.price">قیمت توافقی</span>
          <strong v-if="listing.price">{{ formatPrice(listing.price) }}</strong>
          <span>{{ listing.priceUnit }}</span>
        </p>

        <RouterLink
          :to="`/listings/${listing.id}`"
          class="card__button"
          aria-label="مشاهده جزئیات"
        >
          <span class="card__button-text">مشاهده جزئیات</span>
          <IconChevronLeft class="card__button-icon" />
        </RouterLink>
      </div>
    </div>

    <div class="card__media">
      <img
        v-if="!imageFailed"
        class="card__image"
        :src="listing.image"
        :alt="listing.title"
        loading="lazy"
        @error="imageFailed = true"
      />

      <div v-else class="card__fallback">
        <IconStays class="card__fallback-icon" />
      </div>

      <button
        class="card__like"
        :class="{ 'card__like--active': liked }"
        type="button"
        :aria-pressed="liked"
        aria-label="افزودن به علاقه‌مندی‌ها"
        @click="liked = !liked"
      >
        <IconHeart />
      </button>

      <span v-if="listing.createdAt" class="card__time">
        <IconClock class="card__time-icon" />
        {{ timeAgo(listing.createdAt) }}
      </span>
    </div>
  </article>
</template>

<style scoped>
.card {
  display: grid;
  grid-template-columns: 1.1fr 1fr;
  gap: 14px;
  height: 100%;
  padding: 12px;
  border-radius: 28px;
  border: 1px solid rgba(255, 255, 255, 0.75);
  background: linear-gradient(135deg, #fcf8ef 0%, #f1e7d5 100%);
  box-shadow:
    0 18px 40px rgba(70, 52, 24, 0.14),
    inset 0 1px 0 rgba(255, 255, 255, 0.9);
  transition: transform 0.3s ease, box-shadow 0.3s ease;
}

.card:hover {
  transform: translateY(-3px);
  box-shadow:
    0 24px 48px rgba(70, 52, 24, 0.2),
    inset 0 1px 0 rgba(255, 255, 255, 0.9);
}

.card__body {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
  padding: 8px 6px 4px;
  color: var(--text-dark);
}

.card__badge {
  align-self: flex-start;
  padding: 3px 12px;
  border-radius: var(--radius-pill);
  font-size: 11.5px;
  font-weight: 500;
  color: #6b4f24;
  background: linear-gradient(120deg, #efdcb8, #e4c892);
}

.card__title {
  font-size: 16px;
  font-weight: 800;
  line-height: 1.7;
  color: #151b36;
}

.card__place,
.card__rating {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #6c7088;
}

.card__place-icon {
  font-size: 17px;
  color: #1c2a5a;
}

.card__star {
  font-size: 17px;
  color: #e3a63b;
  fill: #e3a63b;
}

.card__rating strong {
  color: #151b36;
}

.card__footer {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: auto;
}

.card__price {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px;
  font-size: 12px;
  color: #6c7088;
}

.card__price strong {
  font-size: 15px;
  color: #151b36;
}

.card__button {
  align-self: flex-start;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 9px 16px;
  border-radius: var(--radius-pill);
  font-size: 12.5px;
  font-weight: 500;
  color: #f6ecd8;
  background: linear-gradient(160deg, #1d2d63, #0c1737);
  box-shadow: 0 8px 18px rgba(12, 23, 55, 0.3);
  transition: transform 0.25s ease, box-shadow 0.25s ease;
}

.card__button:hover {
  transform: translateY(-1px);
  box-shadow: 0 12px 22px rgba(12, 23, 55, 0.38);
}

.card__button-icon {
  font-size: 15px;
}

.card__media {
  position: relative;
  min-height: 190px;
  overflow: hidden;
  border-radius: 22px 22px 22px 60px;
}

.card__image {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.6s ease;
}

.card:hover .card__image {
  transform: scale(1.04);
}

.card__fallback {
  display: grid;
  place-items: center;
  width: 100%;
  height: 100%;
  background:
    radial-gradient(circle at 30% 25%, rgba(255, 255, 255, 0.55), transparent 55%),
    linear-gradient(150deg, #cfd6ea, #aeb9d8);
}

.card__fallback-icon {
  font-size: 54px;
  color: rgba(28, 42, 90, 0.55);
}

.card__like {
  position: absolute;
  top: 10px;
  inset-inline-end: 10px;
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 50%;
  font-size: 22px;
  color: #fff;
  background: rgba(255, 255, 255, 0.28);
  border: 1px solid rgba(255, 255, 255, 0.55);
  backdrop-filter: blur(8px);
  transition: transform 0.25s ease, background 0.25s ease, color 0.25s ease;
}

.card__like:hover {
  transform: scale(1.08);
}

.card__like--active {
  color: #e4455f;
  background: rgba(255, 255, 255, 0.9);
}

.card__like--active svg {
  fill: #e4455f;
}

.card__time {
  position: absolute;
  bottom: 10px;
  inset-inline-end: 10px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 11px;
  border-radius: var(--radius-pill);
  font-size: 11.5px;
  color: #fff;
  background: rgba(14, 20, 40, 0.62);
  backdrop-filter: blur(6px);
}

.card__time-icon {
  font-size: 15px;
}

/* tablet */
@media (max-width: 1023px) {
  .card {
    grid-template-columns: 1.15fr 1fr;
    gap: 10px;
    border-radius: 26px;
  }

  .card__title {
    font-size: 15px;
  }

  .card__media {
    min-height: 170px;
  }
}

/* phone: picture on top, text below, round arrow button */
@container (max-width: 360px) {
  .card {
    position: relative;
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: auto 1fr;
    gap: 10px;
    padding: 10px;
    border-radius: 28px;
  }

  .card__media {
    order: -1;
    min-height: 0;
    aspect-ratio: 16 / 11;
    border-radius: 21px 21px 21px 46px;
  }

  .card__body {
    gap: 5px;
    padding: 2px 6px 4px;
  }

  /* the category chip floats over the picture */
  .card__badge {
    position: absolute;
    top: 20px;
    inset-inline-start: 20px;
    z-index: 2;
    padding: 4px 12px;
    color: #4a3410;
    background: rgba(255, 248, 232, 0.92);
    box-shadow: 0 6px 14px -6px rgba(0, 0, 0, 0.35);
    backdrop-filter: blur(6px);
  }

  .card__title {
    font-size: 15.5px;
    line-height: 1.6;
  }

  .card__place,
  .card__rating {
    font-size: 12.5px;
  }

  .card__footer {
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding-top: 6px;
  }

  .card__button {
    align-self: center;
    justify-content: center;
    flex-shrink: 0;
    width: 42px;
    height: 42px;
    padding: 0;
    border-radius: 50%;
  }

  .card__button-text {
    display: none;
  }

  .card__button-icon {
    font-size: 20px;
  }
}
</style>