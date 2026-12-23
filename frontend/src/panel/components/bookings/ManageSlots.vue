<script setup>
import { computed, ref } from 'vue'
import * as M from '../../data/bookingsModel.js'
import { weekDays } from '../../data/scheduleRules.js'
import { monthNames } from '../../data/jalali.js'
import { capSession, dayOff, timedOn, wholeDayClosure } from '../../data/schedule.js'
import { dashboardApi } from '../../api/dashboardApi.js'
import { toast } from '../../composables/toast.js'
import YearCalendar from '../dashboard/YearCalendar.vue'
import ManualBookingModal from './ManualBookingModal.vue'
import MoveBookingModal from './MoveBookingModal.vue'
import NavIcon from '../layout/NavIcon.vue'

const props = defineProps({ state: { type: Object, required: true }, today: { type: Number, required: true } })
const emit = defineEmits(['changed'])
const { fa, hhmm, jOf, wdOf } = M

const cfg = computed(() => props.state.cfg)
const isCap = computed(() => cfg.value.model === 'capacity')
const supported = computed(() => cfg.value.model !== 'range')
const noun = computed(() => (isCap.value ? 'ثبت‌نام' : 'نوبت'))

const day = ref(props.today)
const service = ref('')
const calOpen = ref(false)
const adding = ref(null)
const moving = ref(null)
const askId = ref(0)

const label = computed(() => { const j = jOf(day.value); return `${weekDays[wdOf(day.value)]} ${fa(j.jd)} ${monthNames[j.jm - 1]} ${fa(j.jy)}` })
const step = (n) => { if (day.value + n >= props.today) { day.value += n; askId.value = 0 } }
const colorOf = (name) => cfg.value.items.find((i) => i.name === name)?.color
const shownItems = computed(() => cfg.value.items.filter((i) => !service.value || i.name === service.value))

const off = computed(() => !isCap.value && dayOff(cfg.value, props.state.closures, day.value, props.state.days))
const offNote = computed(() => (wholeDayClosure(props.state.closures, day.value)?.reason ? `تعطیل · ${wholeDayClosure(props.state.closures, day.value).reason}` : 'این روز تعطیل است.'))
const hours = computed(() => { if (cfg.value.model !== 'timed' || off.value) return ''; const t = timedOn(cfg.value, props.state.days, day.value); return `${M.fa(t.start)} تا ${M.fa(t.end)}` })

const list = computed(() => props.state.bookings.filter((x) => x.dn === day.value && (!service.value || x.item === service.value)).sort((a, z) => a.start - z.start || a.id - z.id))

const sessions = computed(() => shownItems.value.map((it) => ({ it, s: capSession(props.state, it.name, day.value) })).filter((x) => x.s).sort((a, z) => a.s.start - z.s.start))

const addItem = computed(() => service.value || cfg.value.items[0]?.name)
const canAdd = computed(() => day.value >= props.today)

async function remove(id, item) {
  if (askId.value !== id) { askId.value = id; return }
  askId.value = 0
  await dashboardApi.cancelBooking(id)
  toast(M.depositOf(cfg.value, item) ? `${noun.value} لغو شد` : `${noun.value} حذف شد`)
  emit('changed')
}
const afterAdd = () => { adding.value = null; emit('changed') }
const afterMove = () => { moving.value = null; emit('changed') }
</script>

