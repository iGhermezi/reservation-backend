<script setup>
import { computed, onMounted, ref } from 'vue'
import { dashboardApi } from '../../api/dashboardApi.js'
import { t } from '../../i18n.js'
import NavIcon from '../../components/layout/NavIcon.vue'
import LogoutDialog from '../../components/settings/LogoutDialog.vue'

const LINKS = [
  { to: '/settings/personal', icon: 'user', title: 'set.personal' },
  { to: '/settings/security', icon: 'lock', title: 'set.security' },
  { to: '/settings/general', icon: 'sliders', title: 'set.general' },
]

const account = ref(null)
const logoutOpen = ref(false)
const fullName = computed(() => (account.value ? `${account.value.first} ${account.value.last}`.trim() : ''))

onMounted(async () => {
  account.value = await dashboardApi.getAccount()
})
</script>

<template>
  <section class="tm-card tm-glass tm-glow tm-mg">
    <div class="tm-st__me">
      <i class="tm-md__av">{{ fullName[0] ?? '؟' }}</i>
      <div>
        <b>{{ fullName || t('set.noname') }}</b>
        <small v-if="account" dir="ltr">{{ account.mobile }}</small>
      </div>
    </div>

    <nav class="tm-st__grid">
      <RouterLink v-for="link in LINKS" :key="link.to" :to="link.to" class="tm-st__card">
        <i class="tm-st__ic"><NavIcon :name="link.icon" /></i>
        <span><b>{{ t(link.title) }}</b></span>
        <NavIcon name="chevl" class="tm-st__go" />
      </RouterLink>
      <button class="tm-st__card danger" @click="logoutOpen = true">
        <i class="tm-st__ic"><NavIcon name="logout" /></i>
        <span><b>{{ t('set.logout') }}</b></span>
      </button>
    </nav>
  </section>

  <LogoutDialog v-if="logoutOpen" @close="logoutOpen = false" />
</template>
