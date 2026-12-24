<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import SetupFrame from '../../components/business/setup/SetupFrame.vue'
import { provinces } from '../../data/iran.js'
import { draft } from '../../stores/setupDraft.js'

const router = useRouter()
const province = ref('')
const city = ref('')
const address = ref('')
const pin = ref(null)
const mode = ref('')
const locating = ref(false)
const mapEl = ref(null)
let map, marker, sizer

const modes = [
  { id: 'onsite', title: 'فقط حضوری', sub: 'مشتری به محل شما می‌آید' },
  { id: 'remote', title: 'فقط دورکاری', sub: 'آنلاین یا در محل مشتری' },
  { id: 'both', title: 'هر دو', sub: 'بسته به نوع خدمت' },
]
const cities = computed(() => provinces.find((p) => p.name === province.value)?.cities ?? [])
const needsPlace = computed(() => mode.value !== 'remote')
const ready = computed(() => !!province.value && !!city.value && !!mode.value)

const icon = L.divIcon({ className: 'lc-pin', html: '<i></i>', iconSize: [34, 44], iconAnchor: [17, 42] })

function place(latlng) {
  pin.value = { lat: +latlng.lat.toFixed(6), lng: +latlng.lng.toFixed(6) }
  if (marker) marker.setLatLng(latlng)
  else {
    marker = L.marker(latlng, { icon, draggable: true }).addTo(map)
    marker.on('dragend', () => place(marker.getLatLng()))
  }
}

function locate() {
  if (!navigator.geolocation) return
  locating.value = true
  navigator.geolocation.getCurrentPosition(
    ({ coords }) => {
      locating.value = false
      const at = [coords.latitude, coords.longitude]
      map.flyTo(at, 16)
      place(L.latLng(at))
    },
    () => (locating.value = false),
    { enableHighAccuracy: true, timeout: 8000 },
  )
}

watch(province, (name) => {
  city.value = ''
  const p = provinces.find((x) => x.name === name)
  if (p && map) map.flyTo(p.at, 11, { duration: 1.1 })
})

onMounted(() => {
  map = L.map(mapEl.value, { zoomControl: false, attributionControl: true }).setView([32.4, 53.7], 5)
  const dark = L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
    maxZoom: 19,
    attribution: '&copy; OpenStreetMap &copy; CARTO',
  }).addTo(map)
  let fails = 0
  dark.on('tileerror', () => {
    if (++fails !== 3) return
    map.removeLayer(dark)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      className: 'lc-osm',
      attribution: '&copy; OpenStreetMap',
    }).addTo(map)
  })
  sizer = new ResizeObserver(() => map.invalidateSize())
  sizer.observe(mapEl.value)
  L.control.zoom({ position: 'bottomleft' }).addTo(map)
  map.on('click', (e) => place(e.latlng))
})
onBeforeUnmount(() => {
  sizer?.disconnect()
  map?.remove()
})

function next() {
  if (ready.value) draft.location = { province: province.value, city: city.value, address: needsPlace.value ? address.value.trim() : '', pin: needsPlace.value ? pin.value : null, mode: mode.value }
  if (ready.value) router.push({ name: 'business-services' })
}
</script>

<template>
  <SetupFrame :current="1" title="کسب‌وکارتان کجاست؟" sub="مشتری‌ها با همین آدرس شما را پیدا می‌کنند. اگر فقط آنلاین کار می‌کنید، آدرس لازم نیست.">
    <div class="lc-row">
      <label class="lc-field">
        <span>استان</span>
        <select v-model="province">
          <option value="" disabled>انتخاب استان</option>
          <option v-for="p in provinces" :key="p.name" :value="p.name">{{ p.name }}</option>
        </select>
      </label>
      <label class="lc-field" :class="{ off: !province }">
        <span>شهر</span>
        <select v-model="city" :disabled="!province">
          <option value="" disabled>{{ province ? 'انتخاب شهر' : 'اول استان' }}</option>
          <option v-for="c in cities" :key="c" :value="c">{{ c }}</option>
        </select>
      </label>
    </div>

    <label class="lc-field" :class="{ off: !needsPlace }">
      <span>آدرس دقیق · اختیاری</span>
      <input v-model="address" type="text" placeholder="خیابان، کوچه، پلاک، طبقه" :disabled="!needsPlace" />
    </label>

    <div class="lc-map" :class="{ off: !needsPlace }">
      <div ref="mapEl" class="lc-canvas" />
      <p class="lc-hint">{{ pin ? 'سنجاق را می‌توانید جابه‌جا کنید' : 'روی نقشه بزنید تا محل دقیق مشخص شود' }}</p>
      <button type="button" class="lc-me" :disabled="locating" @click="locate">
        <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3.2" /><path d="M12 2v3M12 19v3M2 12h3M19 12h3" /><circle cx="12" cy="12" r="7.5" /></svg>
        {{ locating ? 'در حال یافتن…' : 'موقعیت من' }}
      </button>
    </div>

    <div class="lc-modes" role="radiogroup" aria-label="نحوه‌ی ارائه‌ی خدمت" :style="{ '--k': modes.findIndex((m) => m.id === mode) }">
      <span v-if="mode" class="lc-slide" aria-hidden="true" />
      <button
        v-for="m in modes" :key="m.id" type="button" role="radio"
        :aria-checked="mode === m.id" :class="{ on: mode === m.id }" @click="mode = m.id"
      >
        <b>{{ m.title }}</b>
        <small>{{ m.sub }}</small>
      </button>
    </div>

    <div class="lc-foot">
      <button type="button" class="lc-back" @click="router.push({ name: 'business-category' })">بازگشت</button>
      <button type="button" class="lc-next" :disabled="!ready" @click="next">ادامه</button>
    </div>
  </SetupFrame>