<template>
  <div class="tm-sl">
    <p v-if="!supported" class="tm-note-box">رزرو بازه‌ای نوبت دستی ندارد؛ این بخش برای نوبت ثابت، رزرو بر اساس مدت فعالیت و کسب‌وکارهای ظرفیت‌محور است.</p>

    <template v-else>
      <div class="tm-sl__bar">
        <div class="tm-datebar">
          <button class="tm-datebar__arrow" aria-label="روز قبل" :disabled="day <= today" @click="step(-1)"><NavIcon name="chevr" /></button>
          <button class="tm-datebar__date" aria-haspopup="dialog" @click="calOpen = true"><NavIcon name="calendar" /><span>{{ label }}</span></button>
          <button class="tm-datebar__arrow" aria-label="روز بعد" @click="step(1)"><NavIcon name="chevl" /></button>
          <button v-if="day !== today" class="tm-datebar__today" @click="day = today">امروز</button>
        </div>
        <button class="tm-btn tm-btn--row" :disabled="!canAdd" @click="adding = { item: addItem, dn: day }"><NavIcon name="plus" />{{ isCap ? 'ثبت‌نام دستی' : 'نوبت دستی' }}</button>
      </div>

      <div class="tm-chips" role="group" :aria-label="isCap ? 'فیلتر کلاس‌ها' : 'فیلتر فعالیت‌ها'">
        <button class="tm-chip" :class="{ on: !service }" @click="service = ''">{{ isCap ? 'همه‌ی کلاس‌ها' : 'همه‌ی فعالیت‌ها' }}</button>
        <button v-for="it in cfg.items" :key="it.name" class="tm-chip" :class="{ on: service === it.name }" @click="service = service === it.name ? '' : it.name">{{ it.name }}<i :style="{ background: it.color }" /></button>
      </div>

      <p v-if="off" class="tm-fl__none">{{ offNote }}<template v-if="list.length"> {{ fa(list.length) }} نوبت از قبل در این روز مانده است.</template></p>
      <p v-else-if="hours" class="tm-bl__count">ساعت کاری این روز: {{ hours }}</p>

      <template v-if="isCap">
        <p v-if="!sessions.length" class="tm-bl__empty">در این روز کلاسی برگزار نمی‌شود.</p>
        <section v-for="{ it, s } in sessions" :key="it.name" class="tm-grp">
          <h3>
            <i class="tm-sl__dot" :style="{ background: it.color }" /><span>{{ it.name }}</span>
            <em v-if="s.closed" class="tm-sl__bad">لغو شده</em>
            <small>{{ hhmm(s.start) }} تا {{ hhmm(s.end) }} · {{ fa(s.taken) }} از {{ fa(s.cap) }}</small>
            <button v-if="canAdd && !s.closed" class="tm-md__mini ok" :disabled="!s.free" @click="adding = { item: it.name, dn: day }"><NavIcon name="plus" />{{ s.free ? 'ثبت‌نام' : 'تکمیل' }}</button>
          </h3>
          <p v-if="!s.regs.length" class="tm-lst__empty">هنوز کسی ثبت‌نام نکرده است.</p>
          <article v-for="g in s.regs" :key="g.id" class="tm-row tm-sl__row">
            <div class="tm-sl__main">
              <i class="tm-md__av sm">{{ g.client[0] }}</i>
              <span class="tm-row__who"><b>{{ g.client }}<em v-if="g.manual" class="tm-row__tag">دستی</em></b><small dir="ltr">{{ g.phone }}</small></span>
              <i class="tm-md__pill" :class="M.statusKey(g)">{{ M.statusLabel(M.statusKey(g), M.depositOf(cfg, g.item)) }}</i>
            </div>
            <div class="tm-row__act">
              <button class="tm-md__mini" @click="moving = g"><NavIcon name="swap" />جابه‌جایی</button>
              <button class="tm-md__mini no" :class="{ sure: askId === g.id }" :aria-label="`حذف ${noun}`" @click="remove(g.id, g.item)"><NavIcon v-if="askId !== g.id" name="trash" /><template v-else>مطمئنم؟</template></button>
            </div>
          </article>
        </section>
      </template>

      <template v-else>
        <p v-if="!list.length && !off" class="tm-bl__empty">در این روز نوبتی ثبت نشده است.</p>
        <section v-if="list.length" class="tm-grp">
          <h3><span>نوبت‌های این روز</span><small>{{ fa(list.length) }} نوبت</small></h3>
          <article v-for="b in list" :key="b.id" class="tm-row tm-sl__row">
            <div class="tm-sl__main">
              <span class="tm-sl__time">{{ hhmm(b.start) }}<small>تا {{ hhmm(b.end) }}</small></span>
              <span class="tm-row__who"><b>{{ b.client }}<em v-if="b.manual" class="tm-row__tag">دستی</em></b><small dir="ltr">{{ b.phone }}</small></span>
              <span class="tm-row__svc"><i :style="{ background: colorOf(b.item) }" />{{ b.item }}</span>
              <i class="tm-md__pill" :class="M.statusKey(b)">{{ M.statusLabel(M.statusKey(b), M.depositOf(cfg, b.item)) }}</i>
            </div>
            <div class="tm-row__act">
              <button class="tm-md__mini" @click="moving = b"><NavIcon name="swap" />جابه‌جایی</button>
              <button class="tm-md__mini no" :class="{ sure: askId === b.id }" :aria-label="`حذف ${noun}`" @click="remove(b.id, b.item)"><NavIcon v-if="askId !== b.id" name="trash" /><template v-else>مطمئنم؟</template></button>
            </div>
          </article>
        </section>
      </template>
    </template>

    <YearCalendar v-if="calOpen" :selected="day" :today="today" :min="today" @select="(d) => { day = d; calOpen = false; askId = 0 }" @close="calOpen = false" />
    <ManualBookingModal v-if="adding" :state="state" :today="today" :item="adding.item" :dn="adding.dn" @close="adding = null" @saved="afterAdd" />
    <MoveBookingModal v-if="moving" :state="state" :booking="moving" :today="today" @close="moving = null" @moved="afterMove" />
  </div>
</template>
