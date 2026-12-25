<script setup>
import { t } from '../../i18n.js'
import NavIcon from '../../components/layout/NavIcon.vue'
import OwnerInfoForm from '../../components/settings/OwnerInfoForm.vue'
</script>

<template>
  <section class="tm-card tm-glass tm-glow tm-mg">
    <RouterLink to="/settings" class="tm-st__back"><NavIcon name="chevr" />{{ t('common.back') }}</RouterLink>
    <div class="tm-card__head"><h2 class="tm-card__title">{{ t('p.title') }}</h2></div>
    <p class="tm-note">ویرایش اطلاعات حساب: به‌زودی</p>
  </section>
  <OwnerInfoForm />
</template>
