<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import SetupFrame from '../../components/business/setup/SetupFrame.vue'
import { draft } from '../../stores/setupDraft.js'

const router = useRouter()

const models = [
  { id: 'timed', title: 'زمانی', text: 'برای خدماتی که ساعت مشخص دارند؛ مثل آرایشگر، پزشک و مشاور.' },
  { id: 'range', soon: true, title: 'بازه‌ای', text: 'رزرو در یک بازه‌ی زمانی؛ مثل اجاره‌ی خودرو و تجهیزات. هر مورد می‌تواند ساعتی، روزانه، شبانه، هفتگی یا ماهانه باشد.' },
  { id: 'capacity', title: 'ظرفیت‌محور', text: 'تعداد مشخصی نفر در هر برنامه؛ مثل کلاس‌ها و دوره‌های گروهی.' },
]

const ready = computed(() => !!draft.bookingModel)
if (draft.bookingModel === 'range') draft.bookingModel = ''
function pick(m) {
  if (m.soon) return
  draft.bookingModel = m.id
}
const target = {
  timed: 'business-schedule-timed',
  range: 'business-schedule-units',
  capacity: 'business-schedule-capacity',
}

function next() {
  if (!ready.value) return
  router.push({ name: target[draft.bookingModel] })
}
</script>

<template>
  <SetupFrame
    :current="3"
    title="مشتری‌ها چطور رزرو کنند؟"
    sub="مدل رزرو را متناسب با نوع کارتان انتخاب کنید تا تقویم و فرم‌های بعدی همان‌طور چیده شوند."
  >
    <div class="sm-head">
      <h2>مدل رزرو</h2>
      <span>یک مورد را انتخاب کنید</span>
    </div>

    <div class="sm-list" role="radiogroup" aria-label="مدل رزرو">
      <button
        v-for="m in models" :key="m.id" type="button" role="radio"
        class="sm-card" :class="{ on: draft.bookingModel === m.id, soon: m.soon }"
        :aria-checked="draft.bookingModel === m.id"
        :disabled="m.soon"
        @click="pick(m)"
      >
        <span class="sm-ico" aria-hidden="true">
          <svg v-if="m.id === 'timed'" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="8.5" />
            <path d="M12 7.5V12l3 2" />
          </svg>
          <svg v-else-if="m.id === 'range'" viewBox="0 0 24 24">
            <rect x="4" y="5" width="16" height="15" rx="3.5" />
            <path d="M8.5 3v4M15.5 3v4M4 10h16M8 14h3M13 14h3M8 17h3" />
          </svg>
          <svg v-else viewBox="0 0 24 24">
            <circle cx="9" cy="8.5" r="3" />
            <path d="M3.5 19c.4-3 2.6-5 5.5-5s5.1 2 5.5 5" />
            <circle cx="17" cy="9.5" r="2.3" />
            <path d="M16.6 14.3c2.3.2 3.9 1.7 4.2 4" />
          </svg>
        </span>
        <span class="sm-body">
          <span class="sm-name">{{ m.title }}<em v-if="m.soon" class="sm-soon">به‌زودی</em></span>
          <span class="sm-text">{{ m.text }}</span>
        </span>
        <span class="sm-tick" aria-hidden="true">
          <svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>
        </span>
      </button>
    </div>

    <div class="sm-foot">
      <button type="button" class="sm-back" @click="router.push({ name: 'business-services' })">بازگشت</button>
      <button type="button" class="sm-next" :disabled="!ready" @click="next">ادامه</button>
    </div>
  </SetupFrame>
</template>

<style>
.sm-head { display: flex; align-items: baseline; justify-content: space-between; padding-top: .4rem; }
.sm-head h2 { margin: 0; font-size: 1.05rem; }
.sm-head span { font-size: .8rem; color: var(--gold-2); }

