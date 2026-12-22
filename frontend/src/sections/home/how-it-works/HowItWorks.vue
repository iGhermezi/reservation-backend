<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { slides } from '../../../data/howItWorksSlides'
import IconArrow from '../../../components/icons/IconArrow.vue'
import HowItWorksArt from './HowItWorksArt.vue'

const interval = 4800

const router = useRouter()
const turn = ref(0)
const inView = ref(false)
const seen = ref(false)
const going = ref(false)
const stage = ref(null)

const active = computed(() => ((turn.value % slides.length) + slides.length) % slides.length)
const current = computed(() => slides[active.value])

const stageStyle = computed(() => ({
  '--panel': current.value.panel,
  '--glow': current.value.glow,
  '--title': current.value.title
}))

function startBusiness() {
  if (going.value) return
  going.value = true
  setTimeout(() => router.push('/business-register'), 520)
}

let observer = null
let timer = null

onMounted(() => {
  observer = new IntersectionObserver(
    ([entry]) => {
      inView.value = entry.isIntersecting
      if (entry.isIntersecting) seen.value = true
    },
    { threshold: 0.2 }
  )
  observer.observe(stage.value)

  timer = setInterval(() => {
    if (inView.value && !document.hidden) turn.value += 1
  }, interval)
})

onBeforeUnmount(() => {
  if (observer) observer.disconnect()
  if (timer) clearInterval(timer)
})
</script>

<template>
  <section id="how" class="how" aria-label="از کجا شروع کنیم">
    <div ref="stage" class="stage" :style="stageStyle">
      <HowItWorksArt class="stage__art" :slides="slides" :turn="turn" />

      <div class="intro" :class="{ 'intro--in': seen }">
        <span class="intro__rule" aria-hidden="true"></span>

        <h2 class="intro__title">
          <span class="intro__line">از همین‌جا رزروهاتو تعیین کن</span>
          <span class="intro__line intro__line--gold">و نوبت بده</span>
        </h2>

        <p class="intro__text">
          با چند مرحله کسب‌وکار یا خدماتتو ثبت کن، زمانتو مدیریت کن و به‌سادگی به اشتراک بذار.
        </p>

        <div class="intro__action">
          <RouterLink
            to="/business-register"
            class="cta"
            :class="{ 'cta--go': going }"
            @click.prevent="startBusiness"
          >
            <span class="cta__label">شروع ثبت کسب‌وکار</span>
            <span class="cta__arrow">
              <IconArrow />
            </span>
          </RouterLink>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.how {
  position: relative;
  overflow: clip;
  padding: 48px 0 110px;
  background: linear-gradient(180deg, #f6efe3 0%, #efe5d3 100%);
}

.stage {
  display: flex;
  align-items: stretch;
}

.stage__art {
  flex-shrink: 0;
  width: min(62%, 1100px);
}

.intro {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 24px clamp(24px, 4vw, 72px) 24px clamp(24px, 3vw, 56px);
  color: var(--text-dark);
}

.intro > * {
  opacity: 0;
  transform: translateY(18px);
  transition: opacity 0.7s ease, transform 0.8s cubic-bezier(0.2, 0.8, 0.2, 1);
}

.intro--in > * {
  opacity: 1;
  transform: none;
}

.intro--in > :nth-child(2) {
  transition-delay: 0.1s;
}

.intro--in > :nth-child(3) {
  transition-delay: 0.2s;
}

.intro--in > :nth-child(4) {
  transition-delay: 0.32s;
}

.intro__rule {
  display: block;
  width: 46px;
  height: 4px;
  margin-bottom: 22px;
  border-radius: 4px;
  background: linear-gradient(90deg, #d9a863, #b98b4e);
}

.intro__title {
  font-size: clamp(26px, 2.5vw, 40px);
  font-weight: 800;
  line-height: 1.55;
  color: #151b36;
}

.intro__line {
  display: block;
  width: fit-content;
  text-wrap: balance;
}

.intro__line--gold {
  background-image: linear-gradient(90deg, #b98b4e, #dcae6f 70%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.intro__text {
  max-width: 34ch;
  margin-top: 18px;
  font-size: clamp(15px, 1.15vw, 17px);
  line-height: 2.05;
  color: #4a5170;
}

.intro__action {
  width: 100%;
  margin-top: 34px;
}

.cta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 282px;
  max-width: 100%;
  padding: 7px;
  padding-inline-start: 28px;
  border-radius: var(--radius-pill);
  font-size: 16px;
  font-weight: 600;
  color: #f4ead9;
  background: linear-gradient(160deg, #2a3150, #12172e);
  box-shadow: 0 18px 36px -14px rgba(18, 23, 46, 0.65);
  transition:
    width 0.55s cubic-bezier(0.65, 0, 0.2, 1),
    transform 0.3s ease,
    box-shadow 0.3s ease;
}

.cta:hover {
  transform: translateY(-2px);
  box-shadow: 0 24px 44px -14px rgba(18, 23, 46, 0.7);
}

.cta__label {
  white-space: nowrap;
}

.cta__arrow {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 48px;
  height: 48px;
  border-radius: 50%;
  font-size: 24px;
  color: var(--text-dark);
  background: linear-gradient(180deg, #f6d9a4, #d9a863);
}

.cta__arrow svg {
  transition: transform 0.25s ease;
}

.cta:hover .cta__arrow svg {
  transform: translateX(-3px);
}

.cta--go {
  width: 100%;
  transform: none;
}

/* tablet: still art + text side by side (never stacked), just smaller */
@media (max-width: 1023px) {
  .how {
    padding: 28px 0 72px;
  }

  .stage {
    align-items: center;
  }

  .stage__art {
    width: 48%;
  }

  .intro {
    padding-block: 16px;
    padding-inline: clamp(16px, 3vw, 32px) clamp(20px, 4vw, 44px);
  }

  .intro__title {
    font-size: clamp(20px, 3.4vw, 30px);
  }

  .intro__text {
    max-width: none;
    font-size: clamp(13px, 1.9vw, 16px);
  }

  .intro__action {
    margin-top: 24px;
  }
}

/* phone: the turning art is tiny and sits right next to the text */
@media (max-width: 600px) {
  .how {
    padding: 12px 0 52px;
  }

  .stage__art {
    width: 42%;
  }

  .intro {
    padding-block: 6px;
    padding-inline: 12px 18px;
  }

  .intro__rule {
    width: 34px;
    height: 3px;
    margin-bottom: 12px;
  }

  .intro__title {
    font-size: 17px;
    line-height: 1.6;
  }

  .intro__text {
    display: -webkit-box;
    margin-top: 10px;
    overflow: hidden;
    -webkit-line-clamp: 4;
    -webkit-box-orient: vertical;
    font-size: 12.5px;
    line-height: 1.9;
  }

  .intro__action {
    margin-top: 16px;
  }

  .cta {
    width: 100%;
    padding: 4px;
    padding-inline-start: 14px;
    font-size: 12.5px;
  }

  .cta__label {
    white-space: normal;
    line-height: 1.5;
  }

  .cta__arrow {
    width: 34px;
    height: 34px;
    font-size: 18px;
  }
}
</style>