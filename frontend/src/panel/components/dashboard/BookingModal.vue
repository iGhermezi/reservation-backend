<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import * as M from '../../data/bookingsModel.js'
import { weekDays, toMin } from '../../data/scheduleRules.js'
import { monthNames } from '../../data/jalali.js'

const props = defineProps({
  sel: { type: Object, required: true },
  cfg: { type: Object, required: true },
  bookings: { type: Array, required: true },
})
const emit = defineEmits(['close', 'approve', 'reject', 'approveChange', 'rejectChange'])

const { fa, hhmm, jOf, wdOf } = M
const STATUS = (st, item) => M.statusLabel(st, M.depositOf(props.cfg, item ?? one.value?.item ?? session.value?.it?.name))
const isCap = computed(() => props.cfg.model === 'capacity')
const noun = computed(() => (isCap.value ? 'ثبت‌نام' : 'رزرو'))
const askDel = ref(false)

const fmtY = (n) => { const j = jOf(n); return `${fa(j.jd)} ${monthNames[j.jm - 1]} ${fa(j.jy)}` }
const dayLabel = (n) => `${weekDays[wdOf(n)]} ${fmtY(n)}`

const one = computed(() => (props.sel.k === 'b' ? props.bookings.find((x) => x.id === props.sel.id) ?? null : null))
const info = computed(() => {
  const b = one.value
  if (!b) return null
  if (isCap.value) {
    const cl = props.cfg.capacity.classes[b.item]
    return { date: dayLabel(b.dn), time: `${hhmm(toMin(cl.s))} تا ${hhmm(toMin(cl.e))}`, kind: 'کلاس' }
  }
  return { date: dayLabel(b.dn), time: `${hhmm(b.start)} تا ${hhmm(b.end)}`, kind: 'نوبت' }
})

const session = computed(() => {
  if (props.sel.k !== 's') return null
  const it = props.cfg.items.find((i) => i.name === props.sel.item)
  const cl = props.cfg.capacity.classes[it.name]
  const regs = props.bookings.filter((b) => b.item === it.name && b.dn === props.sel.dn)
  const confirmed = regs.filter((x) => x.status === 'confirmed').length
  return {
    it, regs, confirmed, pending: regs.length - confirmed, cap: it.cap, fill: Math.min(1, confirmed / it.cap),
    when: `${dayLabel(props.sel.dn)} · ${hhmm(toMin(cl.s))} تا ${hhmm(toMin(cl.e))}`,
  }
})

function rejectAndClose(id) { emit('close'); emit('reject', id) }

const dlg = ref(null)
const onKey = (e) => { if (e.key === 'Escape') emit('close') }
onMounted(async () => { window.addEventListener('keydown', onKey); await nextTick(); dlg.value?.focus() })
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <Teleport to="body">
    <div v-if="one || session" class="tm-md-back" @click.self="emit('close')">
      <section ref="dlg" class="tm-md" role="dialog" aria-modal="true" tabindex="-1">
        <div class="tm-md__head">
          <h2>{{ session ? `${session.it.name} · ثبت‌نام‌ها` : 'اطلاعات مشتری' }}</h2>
          <button class="tm-md__x" aria-label="بستن" @click="emit('close')">×</button>
        </div>

        <template v-if="one">
          <div class="tm-md__person">
            <i class="tm-md__av">{{ one.client[0] }}</i>
            <div><b>{{ one.client }}</b><small dir="ltr">{{ one.phone }}</small></div>
            <i class="tm-md__pill" :class="M.statusKey(one)">{{ STATUS(M.statusKey(one), one.item) }}</i>
          </div>
          <div class="tm-md__grid">
            <div><span>{{ isCap ? 'کلاس' : 'فعالیت' }}</span><b>{{ one.item }}</b></div>
            <div><span>نوع</span><b>{{ info.kind }}</b></div>
            <div><span>تاریخ</span><b>{{ info.date }}</b></div>
            <div><span>ساعت</span><b>{{ info.time }}</b></div>
          </div>
          <div v-if="one.changeRequest" class="tm-md__chg">
            <b>درخواست تغییر زمان</b>
            <span>{{ dayLabel(one.changeRequest.dn) }} · {{ hhmm(one.changeRequest.start) }} تا {{ hhmm(one.changeRequest.end) }}</span>
            <div class="tm-md__act"><button class="tm-md__ok" @click="emit('approveChange', one.id)">تأیید تغییر</button><button class="tm-md__no plain" @click="emit('rejectChange', one.id)">رد درخواست</button></div>
          </div>
          <template v-if="one.status !== 'cancelled'">
            <div class="tm-md__act">
              <button v-if="one.status === 'pending'" class="tm-md__ok" @click="emit('approve', one.id)">{{ M.depositOf(cfg, one.item) ? 'ثبت پرداخت' : 'تأیید' }}</button>
              <button class="tm-md__no" :class="{ sure: askDel }" @click="askDel ? rejectAndClose(one.id) : (askDel = true)">
                {{ askDel ? 'مطمئنم، حذف شود' : one.status === 'pending' ? 'رد کردن' : 'لغو رزرو' }}
              </button>
            </div>
            <p class="tm-md__note">با رد یا لغو، {{ noun }} از تقویم برداشته می‌شود{{ M.depositOf(cfg, one.item) ? ' و با وضعیت «لغو شده» در مشتریان می‌ماند' : '' }}.</p>
          </template>
          <p v-else class="tm-md__note">این {{ noun }} لغو شده و دیگر روی تقویم نیست.</p>
        </template>

        <template v-else>
          <p class="tm-md__note" style="margin: 0 0 .7rem">{{ session.when }}</p>
          <div class="tm-md__cap">
            <span>{{ fa(session.confirmed) }} از {{ fa(session.cap) }} نفر {{ STATUS('confirmed') }}<template v-if="session.pending"> · {{ fa(session.pending) }} {{ STATUS('pending') }}</template></span>
            <div class="tm-md__bar"><i :style="{ width: session.fill * 100 + '%' }" /></div>
          </div>
          <p v-if="!session.regs.length" class="tm-md__empty">هنوز کسی ثبت‌نام نکرده است.</p>
          <ul v-else class="tm-md__list">
            <li v-for="g in session.regs" :key="g.id">
              <i class="tm-md__av sm">{{ g.client[0] }}</i>
              <span class="tm-md__who"><b>{{ g.client }}</b><small dir="ltr">{{ g.phone }}</small></span>
              <i class="tm-md__pill" :class="M.statusKey(g)">{{ STATUS(M.statusKey(g), g.item) }}</i>
              <button v-if="g.status === 'pending'" class="tm-md__mini ok" @click="emit('approve', g.id)">{{ M.depositOf(cfg, g.item) ? 'ثبت پرداخت' : 'تأیید' }}</button>
              <button class="tm-md__mini no" @click="emit('reject', g.id)">{{ g.status === 'pending' ? 'رد' : 'حذف' }}</button>
            </li>
          </ul>
          <p class="tm-md__note">ردشده‌ها به‌طور کامل حذف می‌شوند.</p>
        </template>
      </section>
    </div>
  </Teleport>
</template>
