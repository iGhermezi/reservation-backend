<script setup>
import { ref, watch } from 'vue'
import PublicPage from './PublicPage.vue'
import { draft } from '../../stores/setupDraft.js'
import { fetchPage } from '../../services/businessApi.js'

const props = defineProps({
  mode: { type: String, default: 'public' },
  slug: { type: String, default: '' },
})

const page = ref(null)
const ready = ref(false)

async function load() {
  ready.value = false
  if (props.mode === 'preview') {
    page.value = draft.profile.slug ? draft : null
  } else {
    try {
      page.value = await fetchPage(props.slug)
    } catch {
      page.value = null
    }
  }
  ready.value = true
}

watch(() => [props.mode, props.slug], load, { immediate: true })
</script>

<template>
  <PublicPage v-if="ready" :key="`${mode}-${slug}`" :mode="mode" :slug="slug" :page="page" />
  <div v-else class="ppl" aria-busy="true" />
</template>

<style scoped>
.ppl {
  min-height: 100dvh;
  background: #efe6d8;
}
</style>
