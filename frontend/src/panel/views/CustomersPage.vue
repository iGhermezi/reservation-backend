<script setup>
import { computed, onMounted, ref } from 'vue'
import * as M from '../data/bookingsModel.js'
import { cfgFromDraft } from '../data/draftAdapter.js'
import { dashboardApi } from '../api/dashboardApi.js'
import { toast } from '../composables/toast.js'
import BookingModal from '../components/dashboard/BookingModal.vue'
import BookingList from '../components/bookings/BookingList.vue'

const today = M.todayDn()
const ready = ref(false)
const loadError = ref('')
const raw = ref(null)
const sel = ref(null)

async function load() {
  try { raw.value = await dashboardApi.getState(); ready.value = true }
  catch (e) { console.error(e); loadError.value = e.message }
}
onMounted(load)

const cfg = computed(() => (raw.value ? cfgFromDraft(raw.value.draft) : null))

const all = computed(() => (raw.value ? [...raw.value.bookings, ...raw.value.cancelled] : []))
const pending = computed(() => (raw.value ? raw.value.bookings.filter((b) => b.status === 'pending' && b.dn >= today).length : 0))

async function approve(id) { const dep = M.depositOf(cfg.value, all.value.find((b) => b.id === id)?.item); await dashboardApi.setStatus(id, 'confirmed'); toast(dep ? 'پرداخت ثبت شد' : 'تأیید شد'); await load() }
async function approveChange(id) { try { await dashboardApi.decideChangeRequest(id, 'approve'); toast('زمان رزرو تغییر کرد') } catch (e) { toast(e.message, 'err') } await load() }
async function rejectChange(id) { try { await dashboardApi.decideChangeRequest(id, 'reject'); toast('درخواست تغییر رد شد') } catch (e) { toast(e.message, 'err') } await load() }
async function reject(id) { const dep = M.depositOf(cfg.value, all.value.find((b) => b.id === id)?.item); await dashboardApi.cancelBooking(id); toast(dep ? 'لغو شد' : 'حذف شد'); await load() }
</script>

<template>
  <p v-if="!ready" class="tm-load">{{ loadError || 'در حال دریافت اطلاعات…' }}</p>

  <section v-else class="tm-card tm-glass tm-glow tm-mg">
    <div class="tm-card__head">
      <h2 class="tm-card__title">
        مشتریان
        <em v-if="pending" title="در انتظار تأیید یا پرداخت">{{ M.fa(pending) }}</em>
      </h2>
    </div>
    <BookingList :cfg="cfg" :bookings="all" :today="today" @open="(id) => (sel = { k: 'b', id })" @approve="approve" @reject="reject" @approve-change="approveChange" @reject-change="rejectChange" />
  </section>

  <BookingModal v-if="sel" :sel="sel" :cfg="cfg" :bookings="all" @close="sel = null" @approve="approve" @reject="reject" @approve-change="(id) => { sel = null; approveChange(id) }" @reject-change="(id) => { sel = null; rejectChange(id) }" />
</template>
