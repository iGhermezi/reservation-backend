<script setup>
import panel from '../../../assets/business/cat/panel.webp'
import waves from '../../../assets/business/cat/waves.webp'

defineProps({
  current: { type: Number, default: 0 },
  title: { type: String, default: '' },
  sub: { type: String, default: '' },
})
const steps = ['دسته‌بندی', 'موقعیت مکانی', 'محصولات و خدمات', 'تنظیمات زمان‌بندی', 'قیمت و ظرفیت', 'تصاویر و پروفایل']
const fa = (n) => Number(n).toLocaleString('fa-IR')
</script>

<template>
  <div class="sx-shell" dir="rtl">
    <div class="sx-frame">
      <div class="sx-stage">
        <aside class="sx-steps">
          <p class="sx-count">{{ fa(current + 1) }} از {{ fa(steps.length) }}</p>
          <ol>
            <li v-for="(s, i) in steps" :key="s" :class="{ on: i === current, done: i < current }" :style="{ '--i': i }">
              <span class="sx-dot">
                <i v-if="i === current" class="sx-orbit" />
                <svg v-if="i < current" viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>
                <template v-else>{{ fa(i + 1) }}</template>
              </span>
              <span class="sx-label">{{ s }}</span>
            </li>
          </ol>
        </aside>

        <main class="sx-main"><slot /></main>

        <section class="sx-photo" :style="{ '--panel': `url(${panel})`, '--waves': `url(${waves})` }">
          <div class="sx-glass">
            <h1>{{ title }}</h1>
            <p v-if="sub">{{ sub }}</p>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<style>
.sx-shell {
  --ink: #0f1633; --gold: #e8b04b; --gold-2: #f7dfa3; --cream: #f6eedd;
  min-height: 100dvh; display: grid; place-items: center;
  padding: calc(var(--header-h) + 1.2rem) clamp(.6rem, 3vw, 2rem) 1.4rem;
  background: #efe6d8; color: #fff; font-family: var(--font-fa);
}
.sx-frame {
  width: min(1180px, 100%); padding: clamp(9px, 1.3vw, 16px); border-radius: 2.4rem;
  background: linear-gradient(180deg, #fbf6ea, var(--cream) 55%, #eee3cd);
  box-shadow: inset 0 2px 0 #fff, 0 0 0 1px rgba(26,32,54,.1), 0 40px 70px -26px rgba(16,24,52,.7);
}
.sx-stage {
  display: grid; grid-template-columns: 13.5rem 1fr 15rem; gap: 1.2rem;
  min-height: clamp(32rem, calc(100dvh - var(--header-h) - 6rem), 44rem);
  padding: 1.2rem; border-radius: 1.8rem;
  background: radial-gradient(50rem 26rem at 90% -10%, rgba(232,176,75,.16), transparent 60%),
    linear-gradient(155deg, #26356a, #1a2548 52%, #121a38);
  box-shadow: inset 0 3px 14px rgba(0,0,0,.5);
}
.sx-steps { padding: 1.4rem .6rem 1rem 0; }
.sx-count { margin: 0 0 1.6rem; color: var(--gold-2); font-size: .85rem; }
.sx-steps ol { list-style: none; margin: 0; padding: 0; }
.sx-steps li {
  position: relative; display: flex; align-items: center; gap: .8rem; padding-bottom: 2.1rem;
  color: rgba(225,232,255,.45); font-size: .92rem;
  opacity: 0; animation: sx-rise .5s calc(var(--i) * 90ms + .2s) cubic-bezier(.2,.8,.2,1) forwards;
}
.sx-steps li:not(:last-child)::after {
  content: ''; position: absolute; right: 1.05rem; top: 2.3rem; bottom: .2rem; width: 2px; border-radius: 2px;
  background: rgba(169,196,255,.16);
}
.sx-steps li.done::after { background: rgba(232,176,75,.55); }
.sx-steps li.on::after {
  background: linear-gradient(180deg, var(--gold), transparent) 0 0 / 100% 200% no-repeat, rgba(169,196,255,.16);
  animation: sx-flow 2.2s ease-in-out infinite;
}
.sx-dot {
  position: relative; flex: none; width: 2.2rem; height: 2.2rem; display: grid; place-items: center; border-radius: 50%;
  background: rgba(255,255,255,.05); box-shadow: inset 0 0 0 1px rgba(169,196,255,.22); font-size: .85rem;
}
.sx-dot svg { width: 1rem; fill: none; stroke: var(--gold); stroke-width: 3; stroke-linecap: round; stroke-linejoin: round; }
.sx-steps li.done { color: rgba(247,223,163,.75); }
.sx-steps li.done .sx-dot { box-shadow: inset 0 0 0 1.5px rgba(232,176,75,.6); }
.sx-steps li.on { color: #fff; font-weight: 700; }
.sx-steps li.on .sx-dot { color: var(--ink); background: linear-gradient(160deg, var(--gold-2), var(--gold)); box-shadow: 0 0 18px rgba(232,176,75,.55); }
.sx-orbit {
  position: absolute; inset: -6px; border-radius: 50%;
  background: conic-gradient(from 0deg, transparent 0 70%, var(--gold-2) 92%, transparent);
  -webkit-mask: radial-gradient(circle, transparent 62%, #000 64%); mask: radial-gradient(circle, transparent 62%, #000 64%);
  animation: sx-spin 2.4s linear infinite;
}
.sx-main { display: flex; flex-direction: column; gap: .9rem; min-width: 0; }
.sx-photo {
  position: relative; overflow: hidden; border-radius: 1.4rem; display: flex; align-items: flex-end;
  background: #142350 var(--panel) center / cover;
  box-shadow: 0 0 0 1px rgba(255,244,224,.3), 0 26px 40px -16px rgba(0,0,0,.65);
}
.sx-photo::before { content: ''; position: absolute; inset: 0; background: var(--waves) center / cover; mix-blend-mode: soft-light; opacity: .35; }
.sx-glass {
  position: relative; margin: .8rem; padding: 1.1rem 1rem; border-radius: 1.1rem;
  background: rgba(14,22,52,.42); backdrop-filter: blur(16px) saturate(1.2); -webkit-backdrop-filter: blur(16px) saturate(1.2);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.25), inset 0 0 0 1px rgba(255,255,255,.1);
}
.sx-glass h1 { margin: 0 0 .5rem; font-size: 1.25rem; line-height: 1.6; color: var(--gold-2); }
.sx-glass p { margin: 0; font-size: .82rem; line-height: 1.9; color: rgba(235,240,255,.8); }

@keyframes sx-spin { to { rotate: 360deg; } }
@keyframes sx-flow { 0% { background-position: 0 -100%, 0 0; } 100% { background-position: 0 200%, 0 0; } }
@keyframes sx-rise { from { opacity: 0; translate: 12px 0; } to { opacity: 1; translate: 0 0; } }

@media (max-width: 1000px) {
  .sx-stage { grid-template-columns: 1fr; }
  .sx-steps { order: -2; padding: .4rem 0; }
  .sx-steps ol { display: flex; gap: .4rem; }
  .sx-steps li { padding: 0; flex: 1; }
  .sx-steps li::after, .sx-steps li:not(.on) .sx-label { display: none; }
  .sx-count { margin-bottom: .8rem; }
  .sx-photo { order: -1; min-height: 9rem; }
}
@media (prefers-reduced-motion: reduce) {
  .sx-orbit, .sx-steps li, .sx-steps li.on::after { animation: none; opacity: 1; }
}
</style>
