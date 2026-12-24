<script setup>
import { nextTick, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { dashboardApi } from '../../api/dashboardApi.js'
import { session } from '../../stores/session.js'
import { t } from '../../i18n.js'

const emit = defineEmits(['close'])
const router = useRouter()
const dialog = ref(null)
const busy = ref(false)

onMounted(async () => {
  await nextTick()
  dialog.value?.focus()
})

async function logout() {
  busy.value = true
  await dashboardApi.logout()
  session.loggedIn = false
  emit('close')
  router.push({ name: 'loggedout' })
}
</script>

<template>
  <Teleport to="body">
    <div class="tm-md-back" @click.self="emit('close')" @keydown.esc="emit('close')">
      <section ref="dialog" class="tm-md tm-st__ask" role="alertdialog" aria-modal="true" tabindex="-1">
        <div class="tm-md__head">
          <h2>{{ t('o.title') }}</h2>
          <button class="tm-md__x" :aria-label="t('common.close')" @click="emit('close')">×</button>
        </div>
        <p class="tm-st__askp"><b>{{ t('o.ask') }}</b><br />{{ t('o.d') }}</p>
        <div class="tm-md__act">
          <button class="tm-md__no sure" :disabled="busy" @click="logout">{{ t('o.yes') }}</button>
          <button class="tm-md__no plain" :disabled="busy" @click="emit('close')">{{ t('o.no') }}</button>
        </div>
      </section>
    </div>
  </Teleport>
</template>
