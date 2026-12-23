<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { fa } from '../../data/bookingsModel.js'

const props = defineProps({ value: { type: Number, required: true } })
const shown = ref(0)
let raf = 0

function run(to) {
  cancelAnimationFrame(raf)
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { shown.value = to; return }
  const from = shown.value, t0 = performance.now(), dur = 850
  const step = (now) => {
    const k = Math.min(1, (now - t0) / dur)
    shown.value = Math.round(from + (to - from) * (1 - Math.pow(1 - k, 3)))
    if (k < 1) raf = requestAnimationFrame(step)
  }
  raf = requestAnimationFrame(step)
}
onMounted(() => run(props.value))
watch(() => props.value, run)
onBeforeUnmount(() => cancelAnimationFrame(raf))
</script>

<template>{{ fa(shown) }}</template>
