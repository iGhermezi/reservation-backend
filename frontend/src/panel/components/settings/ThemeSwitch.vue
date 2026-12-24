<script setup>
import { prefs } from '../../stores/prefs.js'
import { toast } from '../../composables/toast.js'
import { t } from '../../i18n.js'
import SkyToggle from '../ui/SkyToggle.vue'

function change(dark) {
  prefs.theme = dark ? 'dark' : 'light'
  toast(t('g.saved'))
}
</script>

<template>
  <SkyToggle :model-value="prefs.theme === 'dark'" :label="t('g.theme')" @update:model-value="change" />
</template>
