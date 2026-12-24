<script setup>
import { prefs } from '../../stores/prefs.js'
import { t } from '../../i18n.js'
</script>

<template>
  <div class="tm-seg" role="radiogroup" :aria-label="t('g.lang')">
    <button role="radio" :aria-checked="prefs.lang === 'fa'" :class="{ on: prefs.lang === 'fa' }">{{ t('g.fa') }}</button>
    <button role="radio" aria-disabled="true" disabled class="tm-lang-soon">{{ t('g.en') }} <small>به‌زودی</small></button>
  </div>
</template>
