<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import NavIcon from './NavIcon.vue'
import SideMenu from './SideMenu.vue'
import NotificationPanel from './NotificationPanel.vue'
import ToastHost from './ToastHost.vue'
import { t } from '../../i18n.js'

const route = useRoute()
const title = computed(() => (route.meta.tkey ? t(route.meta.tkey) : route.meta.title ?? ''))

const query = window.matchMedia('(max-width: 960px)')
const mobile = ref(query.matches)
const open = ref(!query.matches)

function onBreakpoint(e) {
  mobile.value = e.matches
  open.value = !e.matches
}
function onKey(e) {
  if (e.key === 'Escape' && mobile.value) open.value = false
}

onMounted(() => {
  query.addEventListener('change', onBreakpoint)
  window.addEventListener('keydown', onKey)
})
onBeforeUnmount(() => {
  query.removeEventListener('change', onBreakpoint)
  window.removeEventListener('keydown', onKey)
})
watch(() => route.fullPath, () => {
  if (mobile.value) open.value = false
})
</script>

<template>
  <div class="tm-shell" :class="{ 'is-closed': !open }">
    <div v-if="mobile && open" class="tm-scrim" @click="open = false" />
    <SideMenu :open="open" :mobile="mobile" @close="open = false" />
    <ToastHost />

    <div class="tm-main">
      <header class="tm-head">
        <button class="tm-iconbtn tm-glass" :aria-expanded="open" aria-controls="tm-side" :aria-label="t('shell.toggle')" @click="open = !open">
          <NavIcon name="menu" />
        </button>
        <h1>{{ title }}</h1>
        <span class="tm-head__gap" />
        <NotificationPanel />
        <RouterLink to="/settings/personal" class="tm-iconbtn tm-glass" :aria-label="t('shell.account')"><NavIcon name="user" /></RouterLink>
      </header>

      <main class="tm-page">
        <RouterView />
      </main>
    </div>
  </div>
</template>
