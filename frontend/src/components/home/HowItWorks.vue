<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { slides } from '../../data/showcaseSlides'
import ShowcaseArt from './ShowcaseArt.vue'

const interval = 4800 // ms between automatic changes

// Only ever goes up: every change is one more counter-clockwise step on the circle.
const turn = ref(0)
const inView = ref(false)
const stage = ref(null)

const active = computed(() => ((turn.value % slides.length) + slides.length) % slides.length)
const current = computed(() => slides[active.value])

const stageStyle = computed(() => ({
  '--panel': current.value.panel,
  '--glow': current.value.glow,
  '--title': current.value.title
}))

let observer = null
let timer = null

onMounted(() => {
  observer = new IntersectionObserver(
    ([entry]) => {
      inView.value = entry.isIntersecting
    },
    { threshold: 0.2 }
  )
  observer.observe(stage.value)

  // automatic: waits only while the section is off-screen or the tab is hidden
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
  <section id="how" class="how" aria-label="چطور کار می‌کند">
    <div ref="stage" class="stage" :style="stageStyle">
      <ShowcaseArt class="stage__art" :slides="slides" :turn="turn" />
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

/* nothing but the shape: it runs straight to the right edge of the page */
.stage {
  display: flex;
}

.stage__art {
  width: min(62%, 1100px);
}

@media (max-width: 900px) {
  .how {
    padding: 0 0 64px;
  }

  .stage__art {
    width: 100%;
  }
}
</style>
