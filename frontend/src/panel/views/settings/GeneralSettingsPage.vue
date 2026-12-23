<script setup>
import { t } from '../../i18n.js'
import NavIcon from '../../components/layout/NavIcon.vue'
import SettingRow from '../../components/settings/SettingRow.vue'
import LanguageSwitch from '../../components/settings/LanguageSwitch.vue'
import ThemeSwitch from '../../components/settings/ThemeSwitch.vue'
</script>

<template>
  <section class="tm-card tm-glass tm-glow tm-mg">
    <RouterLink to="/settings" class="tm-st__back"><NavIcon name="chevr" />{{ t('common.back') }}</RouterLink>
    <div class="tm-card__head"><h2 class="tm-card__title">{{ t('g.title') }}</h2></div>

    <SettingRow :title="t('g.lang')"><LanguageSwitch /></SettingRow>
    <SettingRow :title="t('g.theme')"><ThemeSwitch /></SettingRow>
  </section>
</template>
