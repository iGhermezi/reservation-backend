<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { draft } from '../../stores/setupDraft.js'
import panel from '../../assets/business/cat/panel.webp'
import waves from '../../assets/business/cat/waves.webp'
import car from '../../assets/business/cat/car.webp'
import clinic from '../../assets/business/cat/clinic.webp'
import garage from '../../assets/business/cat/garage.webp'
import house from '../../assets/business/cat/house.webp'
import beauty from '../../assets/business/cat/beauty.webp'
import storage from '../../assets/business/cat/storage.webp'

const router = useRouter()
const steps = ['دسته‌بندی', 'موقعیت مکانی', 'محصولات و خدمات', 'تنظیمات زمان‌بندی', 'قیمت و ظرفیت', 'تصاویر و پروفایل']
const current = 0
const cats = [
  { id: 'car', title: 'اجاره خودرو', sub: 'روزانه یا ساعتی', img: car },
  { id: 'clinic', title: 'پزشکی و درمانی', sub: 'مطب، کلینیک، آزمایشگاه', img: clinic },
  { id: 'garage', title: 'خدمات و تعمیرات', sub: 'تعمیرگاه، سرویس در محل', img: garage },
  { id: 'house', title: 'اقامتگاه و ملک', sub: 'ویلا، سوئیت، آپارتمان', img: house },
  { id: 'beauty', title: 'آرایشی و زیبایی', sub: 'سالن، اسپا، ناخن', img: beauty },
  { id: 'storage', title: 'اجاره کالا و انبار', sub: 'تجهیزات، فضای نگهداری', img: storage, dark: true },
]
const picked = ref('')
const other = ref('')
const fa = (n) => Number(n).toLocaleString('fa-IR')
const ready = computed(() => picked.value && (picked.value !== 'other' || other.value.trim().length > 1))

function tilt(e) {
  const el = e.currentTarget
  const r = el.getBoundingClientRect()
  el.style.setProperty('--rx', `${((e.clientY - r.top) / r.height - 0.5) * -10}deg`)
  el.style.setProperty('--ry', `${((e.clientX - r.left) / r.width - 0.5) * 12}deg`)
}
function reset(e) {
  e.currentTarget.style.setProperty('--rx', '0deg')
  e.currentTarget.style.setProperty('--ry', '0deg')
}
function next() {
  if (!ready.value) return
  draft.category = picked.value
  draft.categoryOther = other.value.trim()
  router.push({ name: 'business-location' })
}
</script>

<template>
  <div class="cs-shell" dir="rtl">
    <div class="cs-frame">
      <div class="cs-stage">
        <aside class="cs-steps">
          <p class="cs-count">{{ fa(current + 1) }} از {{ fa(steps.length) }}</p>
          <ol>
            <li v-for="(s, i) in steps" :key="s" :class="{ on: i === current, done: i < current }" :style="{ '--i': i }">
              <span class="cs-dot"><i v-if="i === current" class="cs-orbit" />{{ fa(i + 1) }}</span>
              <span class="cs-label">{{ s }}</span>
            </li>
          </ol>
        </aside>

        <main class="cs-main">
          <div class="cs-grid" role="radiogroup" aria-label="دسته‌بندی کسب‌وکار">
            <button
              v-for="c in cats" :key="c.id" type="button" role="radio"
              class="cs-card" :class="{ on: picked === c.id, dark: c.dark }"
              :aria-checked="picked === c.id"
              @click="picked = c.id" @pointermove="tilt" @pointerleave="reset"
            >
              <span class="cs-pic"><img :src="c.img" :alt="c.title" draggable="false" /></span>
              <span class="cs-name">{{ c.title }}</span>
              <span class="cs-sub">{{ c.sub }}</span>
              <span class="cs-tick" aria-hidden="true">
                <svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>
              </span>
            </button>
          </div>

          <div class="cs-other" :class="{ on: picked === 'other' }" @click="picked = 'other'">
            <span class="cs-radio" />
            <span>سایر</span>
            <input v-model="other" type="text" placeholder="مثلاً آموزشگاه موسیقی" @focus="picked = 'other'" />
          </div>

          <div class="cs-foot">
            <button type="button" class="cs-back" @click="router.push({ name: 'business-steps', params: { step: 1 } })">بازگشت</button>
            <button type="button" class="cs-next" :disabled="!ready" @click="next">ادامه</button>
          </div>
        </main>

        <section class="cs-photo" :style="{ '--panel': `url(${panel})`, '--waves': `url(${waves})` }">
          <div class="cs-glass">
            <h1>کدام دسته‌بندی انتخاب شماست؟</h1>
            <p>یکی را انتخاب کنید تا فرم‌های بعدی را مخصوص همان کار بچینیم.</p>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<style>
