<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import BookingBox from '../../components/business/public/BookingBox.vue'
import { UNITS, weekDays } from '../../data/scheduleRules.js'
import '../../components/business/public/public.css'
import StarRating from '../../components/business/public/StarRating.vue'
import AppHeader from '../../components/layout/header/AppHeader.vue'
const props = defineProps({
  mode: { type: String, default: 'public' },
  slug: { type: String, default: '' },
  page: { type: Object, default: null },
})
const router = useRouter()

const page = props.page
const pf = page?.profile
const fa = (n) => Number(n).toLocaleString('fa-IR')
const fd = (v) => String(v).replace(/\d/g, (d) => '۰۱۲۳۴۵۶۷۸۹'[d])
const money = (n) => `${fa(n)} تومان`

const CATS = { car: 'اجاره خودرو', clinic: 'پزشکی و درمانی', garage: 'خدمات و تعمیرات', house: 'اقامتگاه و ملک', beauty: 'آرایشی و زیبایی', storage: 'اجاره کالا و انبار' }
const catName = page ? CATS[page.category] || page.categoryOther : ''
const loc = page?.location
const MODES = { onsite: 'حضوری', remote: 'دورکاری', both: 'حضوری و دورکاری' }

const accent = pf?.color || '#e8b04b'
const ink = (() => {
  const n = parseInt(accent.slice(1), 16)
  const l = (0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255
  return l > 0.58 ? '#0f1633' : '#ffffff'
})()

const IC = {
  phone: 'M5 4h4l2 5-2.5 1.5a11 11 0 005 5L15 13l5 2v4a2 2 0 01-2 2A16 16 0 013 6a2 2 0 012-2z',
  whatsapp: 'M4 20l1.3-4A8 8 0 1112 20a8 8 0 01-3.6-.9L4 20z',
  telegram: 'M21 4L3 11l7 2.5L12.5 21 21 4zM10 13.5L21 4',
  instagram: 'M7 3h10a4 4 0 014 4v10a4 4 0 01-4 4H7a4 4 0 01-4-4V7a4 4 0 014-4zM12 8a4 4 0 100 8 4 4 0 000-8zM17.5 6.5h.01',
  website: 'M12 3a9 9 0 100 18 9 9 0 000-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18',
  email: 'M3 6h18v12H3zM3 7l9 7 9-7',
  pin: 'M12 21s7-6 7-11a7 7 0 10-14 0c0 5 7 11 7 11zM12 7.5a2.5 2.5 0 100 5 2.5 2.5 0 000-5z',
}
const user = (v) => v.trim().replace(/^@/, '')
const intl = (v) => '98' + String(v).replace(/[۰-۹]/g, (c) => '۰۱۲۳۴۵۶۷۸۹'.indexOf(c)).replace(/\D/g, '').replace(/^98/, '').replace(/^0/, '')
const CONTACTS = [
  ['phone', 'تلفن', (v) => `tel:${v}`, (v) => fd(v)],
  ['whatsapp', 'واتس‌اپ', (v) => `https://wa.me/${intl(v)}`, (v) => fd(v)],
  ['telegram', 'تلگرام', (v) => `https://t.me/${user(v)}`, (v) => `@${user(v)}`],
  ['instagram', 'اینستاگرام', (v) => `https://instagram.com/${user(v)}`, (v) => `@${user(v)}`],
  ['website', 'وب‌سایت', (v) => (/^https?:/.test(v) ? v : `https://${v}`), (v) => v.replace(/^https?:\/\//, '')],
  ['email', 'ایمیل', (v) => `mailto:${v}`, (v) => v],
]
const contacts = computed(() => CONTACTS.filter(([k]) => pf?.contacts[k]?.trim()).map(([k, l, href, show]) => ({ k, l, href: href(pf.contacts[k].trim()), v: show(pf.contacts[k].trim()) })))

const OWN = [['name', 'نام'], ['bio', 'بیوگرافی'], ['edu', 'تحصیلات'], ['exp', 'سابقه‌ی کار'], ['license', 'پروانه / مجوز'], ['phone', 'شماره‌ی تماس'], ['email', 'ایمیل']]
const owner = computed(() => OWN.filter(([k]) => pf?.owner[k].on && pf.owner[k].v?.trim()).map(([k, l]) => ({ k, l, v: pf.owner[k].v.trim() })))
const ownerPhoto = computed(() => (pf?.owner.photo.on ? pf.owner.photo.v : null))
const hasOwner = computed(() => owner.value.length || ownerPhoto.value)

const tags = [catName, loc?.city || loc?.province, MODES[loc?.mode]].filter(Boolean)

const model = page?.bookingModel
function sub(n) {
  if (model === 'timed') return `مدت هر نوبت: ${fa((page.timed.mode === 'fixed' ? page.timed.slotDur : page.timed.dur[n]) || 30)} دقیقه`
  if (model === 'capacity') {
    const c = page.capacity.classes[n]
    return c ? `${c.d.map((j) => weekDays[j]).join('، ')} · ${fd(c.s)} تا ${fd(c.e)}` : ''
  }
  const u = UNITS.filter((x) => (page.range.units[n] ?? []).includes(x.id)).map((x) => x.label)
  return u.length ? `رزرو ${u.join('، ')}` : ''
}
const prices = (n) => {
  const p = page.pricing[n]?.prices ?? {}
  if (model !== 'range') return [{ l: model === 'capacity' ? 'هر نفر' : '', v: p.one }]
  return UNITS.filter((u) => p[u.id]).map((u) => ({ l: u.label, v: p[u.id] }))
}
const CAN = { refund: 'قابل بازگشت', none: 'غیرقابل بازگشت', credit: 'کسر از هزینه‌ی بعدی' }
const deposit = (n) => {
  const p = page.pricing[n]
  return !p || p.free ? 'رزرو رایگان' : `بیعانه ${money(p.fee)} · ${CAN[p.cancel]}`
}

const link = pf ? `taima.ir/b/${pf.slug}` : ''
const copied = ref(false)
async function copy() {
  const full = `https://${link}`
  try { await navigator.clipboard.writeText(full) } catch {
    const t = document.createElement('textarea'); t.value = full; document.body.append(t); t.select(); document.execCommand('copy'); t.remove()
  }
  copied.value = true
  setTimeout(() => (copied.value = false), 2000)
}

const big = ref(-1)
const shift = (k) => (big.value = (big.value + k + pf.gallery.length) % pf.gallery.length)
const onKey = (e) => {
  if (big.value < 0) return
  if (e.key === 'Escape') big.value = -1
  if (e.key === 'ArrowRight') shift(-1)
  if (e.key === 'ArrowLeft') shift(1)
}

const mapEl = ref(null)
let map
onMounted(async () => {
  if (page) document.title = pf.name || 'صفحه‌ی کسب‌وکار'
  window.addEventListener('keydown', onKey)
  await nextTick()
  if (!mapEl.value || !loc?.pin) return
  const at = [loc.pin.lat, loc.pin.lng]
  map = L.map(mapEl.value, { zoomControl: false, attributionControl: false, dragging: false, scrollWheelZoom: false, doubleClickZoom: false, touchZoom: false, keyboard: false }).setView(at, 15)
  L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', { maxZoom: 19 }).addTo(map)
  L.marker(at, { icon: L.divIcon({ className: 'pp-pin', html: '<i></i>', iconSize: [30, 40], iconAnchor: [15, 38] }) }).addTo(map)
})
onBeforeUnmount(() => { window.removeEventListener('keydown', onKey); map?.remove() })
</script>

<template>
  <div class="pp-shell" dir="rtl" :style="{ '--ac': accent, '--ink': ink }">
    <AppHeader v-if="mode === 'public'" class="pp-top" />
    <div v-if="mode === 'preview'" class="pp-bar">
      <span><i /> پیش‌نمایش صفحه‌ای که مشتری می‌بیند</span>
      <div>
        <button type="button" class="pp-btn ghost" @click="router.push({ name: 'business-profile' })">بازگشت و ویرایش</button>
        <router-link v-if="pf" class="pp-btn" :to="{ name: 'public-page', params: { slug: pf.slug } }">باز کردن لینک عمومی</router-link>
      </div>
    </div>

    <div v-if="!page || !page.items.length" class="pp-frame"><div class="pp-stage pp-empty">
      <h2>{{ page ? 'هنوز خدمتی ثبت نشده' : 'این صفحه پیدا نشد' }}</h2>
      <p>{{ page ? 'مراحل ثبت‌نام را تکمیل کنید تا صفحه ساخته شود.' : 'لینک را بررسی کنید یا ثبت‌نام کسب‌وکار را از ابتدا شروع کنید.' }}</p>
      <router-link class="pp-btn" :to="{ name: 'business-steps', params: { step: 1 } }">رفتن به مراحل ثبت‌نام</router-link>
    </div></div>

    <div v-else class="pp-frame">
      <div class="pp-stage">
        <section class="pp-hero">
          <img v-if="pf.banner" :src="pf.banner" alt="بنر" />
          <div class="pp-hl"><small>{{ catName }}</small><h1>{{ pf.name }}</h1></div>
        </section>

        <div class="pp-prow">
          <img v-if="pf.avatar" class="pp-ava" :src="pf.avatar" :alt="`لوگوی ${pf.name}`" />
          <div v-else class="pp-ava ph" aria-hidden="true">{{ pf.name.trim().charAt(0) }}</div>
          <div><h2>{{ pf.name }}</h2><p>{{ pf.short || catName }}</p></div>
        </div>

        <div class="pp-col">
          <article class="pp-card" style="--i: 0">
            <h3>درباره ما</h3>
            <p v-if="pf.long?.trim() || pf.short" class="pp-desc">{{ pf.long?.trim() || pf.short }}</p>
            <div class="pp-tags"><span v-for="t in tags" :key="t">{{ t }}</span></div>

            <div class="pp-info" :class="{ one: [hasOwner, contacts.length, loc?.province].filter(Boolean).length < 2 }">
              <div v-if="hasOwner" class="pp-box">
                <h4>صاحب کسب‌وکار</h4>
                <div class="pp-own">
                  <img v-if="ownerPhoto" :src="ownerPhoto" alt="صاحب کسب‌وکار" />
                  <dl><template v-for="o in owner" :key="o.k"><dt>{{ o.l }}</dt><dd>{{ o.v }}</dd></template></dl>
                </div>
              </div>
              <div v-if="contacts.length" class="pp-box">
                <h4>اطلاعات تماس</h4>
                <a v-for="c in contacts" :key="c.k" class="pp-ct" :href="c.href" target="_blank" rel="noopener">
                  <svg viewBox="0 0 24 24"><path :d="IC[c.k]" /></svg>
                  <span><b>{{ c.l }}</b><bdi>{{ c.v }}</bdi></span>
                </a>
              </div>
              <div v-if="loc?.province" class="pp-box">
                <h4>موقعیت مکانی</h4>
                <p class="pp-addr"><svg viewBox="0 0 24 24"><path :d="IC.pin" /></svg>{{ loc.province }}<template v-if="loc.city">، {{ loc.city }}</template><template v-if="loc.address">، {{ loc.address }}</template></p>
                <div v-if="loc.pin" class="pp-map"><div ref="mapEl" /><a :href="`https://www.google.com/maps?q=${loc.pin.lat},${loc.pin.lng}`" target="_blank" rel="noopener">مسیریابی</a></div>
                <p v-else class="pp-note">{{ MODES[loc.mode] }}</p>
              </div>
            </div>
          </article>

          <article v-if="pf.gallery.length" class="pp-card" style="--i: 1">
            <h3>تصاویر</h3>
            <div class="pp-gal">
              <button v-for="(g, i) in pf.gallery" :key="i" type="button" :aria-label="`نمایش تصویر ${fa(i + 1)}`" @click="big = i"><img :src="g" :alt="`تصویر ${fa(i + 1)}`" loading="lazy" /></button>
            </div>
          </article>

          <article class="pp-card pp-link" style="--i: 2">
            <h3>لینک اختصاصی صفحه</h3>
            <div class="pp-lb"><input readonly dir="ltr" :value="link" aria-label="لینک صفحه" @focus="$event.target.select()" /><button type="button" class="pp-btn" @click="copy">{{ copied ? 'کپی شد ✓' : 'کپی' }}</button></div>
          </article>

          <article class="pp-card" style="--i: 3">
            <h3>خدمات و تعرفه‌ها</h3>
            <div class="pp-svs">
              <div v-for="n in page.items" :key="n" class="pp-sv">
                <div><strong>{{ n }}</strong><small>{{ sub(n) }}</small><em>{{ deposit(n) }}</em></div>
                <div class="pp-pr"><b v-for="p in prices(n)" :key="p.l">{{ p.v ? money(p.v) : '—' }}<small v-if="p.l"> / {{ p.l }}</small></b></div>
              </div>
            </div>
          </article>

          <BookingBox :page="page" :slug="pf.slug" style="--i: 4" />
          <StarRating v-if="mode === 'public'" :slug="pf.slug" />
        </div>
      </div>
    </div>

    <div v-if="big >= 0" class="pp-lb2" role="dialog" aria-modal="true" aria-label="نمایش تصویر" @click.self="big = -1">
      <button type="button" class="x" aria-label="بستن" @click="big = -1">×</button>
      <button v-if="pf.gallery.length > 1" type="button" class="a r" aria-label="قبلی" @click="shift(-1)">›</button>
      <img :src="pf.gallery[big]" alt="" />
      <button v-if="pf.gallery.length > 1" type="button" class="a l" aria-label="بعدی" @click="shift(1)">‹</button>
    </div>
  </div>
</template>
