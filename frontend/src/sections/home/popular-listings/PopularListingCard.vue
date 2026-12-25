<script setup>
import { computed, ref } from 'vue'
import IconHeart from '../../../components/icons/IconHeart.vue'
import IconStar from '../../../components/icons/IconStar.vue'
import IconPin from '../../../components/icons/IconPin.vue'
import IconTag from '../../../components/icons/IconTag.vue'
import IconImage from '../../../components/icons/IconImage.vue'
import IconStays from '../../../components/icons/IconStays.vue'
import IconChevronLeft from '../../../components/icons/IconChevronLeft.vue'
import { formatNumber } from '../../../utils/formatters'

const props = defineProps({
  listing: {
    type: Object,
    required: true
  }
})

// the parent can save the like in the backend
const emit = defineEmits(['like'])

const liked = ref(false)
const current = ref(0)
const imageFailed = ref(false)

// works with a list of images, or with a single `image` field
const images = computed(() => {
  const list = props.listing.images && props.listing.images.length
    ? props.listing.images
    : [props.listing.image].filter(Boolean)
  return list
})

const currentImage = computed(() => images.value[current.value])

function nextImage() {
  if (images.value.length < 2) return
  imageFailed.value = false
  current.value = (current.value + 1) % images.value.length
}

function toggleLike() {
  liked.value = !liked.value
  emit('like', { id: props.listing.id, liked: liked.value })
}

const hasDistance = computed(
  () => props.listing.distanceKm !== null && props.listing.distanceKm !== undefined
)
</script>

<template>
  <article class="pop">
    <div class="pop__media">
      <Transition name="pop-fade" mode="out-in">
        <img
          v-if="currentImage && !imageFailed"
          :key="currentImage"
          class="pop__image"
          :src="currentImage"
          :alt="listing.title"
          loading="lazy"
          draggable="false"
          @error="imageFailed = true"
        />

        <div v-else class="pop__fallback">
          <IconStays class="pop__fallback-icon" />
        </div>
      </Transition>
    </div>

    <div class="pop__shade"></div>

    <button
      class="pop__like"
      :class="{ 'pop__like--active': liked }"
      type="button"
      :aria-pressed="liked"
      aria-label="افزودن به علاقه‌مندی‌ها"
      @click="toggleLike"
    >
      <IconHeart />
    </button>

    <button
      v-if="images.length"
      class="pop__count"
      type="button"
      :disabled="images.length < 2"
      aria-label="تصویر بعدی"
      @click="nextImage"
    >
      <IconImage class="pop__count-icon" />
      <span>{{ formatNumber(current + 1) }}/{{ formatNumber(images.length) }}</span>
    </button>

    <div class="pop__content">
      <span v-if="listing.discountPercent" class="pop__badge">
        <IconTag class="pop__badge-icon" />
        {{ formatNumber(listing.discountPercent) }}٪ تخفیف
      </span>

      <h3 class="pop__title">{{ listing.title }}</h3>

      <p class="pop__rating">
        <IconStar class="pop__star" />
        <strong>{{ formatNumber(listing.rating) }}</strong>
        <span>({{ formatNumber(listing.reviewsCount) }} نظر)</span>
      </p>

      <p class="pop__place">
        <IconPin class="pop__place-icon" />
        {{ listing.location }}<template v-if="hasDistance">، {{ formatNumber(listing.distanceKm) }} کیلومتر</template>
      </p>

      <RouterLink :to="`/b/${listing.pageSlug ?? `demo-${listing.id}`}`">
        رزرو کنید
        <IconChevronLeft class="pop__button-icon" />
      </RouterLink>
    </div>
  </article>
</template>

<style scoped>
/* everything scales with the card width (cqw), so it looks the same at any size */
.pop {
  container-type: inline-size;
  position: relative;
  height: 100%;
  min-height: 190px;
  aspect-ratio: 1.55 / 1;
  overflow: hidden;
  isolation: isolate;
  border-radius: 28px;
  border: 1px solid rgba(255, 255, 255, 0.7);
  color: #fff;
  background: #1b2547;
  box-shadow:
    0 18px 40px rgba(70, 52, 24, 0.2),
    inset 0 1px 0 rgba(255, 255, 255, 0.5);
  transition: transform 0.3s ease, box-shadow 0.3s ease;
}

.pop:hover {
  transform: translateY(-3px);
  box-shadow: 0 24px 48px rgba(70, 52, 24, 0.28);
}

/* ---------- picture ---------- */
.pop__media {
  position: absolute;
  inset: 0;
  z-index: -2;
}