.sm-list { display: grid; gap: .8rem; }
.sm-card {
  position: relative; display: flex; align-items: center; gap: 1rem; padding: .95rem 1rem; text-align: right;
  border: 0; border-radius: 1.2rem; color: #fff;
  background: linear-gradient(160deg, rgba(255,255,255,.12), rgba(255,255,255,.04));
  box-shadow: inset 0 1px 0 rgba(255,255,255,.2), inset 0 0 0 1px rgba(169,196,255,.16), 0 16px 26px -18px rgba(0,0,0,.8);
  transition: box-shadow .3s, background .3s, translate .2s;
}
.sm-card:hover { translate: 0 -2px; }
.sm-card.on {
  background: linear-gradient(160deg, rgba(120,140,215,.3), rgba(255,255,255,.06));
  box-shadow: inset 0 1px 0 rgba(255,255,255,.28), inset 0 0 0 1.5px var(--gold), 0 0 26px -8px rgba(232,176,75,.55), 0 16px 26px -18px rgba(0,0,0,.8);
}

.sm-ico {
  flex: none; width: 3.5rem; height: 3.5rem; display: grid; place-items: center; border-radius: 1rem;
  background: linear-gradient(160deg, rgba(255,255,255,.2), rgba(255,255,255,.07));
  box-shadow: inset 0 1px 0 rgba(255,255,255,.3), inset 0 0 0 1px rgba(255,255,255,.08);
  transition: background .3s;
}
.sm-ico svg { width: 1.7rem; fill: none; stroke: var(--gold-2); stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
.sm-card.on .sm-ico { background: linear-gradient(160deg, rgba(247,223,163,.3), rgba(232,176,75,.1)); }

.sm-body { display: grid; gap: .3rem; min-width: 0; }
.sm-name { font-weight: 700; font-size: 1rem; }
.sm-text { font-size: .8rem; line-height: 1.9; color: rgba(210,220,250,.68); }

.sm-tick {
  position: absolute; top: .55rem; left: .65rem; width: 1.7rem; height: 1.7rem; display: grid; place-items: center; border-radius: 50%;
  background: var(--gold); scale: 0; transition: scale .35s cubic-bezier(.2,1.5,.4,1);
}
.sm-tick svg { width: 1rem; fill: none; stroke: var(--ink); stroke-width: 3; stroke-linecap: round; stroke-linejoin: round; }
.sm-card.on .sm-tick { scale: 1; }

.sm-foot { margin-top: auto; display: flex; justify-content: space-between; align-items: center; }
.sm-back { border: 0; background: none; color: rgba(210,220,250,.7); font-size: .9rem; }
.sm-next {
  padding: .65rem 2.2rem; border: 0; border-radius: 999px; font-weight: 700; color: var(--ink);
  background: linear-gradient(160deg, var(--gold-2), var(--gold)); box-shadow: 0 10px 20px -10px rgba(232,176,75,.8);
  transition: opacity .3s, translate .2s;
}
.sm-next:disabled { opacity: .35; cursor: not-allowed; }
.sm-next:not(:disabled):hover { translate: 0 -2px; }
.sm-card:focus-visible, .sm-next:focus-visible, .sm-back:focus-visible { outline: 3px solid rgba(232,176,75,.7); outline-offset: 3px; }

.sm-card.soon { opacity: .45; cursor: not-allowed; }
.sm-card.soon:hover { translate: none; }
.sm-soon {
  position: absolute; top: .7rem; left: .8rem;
  padding: .15rem .65rem; border-radius: 999px; font-style: normal;
  font-size: .72rem; font-weight: 700; color: var(--ink);
  background: linear-gradient(160deg, var(--gold-2), var(--gold));
  box-shadow: 0 6px 14px -8px rgba(232, 176, 75, .9);
}
@media (max-width: 600px) {
  .sm-card { gap: .75rem; padding: .8rem; }
  .sm-ico { width: 3rem; height: 3rem; }
}
@media (prefers-reduced-motion: reduce) {
  .sm-card:hover, .sm-next:not(:disabled):hover { translate: none; }
}
</style>
