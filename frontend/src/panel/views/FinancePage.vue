<script setup>
import { computed, onMounted, ref } from 'vue'
import * as M from '../data/bookingsModel.js'
import { cfgFromDraft } from '../data/draftAdapter.js'
import { depositMode } from '../data/bookingsModel.js'
import { dashboardApi } from '../api/dashboardApi.js'
import { toast } from '../composables/toast.js'
import NavIcon from '../components/layout/NavIcon.vue'
import PendingPayments from '../components/finance/PendingPayments.vue'
import TransactionsReport from '../components/finance/TransactionsReport.vue'
import ReceiptModal from '../components/finance/ReceiptModal.vue'

const today = M.todayDn()
const ready = ref(false)
const loadError = ref('')
const raw = ref(null)
const tab = ref('pending')
const sel = ref(0)
const busyId = ref(0)

async function load() {
  try { raw.value = await dashboardApi.getFinance(); ready.value = true }
  catch (e) { console.error(e); loadError.value = e.message }
}
onMounted(load)

const cfg = computed(() => (raw.value ? cfgFromDraft(raw.value.draft) : null))
const active = computed(() => !!cfg.value?.deposit)
const mixed = computed(() => cfg.value && depositMode(cfg.value) === 'mixed')
const payments = computed(() => raw.value?.payments ?? [])
const pendingCount = computed(() => payments.value.filter((p) => p.status === 'pending').length)
const selected = computed(() => payments.value.find((p) => p.id === sel.value) ?? null)

async function decide(id, decision, reason = '', amount = 0) {
  busyId.value = id
  try {
    await dashboardApi.decidePayment(id, decision, reason, amount)
    toast(decision === 'approve' ? 'پرداخت تأیید شد و رزرو تکمیل شد' : 'رسید رد شد')
    sel.value = 0
    await load()
  } catch (e) { toast(e.message, 'err'); await load() } finally { busyId.value = 0 }
}
const approve = (id, amount) => decide(id, 'approve', '', amount)
const reject = (id, reason) => decide(id, 'reject', reason)
</script>

<template>
  <p v-if="!ready" class="tm-load">{{ loadError || 'در حال دریافت اطلاعات…' }}</p>

  <section v-else-if="!active" class="tm-empty tm-glass">
    <NavIcon name="card" />
    <h2>بخش بیعانه فعال نیست</h2>
    <p>هیچ‌کدام از فعالیت‌های شما بیعانه نمی‌گیرد. برای فعال شدن این بخش، در «فعالیت‌ها و موارد قابل رزرو» برای فعالیت مورد نظر بیعانه تعیین کنید.</p>
    <RouterLink to="/page-settings" class="tm-btn">رفتن به تنظیمات صفحه</RouterLink>
  </section>

  <section v-else class="tm-card tm-glass tm-glow tm-mg">
    <div class="tm-card__head">
      <div class="tm-tabs" role="tablist">
        <button class="tm-tab" :class="{ on: tab === 'pending' }" role="tab" :aria-selected="tab === 'pending'" @click="tab = 'pending'">
          <NavIcon name="clock" />پرداخت‌های در انتظار تأیید<em v-if="pendingCount">{{ M.fa(pendingCount) }}</em>
        </button>
        <button class="tm-tab" :class="{ on: tab === 'report' }" role="tab" :aria-selected="tab === 'report'" @click="tab = 'report'">
          <NavIcon name="list" />گزارش تراکنش‌ها
        </button>
      </div>
    </div>

    <p v-if="mixed" class="tm-fl__info">فقط فعالیت‌هایی که بیعانه می‌گیرند در این بخش نمایش داده می‌شوند.</p>

    <PendingPayments v-if="tab === 'pending'" :payments="payments" :busy-id="busyId" @open="(id) => (sel = id)" @approve="approve" @reject="reject" />
    <TransactionsReport v-else :cfg="cfg" :payments="payments" :today="today" @open="(id) => (sel = id)" />
  </section>

  <ReceiptModal v-if="selected" :p="selected" :busy="busyId === selected.id" @close="sel = 0" @approve="approve" @reject="reject" />
</template>
