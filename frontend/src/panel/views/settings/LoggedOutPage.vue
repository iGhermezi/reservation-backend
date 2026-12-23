<script setup>
import { useRouter } from 'vue-router'
import { session } from '../../stores/session.js'
import { t } from '../../i18n.js'
import Logo from '../../components/Logo.vue'

const router = useRouter()
function again() { session.loggedIn = true; router.replace('/') }
</script>

<template>
  <div class="tm-st__bye">
    <section class="tm-empty tm-glass">
      <Logo />
      <h2>{{ t('o.bye') }}</h2>
      <p>{{ t('o.bye.d') }}</p>
      <button class="tm-btn" @click="again">{{ t('o.again') }}</button>
    </section>
  </div>
</template>
