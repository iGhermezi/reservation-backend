<script setup>
import { ref, computed, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import SetupFrame from '../../components/business/setup/SetupFrame.vue'
import { draft, suggestions as localSuggestions } from '../../stores/setupDraft.js'

const router = useRouter()
const text = ref('')
const open = ref(false)
const active = ref(0)
const box = ref(null)
const suggestions = reactive({ ...localSuggestions })

onMounted(async () => {
  try {
    const r = await fetch('/api/v1/business-categories/')
    if (!r.ok) return
    for (const c of await r.json()) {
      if (c.suggestions?.length) suggestions[c.id] = c.suggestions
    }
  } catch {
   
  }
})
const clean = (s) => s.trim().replace(/\s+/g, ' ')
const has = (s) => draft.items.some((x) => x === clean(s))
const pool = computed(() => (suggestions[draft.category] ?? Object.values(suggestions).flat()).filter((s) => !has(s)))
const options = computed(() => {
  const q = clean(text.value)
  const list = pool.value.filter((s) => !q || s.includes(q)).slice(0, 6).map((s) => ({ label: s, make: false }))
  if (q && !has(q) && !pool.value.includes(q)) list.unshift({ label: q, make: true })
  return list
})
const fa = (n) => Number(n).toLocaleString('fa-IR')

function add(label) {
  const v = clean(label ?? text.value)
  if (!v || v.length > 40 || has(v)) return
  draft.items.push(v)
  text.value = ''
  active.value = 0
}
function remove(i) {
  draft.items.splice(i, 1)
}
function key(e) {
  if (e.key === 'ArrowDown') { e.preventDefault(); open.value = true; active.value = Math.min(active.value + 1, options.value.length - 1) }
  else if (e.key === 'ArrowUp') { e.preventDefault(); active.value = Math.max(active.value - 1, 0) }
  else if (e.key === 'Enter') { e.preventDefault(); add(options.value[active.value]?.label ?? text.value) }
  else if (e.key === 'Escape') open.value = false
  else if (e.key === 'Backspace' && !text.value && draft.items.length) draft.items.pop()
}
function blur(e) {
  if (!box.value?.contains(e.relatedTarget)) open.value = false
}
</script>

<template>
  <SetupFrame :current="2" title="دقیقاً چه چیزی ارائه می‌دهید؟" sub="هر خدمت یا کالایی که نوبت می‌دهید را جدا بنویسید؛ مشتری از همین فهرست انتخاب می‌کند.">
    <div class="sv-head">
      <h2>خدمات و محصولات</h2>
      <span>{{ fa(draft.items.length) }} مورد</span>
    </div>

    <div ref="box" class="sv-box" :class="{ open: open && options.length }" @focusout="blur">
      <div class="sv-input">
        <svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14" /></svg>
        <input
          v-model="text" type="text" maxlength="40" placeholder="مثلاً کوتاهی مو، ویزیت تخصصی…"
          role="combobox" :aria-expanded="open" aria-autocomplete="list"
          @focus="open = true" @input="open = true; active = 0" @keydown="key"
        />
        <button type="button" :disabled="!clean(text)" @click="add()">افزودن</button>
      </div>
      <ul v-if="open && options.length" class="sv-list" role="listbox">
        <li v-for="(o, i) in options" :key="o.label">
          <button type="button" role="option" :aria-selected="i === active" :class="{ on: i === active }" @mouseenter="active = i" @mousedown.prevent="add(o.label)">
            <template v-if="o.make">افزودن «<b>{{ o.label }}</b>»</template>
            <template v-else>{{ o.label }}</template>
          </button>
        </li>
      </ul>
    </div>

    <TransitionGroup v-if="draft.items.length" tag="ul" name="sv" class="sv-chips">
      <li v-for="(it, i) in draft.items" :key="it">
        <span class="sv-num">{{ fa(i + 1) }}</span>
        {{ it }}
        <button type="button" :aria-label="`حذف ${it}`" @click="remove(i)">
          <svg viewBox="0 0 24 24"><path d="M7 7l10 10M17 7L7 17" /></svg>
        </button>
      </li>
    </TransitionGroup>
    <div v-else class="sv-empty">
      <p>هنوز چیزی اضافه نشده.</p>
      <p>هر مورد را جدا بنویسید؛ مثلاً یک آرایشگاه «کوتاهی مو»، «رنگ مو» و «کاشت ناخن» را سه مورد جدا ثبت می‌کند.</p>
    </div>

    <div class="sv-foot">
      <button type="button" class="sv-back" @click="router.push({ name: 'business-location' })">بازگشت</button>
      <button type="button" class="sv-next" :disabled="!draft.items.length" @click="router.push({ name: 'business-schedule' })">ادامه</button>
    </div>
  </SetupFrame>
</template>

<style>
.sv-head { display: flex; align-items: baseline; justify-content: space-between; padding-top: .4rem; }
.sv-head h2 { margin: 0; font-size: 1.05rem; }
.sv-head span { font-size: .8rem; color: var(--gold-2); }

.sv-box { position: relative; z-index: 5; }
.sv-input {
  display: flex; align-items: center; gap: .6rem; padding: .35rem .35rem .35rem .9rem; border-radius: 1.1rem;
  background: rgba(255,255,255,.07); box-shadow: inset 0 0 0 1px rgba(169,196,255,.2); transition: box-shadow .25s, border-radius .2s;
}
.sv-box:focus-within .sv-input { box-shadow: inset 0 0 0 1.5px var(--gold); }
.sv-box.open .sv-input { border-radius: 1.1rem 1.1rem .4rem .4rem; }
.sv-input > svg { width: 1.1rem; flex: none; fill: none; stroke: var(--gold-2); stroke-width: 2; stroke-linecap: round; }
.sv-input input { flex: 1; min-width: 0; padding: .55rem 0; border: 0; outline: 0; background: none; color: #fff; font-size: .92rem; }
.sv-input input::placeholder { color: rgba(210,220,250,.38); }
.sv-input button {
  flex: none; padding: .55rem 1.1rem; border: 0; border-radius: .8rem; font-weight: 700; color: var(--ink);
  background: linear-gradient(160deg, var(--gold-2), var(--gold)); transition: opacity .25s;
}
.sv-input button:disabled { opacity: .3; }

.sv-list {
  position: absolute; inset-inline: 0; top: calc(100% + 4px); margin: 0; padding: .35rem; list-style: none; border-radius: .4rem .4rem 1.1rem 1.1rem;
  background: rgba(22,31,66,.92); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
  box-shadow: inset 0 0 0 1px rgba(169,196,255,.2), 0 24px 40px -18px rgba(0,0,0,.9);
  animation: sv-open .2s ease-out;
}
.sv-list button { width: 100%; padding: .6rem .8rem; border: 0; border-radius: .7rem; text-align: right; background: none; color: rgba(230,236,255,.8); font-size: .88rem; }
.sv-list button.on { background: rgba(232,176,75,.14); color: #fff; }
.sv-list b { color: var(--gold-2); }

.sv-chips { display: flex; flex-wrap: wrap; align-content: flex-start; gap: .55rem; margin: 0; padding: 0; list-style: none; }
.sv-chips li {
  display: flex; align-items: center; gap: .5rem; padding: .4rem .45rem .4rem .5rem; border-radius: 999px; font-size: .88rem;
  background: linear-gradient(160deg, rgba(255,255,255,.13), rgba(255,255,255,.04));
  box-shadow: inset 0 1px 0 rgba(255,255,255,.22), inset 0 0 0 1px rgba(169,196,255,.18), 0 10px 18px -12px rgba(0,0,0,.8);
}
.sv-num { width: 1.5rem; height: 1.5rem; display: grid; place-items: center; border-radius: 50%; font-size: .72rem; color: var(--ink); background: var(--gold-2); }
.sv-chips button { width: 1.5rem; height: 1.5rem; display: grid; place-items: center; border: 0; border-radius: 50%; background: rgba(255,255,255,.08); transition: background .2s; }
.sv-chips button:hover { background: rgba(255,120,120,.3); }
.sv-chips svg { width: .8rem; fill: none; stroke: #fff; stroke-width: 2.4; stroke-linecap: round; }

.sv-empty { padding: 1.4rem; border-radius: 1.2rem; border: 1.5px dashed rgba(169,196,255,.2); color: rgba(210,220,250,.6); font-size: .85rem; line-height: 1.9; }
.sv-empty p { margin: 0; }
.sv-empty p:first-child { color: #fff; margin-bottom: .3rem; }

.sv-enter-from { opacity: 0; scale: .6; }
.sv-leave-to { opacity: 0; scale: .6; }
.sv-enter-active, .sv-leave-active { transition: opacity .3s, scale .35s cubic-bezier(.2,1.4,.4,1); }
.sv-leave-active { position: absolute; }
.sv-move { transition: transform .35s ease; }

.sv-foot { margin-top: auto; display: flex; justify-content: space-between; align-items: center; }
.sv-back { border: 0; background: none; color: rgba(210,220,250,.7); font-size: .9rem; }
.sv-next {
  padding: .65rem 2.2rem; border: 0; border-radius: 999px; font-weight: 700; color: var(--ink);
  background: linear-gradient(160deg, var(--gold-2), var(--gold)); box-shadow: 0 10px 20px -10px rgba(232,176,75,.8); transition: opacity .3s;
}
.sv-next:disabled { opacity: .35; cursor: not-allowed; }
.sv-next:focus-visible, .sv-back:focus-visible, .sv-input button:focus-visible { outline: 3px solid rgba(232,176,75,.7); outline-offset: 3px; }
@keyframes sv-open { from { opacity: 0; translate: 0 -6px; } }
</style>
