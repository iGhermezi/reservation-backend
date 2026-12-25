<script setup>
import { t } from '../../i18n.js'
import NavIcon from '../../components/layout/NavIcon.vue'
</script>

<template>
  <section class="tm-card tm-glass tm-glow tm-mg">
    <RouterLink to="/settings" class="tm-st__back"><NavIcon name="chevr" />{{ t('common.back') }}</RouterLink>
    <div class="tm-card__head"><h2 class="tm-card__title">{{ t('s.title') }}</h2></div>
    <div class="tm-sec">
      <h3 class="tm-st__h">{{ t('s.pass') }} <small>به‌زودی</small></h3>
    </div>
    <div class="tm-sec">
      <h3 class="tm-st__h">{{ t('s.two') }} <small>به‌زودی</small></h3>
    </div>
  </section>
</template>
