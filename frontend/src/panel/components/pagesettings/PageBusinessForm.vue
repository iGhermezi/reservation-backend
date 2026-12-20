<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { pageStore } from '../../stores/pageDraft.js'
import { CATS, MODES } from '../../data/pageModel.js'
import { provinces } from '../../data/iran.js'

const w = computed(() => pageStore.work)
const loc = computed(() => w.value.location)
const cities = computed(() => provinces.find((p) => p.name === loc.value.province)?.cities ?? [])
function pickProvince(name) { loc.value.province = name; loc.value.city = '' }

const mapEl = ref(null)
let map, marker
const icon = () => L.divIcon({ className: 'pp-pin', html: '<i></i>', iconSize: [30, 40], iconAnchor: [15, 38] })
function place(latlng) {
  loc.value.pin = { lat: +latlng.lat.toFixed(6), lng: +latlng.lng.toFixed(6) }
}
function sync() {
  if (!map) return
  const pin = loc.value.pin
  if (!pin) { marker?.remove(); marker = null; return }
  const at = [pin.lat, pin.lng]
  if (marker) marker.setLatLng(at)
  else { marker = L.marker(at, { icon: icon(), draggable: true }).addTo(map); marker.on('dragend', () => place(marker.getLatLng())) }
}
onMounted(async () => {
  await nextTick()
  try {
    if (!mapEl.value) return
    const p = loc.value.pin
    map = L.map(mapEl.value, { zoomControl: true, attributionControl: true }).setView(p ? [p.lat, p.lng] : [35.7, 51.4], p ? 15 : 10)
    L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', { maxZoom: 19, attribution: '&copy; OpenStreetMap &copy; CARTO' }).addTo(map)
    map.on('click', (e) => place(e.latlng))
    sync()
  } catch { map = null }
})
watch(() => loc.value.pin, sync, { deep: true })
onBeforeUnmount(() => map?.remove())
</script>

<template>
  <section class="tm-sec">
    <h3>نوع کسب‌وکار</h3>
    <div class="tm-chips">
      <button v-for="(l, k) in CATS" :key="k" class="tm-chip" :class="{ on: w.category === k }" @click="w.category = k">{{ l }}</button>
    </div>
    <label v-if="w.category === 'other'" class="tm-in"><span>نوع کسب‌وکار را بنویسید</span><input v-model="w.categoryOther" type="text" maxlength="40" /></label>
  </section>

  <section class="tm-sec">
    <h3>موقعیت مکانی</h3>
    <div class="tm-fl"><span class="tm-fl__lab">نحوه‌ی ارائه‌ی فعالیت‌ها</span>
      <div class="tm-seg"><button v-for="(l, k) in MODES" :key="k" :class="{ on: loc.mode === k }" @click="loc.mode = k">{{ l }}</button></div>
    </div>
    <div class="tm-fl2">
      <label class="tm-in"><span>استان</span>
        <select class="tm-sel" :value="loc.province" @change="pickProvince($event.target.value)"><option value="">انتخاب کنید</option><option v-for="p in provinces" :key="p.name" :value="p.name">{{ p.name }}</option></select>
      </label>
      <label class="tm-in"><span>شهر</span>
        <select v-model="loc.city" class="tm-sel" :disabled="!cities.length"><option value="">انتخاب کنید</option><option v-for="c in cities" :key="c" :value="c">{{ c }}</option></select>
      </label>
    </div>
    <template v-if="loc.mode !== 'remote'">
      <label class="tm-in"><span>نشانی</span><input v-model="loc.address" type="text" maxlength="160" placeholder="خیابان، کوچه، پلاک" /></label>
      <div class="tm-fl"><span class="tm-fl__lab">نشانگر روی نقشه<small> · روی نقشه بزنید یا نشانگر را بکشید</small></span>
        <div ref="mapEl" class="tm-map" />
        <button v-if="loc.pin" class="tm-md__mini no tm-fit" @click="loc.pin = null">حذف نشانگر</button>
      </div>
    </template>
  </section>
</template>
