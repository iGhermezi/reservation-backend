<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import NavIcon from './NavIcon.vue'
import { dashboardApi } from '../../api/dashboardApi.js'
import { toast } from '../../composables/toast.js'
import { num, t } from '../../i18n.js'

const router = useRouter()
const open = ref(false)
const unread = ref(0)
const items = ref([])

const dismissable = computed(() => items.value.filter((n) => n.type === 'cancel' || n.type === 'full'))
const ROUTES = { payment: '/finance', change: '/customers', cancel: '/customers', full: '/calendar' }

async function refresh() {
  const res = await dashboardApi.getNotifications()
  unread.value = res.unread
  items.value = res.items ?? []
}

function toggle() {
  open.value = !open.value
  refresh()
}

async function decide(n, decision) {
  try {
    if (n.type === 'change') await dashboardApi.decideChangeRequest(n.bookingId, decision)
    else if (n.type === 'payment') await dashboardApi.decidePayment(n.paymentId, decision)
    const approved = decision === 'approve'
    toast(n.type === 'payment' ? (approved ? 'پرداخت تأیید شد' : 'رسید رد شد') : approved ? 'تغییر زمان انجام شد' : 'درخواست تغییر رد شد')
    await refresh()
  } catch (e) {
    toast(e.message, 'err')
  }
}

async function openItem(n) {
  open.value = false
  if (dismissable.value.includes(n)) {
    await dashboardApi.markNotificationsRead([n.id])
    await refresh()
  }
  router.push(ROUTES[n.type] ?? '/calendar')
}

async function readAll() {
  await dashboardApi.markNotificationsRead(dismissable.value.map((n) => n.id))
  await refresh()
}

onMounted(refresh)
</script>

<template>
  <div class="tm-notif-wrap">
    <button class="tm-iconbtn tm-glass tm-bell" :aria-expanded="open" :aria-label="unread ? `${t('shell.notif')} (${num(unread)})` : t('shell.notif')" @click="toggle">
      <NavIcon name="bell" /><i v-if="unread" class="tm-dot" />
    </button>

    <section v-if="open" class="tm-notif-pop tm-glass" :aria-label="t('shell.notif')">
      <header>
        <b>{{ t('shell.notif') }}</b>
        <span>{{ num(unread) }} مورد</span>
        <button v-if="dismissable.length" class="tm-notif-clear" @click="readAll">خواندن همه</button>
      </header>
      <p v-if="!items.length" class="tm-note">اعلان تازه‌ای وجود ندارد.</p>

      <div v-for="n in items" :key="n.id" class="tm-notif-item" :class="n.type">
        <button class="tm-notif-main" @click="openItem(n)">
          <b>{{ n.title }}</b>
          <small>{{ n.detail }}</small>
          <template v-if="n.type === 'change'">
            <small v-if="n.current">زمان فعلی: {{ n.current }}</small>
            <small v-if="n.requestedText" class="tm-notif-req">زمان درخواستی: {{ n.requestedText }}</small>
            <small v-else>زمان پیشنهادی ثبت نشده است.</small>
          </template>
        </button>
        <div v-if="n.type === 'change' || n.type === 'payment'" class="tm-notif-actions">
          <button v-if="n.type === 'change'" class="ok" @click="decide(n, 'approve')">تأیید</button>
          <button v-else class="ok" @click="openItem(n)">بررسی</button>
          <button class="no" @click="decide(n, 'reject')">رد</button>
        </div>
      </div>
    </section>
  </div>
</template>