.cs-shell {
  --navy: #16204a; --ink: #0f1633; --gold: #e8b04b; --gold-2: #f7dfa3; --cream: #f6eedd;
  min-height: 100dvh; display: grid; place-items: center;
  padding: calc(var(--header-h) + 1.2rem) clamp(.6rem, 3vw, 2rem) 1.4rem;
  background: #efe6d8; color: #fff; font-family: var(--font-fa);
}
.cs-frame {
  width: min(1180px, 100%); padding: clamp(9px, 1.3vw, 16px); border-radius: 2.4rem;
  background: linear-gradient(180deg, #fbf6ea, var(--cream) 55%, #eee3cd);
  box-shadow: inset 0 2px 0 #fff, 0 0 0 1px rgba(26,32,54,.1), 0 40px 70px -26px rgba(16,24,52,.7);
}
.cs-stage {
  display: grid; grid-template-columns: 13.5rem 1fr 15rem; gap: 1.2rem;
  min-height: clamp(32rem, calc(100dvh - var(--header-h) - 6rem), 44rem);
  padding: 1.2rem; border-radius: 1.8rem;
  background: radial-gradient(50rem 26rem at 90% -10%, rgba(232,176,75,.16), transparent 60%),
    linear-gradient(155deg, #26356a, #1a2548 52%, #121a38);
  box-shadow: inset 0 3px 14px rgba(0,0,0,.5);
}

.cs-steps { padding: 1.4rem .6rem 1rem 0; }
.cs-count { margin: 0 0 1.6rem; color: var(--gold-2); font-size: .85rem; }
.cs-steps ol { list-style: none; margin: 0; padding: 0; }
.cs-steps li { position: relative; display: flex; align-items: center; gap: .8rem; padding-bottom: 2.1rem; color: rgba(225,232,255,.45); font-size: .92rem; }
.cs-steps li:not(:last-child)::after {
  content: ''; position: absolute; right: 1.05rem; top: 2.3rem; bottom: .2rem; width: 2px; border-radius: 2px;
  background: rgba(169,196,255,.16);
}
.cs-steps li.on::after {
  background: linear-gradient(180deg, var(--gold), transparent) 0 0 / 100% 200% no-repeat, rgba(169,196,255,.16);
  animation: cs-flow 2.2s ease-in-out infinite;
}
.cs-dot {
  position: relative; flex: none; width: 2.2rem; height: 2.2rem; display: grid; place-items: center; border-radius: 50%;
  background: rgba(255,255,255,.05); box-shadow: inset 0 0 0 1px rgba(169,196,255,.22); font-size: .85rem;
}
.cs-steps li.on { color: #fff; font-weight: 700; }
.cs-steps li.on .cs-dot { color: var(--ink); background: linear-gradient(160deg, var(--gold-2), var(--gold)); box-shadow: 0 0 18px rgba(232,176,75,.55); }
.cs-orbit {
  position: absolute; inset: -6px; border-radius: 50%;
  background: conic-gradient(from 0deg, transparent 0 70%, var(--gold-2) 92%, transparent);
  -webkit-mask: radial-gradient(circle, transparent 62%, #000 64%); mask: radial-gradient(circle, transparent 62%, #000 64%);
  animation: cs-spin 2.4s linear infinite;
}
.cs-steps li { opacity: 0; animation: cs-rise .5s calc(var(--i) * 90ms + .2s) cubic-bezier(.2,.8,.2,1) forwards; }

.cs-main { display: flex; flex-direction: column; gap: .9rem; min-width: 0; }
.cs-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: .8rem; }
.cs-card {
  --rx: 0deg; --ry: 0deg;
  position: relative; display: grid; justify-items: start; gap: .15rem; padding: .6rem .8rem .8rem; text-align: right;
  border: 0; border-radius: 1.3rem; color: #fff;
  background: linear-gradient(160deg, rgba(255,255,255,.13), rgba(255,255,255,.03));
  box-shadow: inset 0 1px 0 rgba(255,255,255,.25), inset 0 0 0 1px rgba(169,196,255,.16), 0 18px 30px -18px rgba(0,0,0,.8);
  backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
  transform: perspective(700px) rotateX(var(--rx)) rotateY(var(--ry));
  transition: transform .25s ease-out, box-shadow .3s;
}
.cs-pic { width: 100%; height: 6.6rem; display: grid; place-items: center; }
.cs-pic img { max-width: 100%; max-height: 100%; object-fit: contain; filter: drop-shadow(0 14px 12px rgba(0,0,0,.5)); transition: translate .35s cubic-bezier(.2,1.3,.4,1); }
.cs-card.dark .cs-pic img { border-radius: .8rem; -webkit-mask: radial-gradient(closest-side, #000 70%, transparent); mask: radial-gradient(closest-side, #000 70%, transparent); }
.cs-card:hover .cs-pic img { translate: 0 -6px; }
.cs-name { font-weight: 700; font-size: .95rem; }
.cs-sub { font-size: .75rem; color: rgba(210,220,250,.65); }
.cs-tick {
  position: absolute; top: .6rem; left: .6rem; width: 1.6rem; height: 1.6rem; display: grid; place-items: center; border-radius: 50%;
  background: var(--gold); scale: 0; transition: scale .35s cubic-bezier(.2,1.5,.4,1);
}
.cs-tick svg { width: 1rem; fill: none; stroke: var(--ink); stroke-width: 3; stroke-linecap: round; stroke-linejoin: round; }
.cs-card.on { box-shadow: inset 0 1px 0 rgba(255,255,255,.3), inset 0 0 0 1.5px var(--gold), 0 0 26px -6px rgba(232,176,75,.6), 0 18px 30px -18px rgba(0,0,0,.8); }
.cs-card.on .cs-tick { scale: 1; }
.cs-card:focus-visible, .cs-next:focus-visible, .cs-back:focus-visible { outline: 3px solid rgba(232,176,75,.7); outline-offset: 3px; }

.cs-other {
  display: flex; align-items: center; gap: .7rem; padding: .55rem .9rem; border-radius: 1rem; cursor: text;
  background: rgba(255,255,255,.05); box-shadow: inset 0 0 0 1px rgba(169,196,255,.16); transition: box-shadow .3s;
}
.cs-other.on { box-shadow: inset 0 0 0 1.5px var(--gold); }
.cs-radio { width: 1rem; height: 1rem; border-radius: 50%; box-shadow: inset 0 0 0 2px rgba(169,196,255,.4); }
.cs-other.on .cs-radio { box-shadow: inset 0 0 0 2px var(--gold), inset 0 0 0 5px var(--ink), inset 0 0 0 9px var(--gold); }
.cs-other input { flex: 1; min-width: 0; border: 0; outline: 0; background: none; color: #fff; font-size: .9rem; }
.cs-other input::placeholder { color: rgba(210,220,250,.4); }

.cs-foot { margin-top: auto; display: flex; justify-content: space-between; align-items: center; }
.cs-back { border: 0; background: none; color: rgba(210,220,250,.7); font-size: .9rem; }
.cs-next {
  padding: .65rem 2.2rem; border: 0; border-radius: 999px; font-weight: 700; color: var(--ink);
  background: linear-gradient(160deg, var(--gold-2), var(--gold)); box-shadow: 0 10px 20px -10px rgba(232,176,75,.8);
  transition: opacity .3s, translate .2s;
}
.cs-next:disabled { opacity: .35; cursor: not-allowed; }
.cs-next:not(:disabled):hover { translate: 0 -2px; }

.cs-photo {
  position: relative; overflow: hidden; border-radius: 1.4rem; display: flex; align-items: flex-end;
  background: #142350 var(--panel) center / cover;
  box-shadow: 0 0 0 1px rgba(255,244,224,.3), 0 26px 40px -16px rgba(0,0,0,.65);
}
.cs-photo::before {
  content: ''; position: absolute; inset: 0;
  background: var(--waves) center / cover; mix-blend-mode: soft-light; opacity: .55;
}
.cs-glass {
  position: relative; margin: .8rem; padding: 1.1rem 1rem; border-radius: 1.1rem;
  background: rgba(14,22,52,.42); backdrop-filter: blur(16px) saturate(1.2); -webkit-backdrop-filter: blur(16px) saturate(1.2);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.25), inset 0 0 0 1px rgba(255,255,255,.1);
}
.cs-glass h1 { margin: 0 0 .5rem; font-size: 1.25rem; line-height: 1.6; color: var(--gold-2); }
.cs-glass p { margin: 0; font-size: .82rem; line-height: 1.9; color: rgba(235,240,255,.8); }

@keyframes cs-spin { to { rotate: 360deg; } }
@keyframes cs-flow { 0% { background-position: 0 -100%, 0 0; } 100% { background-position: 0 200%, 0 0; } }
@keyframes cs-rise { from { opacity: 0; translate: 12px 0; } to { opacity: 1; translate: 0 0; } }

@media (max-width: 1000px) {
  .cs-stage { grid-template-columns: 1fr; }
  .cs-steps { order: -2; padding: .4rem 0; }
  .cs-steps ol { display: flex; gap: .4rem; }
  .cs-steps li { padding: 0; flex: 1; }
  .cs-steps li::after, .cs-steps li:not(.on) .cs-label { display: none; }
  .cs-count { margin-bottom: .8rem; }
  .cs-photo { order: -1; min-height: 9rem; }
  .cs-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (prefers-reduced-motion: reduce) {
  .cs-orbit, .cs-steps li, .cs-steps li.on::after { animation: none; opacity: 1; }
  .cs-card { transform: none; }
}
</style>