.pop__image {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.7s ease;
}

.pop:hover .pop__image {
  transform: scale(1.04);
}

.pop__fallback {
  display: grid;
  place-items: center;
  width: 100%;
  height: 100%;
  background:
    radial-gradient(circle at 25% 30%, rgba(255, 255, 255, 0.4), transparent 55%),
    linear-gradient(150deg, #8d9cc7, #55649a);
}

.pop__fallback-icon {
  font-size: 54px;
  color: rgba(255, 255, 255, 0.55);
}

.pop-fade-enter-active,
.pop-fade-leave-active {
  transition: opacity 0.35s ease;
}

.pop-fade-enter-from,
.pop-fade-leave-to {
  opacity: 0;
}

/* dark navy fade behind the text (text side = right in RTL) */
.pop__shade {
  position: absolute;
  inset: 0;
  z-index: -1;
  background:
    linear-gradient(
      to left,
      rgba(9, 16, 40, 0.94) 0%,
      rgba(9, 16, 40, 0.86) 32%,
      rgba(9, 16, 40, 0.45) 58%,
      rgba(9, 16, 40, 0) 82%
    ),
    linear-gradient(to top, rgba(9, 16, 40, 0.35), transparent 40%);
}

/* ---------- like + counter ---------- */
.pop__like {
  position: absolute;
  top: 4.2cqw;
  inset-inline-end: 4.2cqw;
  display: grid;
  place-items: center;
  font-size: clamp(22px, 5.6cqw, 30px);
  color: #fff;
  filter: drop-shadow(0 2px 6px rgba(0, 0, 0, 0.45));
  transition: transform 0.25s ease, color 0.25s ease;
}

.pop__like:hover {
  transform: scale(1.12);
}

.pop__like--active {
  color: #ff5a73;
}

.pop__like--active :deep(svg) {
  fill: #ff5a73;
}

.pop__count {
  position: absolute;
  bottom: 4.2cqw;
  inset-inline-end: 4.2cqw;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: var(--radius-pill);
  font-size: clamp(11px, 2.4cqw, 13px);
  color: #fff;
  background: rgba(10, 16, 38, 0.45);
  backdrop-filter: blur(6px);
  text-shadow: 0 1px 4px rgba(0, 0, 0, 0.4);
}

.pop__count:disabled {
  cursor: default;
}

.pop__count-icon {
  font-size: 1.3em;
}

/* ---------- text ---------- */
.pop__content {
  position: absolute;
  inset-block: 0;
  inset-inline-start: 0;
  width: 58%;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  gap: clamp(4px, 1.5cqw, 9px);
  padding: 4.2cqw 5cqw;
}

.pop__badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 12px;
  border-radius: var(--radius-pill);
  font-size: clamp(10.5px, 2.2cqw, 13px);
  background: rgba(255, 255, 255, 0.14);
  border: 1px solid rgba(255, 255, 255, 0.45);
  backdrop-filter: blur(6px);
}

.pop__badge-icon {
  font-size: 1.25em;
}

.pop__title {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  font-size: clamp(15px, 4.4cqw, 25px);
  font-weight: 800;
  line-height: 1.5;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.35);
}

.pop__rating,
.pop__place {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: clamp(11px, 2.5cqw, 14px);
  color: rgba(255, 255, 255, 0.86);
}

.pop__rating strong {
  color: #fff;
}

.pop__star {
  font-size: 1.35em;
  color: #f2b84b;
  fill: #f2b84b;
}

.pop__place-icon {
  font-size: 1.35em;
  color: #fff;
}

.pop__button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-top: clamp(2px, 1cqw, 6px);
  padding: clamp(6px, 1.6cqw, 10px) clamp(16px, 4cqw, 24px);
  border-radius: var(--radius-pill);
  font-size: clamp(11.5px, 2.6cqw, 14px);
  font-weight: 700;
  color: #3d2a0c;
  background: linear-gradient(160deg, #f7e6c4, #e6c58c);
  box-shadow: 0 8px 18px rgba(0, 0, 0, 0.3);
  transition: transform 0.25s ease, box-shadow 0.25s ease;
}

.pop__button:hover {
  transform: translateY(-1px);
  box-shadow: 0 12px 22px rgba(0, 0, 0, 0.38);
}

.pop__button-icon {
  font-size: 1.2em;
}

@media (max-width: 700px) {
  .pop {
    aspect-ratio: 1.4 / 1;
    border-radius: 26px;
  }
}
</style>