</template>

<style>
.lc-row { display: grid; grid-template-columns: 1fr 1fr; gap: .8rem; }
.lc-field { display: grid; gap: .35rem; font-size: .8rem; color: rgba(210,220,250,.7); transition: opacity .3s; }
.lc-field.off { opacity: .4; }
.lc-field select, .lc-field input {
  width: 100%; padding: .7rem .9rem; border: 0; border-radius: .9rem; outline: 0; color: #fff; font-size: .9rem;
  background: rgba(255,255,255,.06); box-shadow: inset 0 0 0 1px rgba(169,196,255,.18); transition: box-shadow .25s;
  appearance: none; -webkit-appearance: none;
}
.lc-field select {
  background: rgba(255,255,255,.06) no-repeat left .9rem center / .7rem
    url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 8'%3E%3Cpath d='M1 1l5 5 5-5' fill='none' stroke='%23f7dfa3' stroke-width='2'/%3E%3C/svg%3E");
}
.lc-field option { color: #0f1633; }
.lc-field select:focus, .lc-field input:focus { box-shadow: inset 0 0 0 1.5px var(--gold); }
.lc-field input::placeholder { color: rgba(210,220,250,.35); }

.lc-map {
  position: relative; flex: 1; min-height: 12rem; border-radius: 1.2rem; overflow: hidden;
  box-shadow: inset 0 0 0 1px rgba(169,196,255,.18), 0 18px 30px -18px rgba(0,0,0,.8); transition: opacity .3s, filter .3s;
}
.lc-map.off { opacity: .35; filter: grayscale(1); pointer-events: none; }
.lc-canvas { position: absolute; inset: 0; background: #0f1736; }
.lc-osm { filter: invert(1) hue-rotate(195deg) brightness(.85) contrast(.9) saturate(.6); }
.lc-hint {
  position: absolute; top: .7rem; right: .7rem; z-index: 500; margin: 0; padding: .35rem .8rem; border-radius: 999px; font-size: .75rem;
  background: rgba(14,22,52,.6); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); pointer-events: none;
}
.lc-me {
  position: absolute; bottom: .7rem; right: .7rem; z-index: 500; display: flex; align-items: center; gap: .4rem;
  padding: .45rem .9rem; border: 0; border-radius: 999px; font-size: .78rem; color: var(--ink);
  background: linear-gradient(160deg, var(--gold-2), var(--gold));
}
.lc-me svg { width: 1rem; fill: none; stroke: currentColor; stroke-width: 2; }
.lc-map .leaflet-control-zoom a { background: rgba(14,22,52,.75); color: var(--gold-2); border-color: rgba(169,196,255,.2); }
.lc-map .leaflet-control-attribution { background: rgba(14,22,52,.6); color: rgba(210,220,250,.6); font-size: 9px; }
.lc-map .leaflet-control-attribution a { color: inherit; }

.lc-pin i {
  position: absolute; inset: 0; border-radius: 50% 50% 50% 0; rotate: -45deg; scale: .8;
  background: linear-gradient(160deg, var(--gold-2, #f7dfa3), var(--gold, #e8b04b));
  box-shadow: inset 0 0 0 9px transparent, 0 8px 14px rgba(0,0,0,.5);
  animation: lc-drop .45s cubic-bezier(.2,1.4,.4,1);
}
.lc-pin i::after { content: ''; position: absolute; inset: 11px; border-radius: 50%; background: #16204a; }
.lc-pin { width: 34px !important; height: 34px !important; }

.lc-modes {
  position: relative; display: grid; grid-template-columns: repeat(3, 1fr); padding: .3rem; border-radius: 1.1rem;
  background: rgba(255,255,255,.05); box-shadow: inset 0 0 0 1px rgba(169,196,255,.16);
}
.lc-slide {
  position: absolute; top: .3rem; bottom: .3rem; right: .3rem; width: calc((100% - .6rem) / 3); border-radius: .85rem;
  background: linear-gradient(160deg, rgba(247,223,163,.22), rgba(232,176,75,.12)); box-shadow: inset 0 0 0 1.5px var(--gold);
  translate: calc(var(--k) * -100%) 0; transition: translate .45s cubic-bezier(.2,1.1,.3,1);
}
.lc-modes button {
  position: relative; display: grid; gap: .1rem; padding: .55rem .4rem; border: 0; background: none; color: rgba(225,232,255,.6);
}
.lc-modes button.on { color: #fff; }
.lc-modes b { font-size: .88rem; }
.lc-modes small { font-size: .7rem; opacity: .7; }

.lc-foot { display: flex; justify-content: space-between; align-items: center; }
.lc-back { border: 0; background: none; color: rgba(210,220,250,.7); font-size: .9rem; }
.lc-next {
  padding: .65rem 2.2rem; border: 0; border-radius: 999px; font-weight: 700; color: var(--ink);
  background: linear-gradient(160deg, var(--gold-2), var(--gold)); box-shadow: 0 10px 20px -10px rgba(232,176,75,.8);
  transition: opacity .3s, translate .2s;
}
.lc-next:disabled { opacity: .35; cursor: not-allowed; }
.lc-next:not(:disabled):hover { translate: 0 -2px; }
.lc-next:focus-visible, .lc-back:focus-visible, .lc-modes button:focus-visible, .lc-me:focus-visible { outline: 3px solid rgba(232,176,75,.7); outline-offset: 3px; }

@keyframes lc-drop { from { translate: 0 -24px; opacity: 0; } }
@media (max-width: 600px) {
  .lc-row { grid-template-columns: 1fr; }
  .lc-modes small { display: none; }
}
@media (prefers-reduced-motion: reduce) { .lc-pin i, .lc-slide { animation: none; transition: none; } }
</style>
