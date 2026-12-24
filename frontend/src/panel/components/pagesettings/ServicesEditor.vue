<script setup>
import { computed, ref } from 'vue'
import { pageStore } from '../../stores/pageDraft.js'
import { ALL_DAYS, CANCEL, MAX_PHOTOS, emptyMeta, emptyPricing, pageIssues } from '../../data/pageModel.js'
import { UNITS, weekDays } from '../../data/scheduleRules.js'
import { readImage } from '../../composables/images.js'
import { toast } from '../../composables/toast.js'
import NavIcon from '../layout/NavIcon.vue'

const w = computed(() => pageStore.work)
const model = computed(() => pageStore.full.bookingModel)
const offDays = computed(() => (model.value === 'timed' ? pageStore.full.timed?.off ?? [] : []))
const fa = (n) => Number(n).toLocaleString('fa-IR')
const digits = (raw) => String(raw).replace(/[۰-۹]/g, (c) => '۰۱۲۳۴۵۶۷۸۹'.indexOf(c)).replace(/[٠-٩]/g, (c) => '٠١٢٣٤٥٦٧٨٩'.indexOf(c)).replace(/\D/g, '')
const show = (v) => (v ? fa(v) : '')
function money(obj, k, e) { const d = digits(e.target.value); obj[k] = d ? Number(d) : null; e.target.value = show(obj[k]) }

const UL = { hour: 'ساعت', day: 'روز', night: 'شب', week: 'هفته', month: 'ماه' }
const keyLabel = (k) => (k === 'one' ? (model.value === 'capacity' ? 'قیمت (برای هر نفر)' : 'قیمت (برای هر نوبت)') : `قیمت هر ${UL[k] ?? k}`)
const capLabel = computed(() => ({ timed: 'ظرفیت هم‌زمان (نفر)', capacity: 'ظرفیت کلاس (نفر)' }[model.value] ?? 'ظرفیت هم‌زمان (تعداد)'))

const opened = ref(new Set())
const toggle = (n) => { const s = new Set(opened.value); s.has(n) ? s.delete(n) : s.add(n); opened.value = s }

const issueOf = (n) => pageIssues(w.value, model.value).find((m) => m.startsWith(`${n}:`))?.replace(`${n}: `, '') ?? ''
const minPrice = (n) => Math.min(...Object.values(w.value.pricing[n].prices).filter((v) => v >= 1), Infinity)
const priceLine = (n) => { const m = minPrice(n); const p = m === Infinity ? 'قیمت وارد نشده' : `${model.value === 'range' ? 'از ' : ''}${fa(m)} تومان`; return w.value.meta[n].showPrice ? p : `${p} · مخفی` }
const depositLine = (n) => { const p = w.value.pricing[n]; return p.free ? 'رزرو رایگان' : `بیعانه ${p.fee ? fa(p.fee) : '؟'} تومان` }
const daysLine = (n) => { const d = w.value.meta[n].days; return d.length === 7 ? 'همه‌ی روزها' : d.length ? [...d].sort((a, b) => a - b).map((i) => weekDays[i]).join('، ') : 'هیچ روزی' }

const name = ref('')
const clean = (s) => s.trim().replace(/\s+/g, ' ')
const dup = computed(() => w.value.items.includes(clean(name.value)))
const canAdd = computed(() => clean(name.value).length >= 2 && clean(name.value).length <= 40 && !dup.value)
function add() {
  if (!canAdd.value) return
  const n = clean(name.value)
  w.value.items.push(n)
  w.value.pricing[n] = emptyPricing(model.value === 'range' ? ['day'] : null)
  w.value.meta[n] = emptyMeta(model.value === 'capacity' ? [0, 2, 4] : ALL_DAYS)
  name.value = ''
  opened.value = new Set([...opened.value, n])
}
const askDel = ref('')
function remove(n) {
  if (askDel.value !== n) { askDel.value = n; return }
  askDel.value = ''
  w.value.items = w.value.items.filter((x) => x !== n)
  delete w.value.pricing[n]; delete w.value.meta[n]
}
const toggleDay = (n, i) => { const d = w.value.meta[n].days; const k = d.indexOf(i); k < 0 ? d.push(i) : d.splice(k, 1) }
const bump = (p, d) => { p.cap = Math.max(1, (p.cap || 0) + d) }

async function addPhotos(n, e) {
  const files = [...(e.target.files ?? [])]
  e.target.value = ''
  const list = w.value.meta[n].photos
  for (const f of files) {
    if (list.length >= MAX_PHOTOS) { toast(`حداکثر ${fa(MAX_PHOTOS)} عکس برای هر فعالیت.`, 'warn'); break }
    try { list.push(await readImage(f, 1000)) } catch (err) { toast(err.message, 'err') }
  }
}
</script>

<template>
  <section class="tm-sec tm-sv">
    <div class="tm-sv__h"><h3>فعالیت‌ها و موارد قابل رزرو</h3><span>{{ fa(w.items.length) }} مورد</span></div>
    <p class="tm-note">به همین ترتیب در صفحه‌ی شما نمایش داده می‌شوند. روی هر مورد بزنید تا ویرایش کنید.</p>

    <p v-if="!w.items.length" class="tm-bl__empty">هنوز فعالیتی ثبت نشده است.</p>

    <article v-for="(n, i) in w.items" :key="n" class="tm-sv__it" :class="{ off: !w.meta[n].on, bad: issueOf(n) }">
      <header class="tm-sv__top">
        <button class="tm-sv__sum" :aria-expanded="opened.has(n)" @click="toggle(n)">
          <i class="tm-sv__num">{{ fa(i + 1) }}</i>
          <span class="tm-sv__nm"><b>{{ n }}</b><small>{{ priceLine(n) }} · {{ depositLine(n) }} · {{ daysLine(n) }}</small></span>
          <em v-if="issueOf(n)" class="warn">ناقص</em>
          <em v-else :class="w.meta[n].on ? 'on' : 'no'">{{ w.meta[n].on ? 'فعال' : 'غیرفعال' }}</em>
          <NavIcon name="chevl" class="tm-sv__chev" />
        </button>
        <button class="tm-switch" :class="{ on: w.meta[n].on }" role="switch" :aria-checked="w.meta[n].on" :aria-label="`فعال بودن ${n}`" @click="w.meta[n].on = !w.meta[n].on"><i /></button>
      </header>

      <div v-if="opened.has(n)" class="tm-sv__body">
        <div class="tm-fl2">
          <label v-for="(_, k) in w.pricing[n].prices" :key="k" class="tm-in">
            <span>{{ keyLabel(k) }}</span>
            <span class="tm-money"><input type="text" inputmode="numeric" :value="show(w.pricing[n].prices[k])" placeholder="۰" @input="money(w.pricing[n].prices, k, $event)" /><small>تومان</small></span>
          </label>
          <div class="tm-in"><span>{{ capLabel }}</span>
            <div class="tm-stepper"><button aria-label="کمتر" @click="bump(w.pricing[n], -1)">−</button><b>{{ fa(w.pricing[n].cap || 0) }}</b><button aria-label="بیشتر" @click="bump(w.pricing[n], 1)">+</button></div>
          </div>
        </div>

        <div class="tm-rule">
          <div><b>نمایش قیمت در صفحه</b><small>{{ w.meta[n].showPrice ? 'مشتری قیمت را می‌بیند.' : 'قیمت پنهان است؛ فقط مبلغ بیعانه و جمع هزینه هنگام رزرو دیده می‌شود.' }}</small></div>
          <button class="tm-switch" :class="{ on: w.meta[n].showPrice }" role="switch" :aria-checked="w.meta[n].showPrice" :aria-label="`نمایش قیمت ${n}`" @click="w.meta[n].showPrice = !w.meta[n].showPrice"><i /></button>
        </div>

        <div class="tm-rule">
          <div><b>نیاز به تأیید شما قبل از قطعی شدن</b><small>{{ w.meta[n].needsApproval ? 'هر رزرو جدید در انتظار تأیید می‌ماند تا شما در «مشتریان» تأیید کنید.' : 'رزرو بعد از ثبت توسط مشتری، خودکار تأیید می‌شود.' }}</small></div>
          <button class="tm-switch" :class="{ on: w.meta[n].needsApproval }" role="switch" :aria-checked="!!w.meta[n].needsApproval" :aria-label="`تأیید دستی رزرو ${n}`" @click="w.meta[n].needsApproval = !w.meta[n].needsApproval"><i /></button>
        </div>

        <div class="tm-fl"><span class="tm-fl__lab">نوع رزرو</span>
          <div class="tm-seg"><button :class="{ on: w.pricing[n].free }" @click="w.pricing[n].free = true">رزرو رایگان</button><button :class="{ on: !w.pricing[n].free }" @click="w.pricing[n].free = false">بیعانه می‌گیرم</button></div>
        </div>
        <template v-if="!w.pricing[n].free">
          <label class="tm-in"><span>مبلغ بیعانه</span>
            <span class="tm-money"><input type="text" inputmode="numeric" :value="show(w.pricing[n].fee)" placeholder="۰" @input="money(w.pricing[n], 'fee', $event)" /><small>تومان</small></span>
          </label>
          <div class="tm-fl"><span class="tm-fl__lab">اگر مشتری بعد از پرداخت بیعانه لغو کند</span>
            <div class="tm-opts" role="radiogroup">
              <button v-for="[id, t, d] in CANCEL" :key="id" role="radio" class="tm-opt" :class="{ on: w.pricing[n].cancel === id }" :aria-checked="w.pricing[n].cancel === id" @click="w.pricing[n].cancel = id"><b>{{ t }}</b><span>{{ d }}</span></button>
            </div>
          </div>
        </template>

        <div class="tm-fl"><span class="tm-fl__lab">روزهایی از هفته که این فعالیت ارائه می‌شود</span>
          <div class="tm-chips">
            <button v-for="(d, k) in weekDays" :key="d" class="tm-chip sm" :class="{ on: w.meta[n].days.includes(k) }" :disabled="offDays.includes(k)" :title="offDays.includes(k) ? 'تعطیل هفتگی (از تنظیمات زمان‌بندی)' : ''" @click="toggleDay(n, k)">{{ d }}</button>
          </div>
          <p v-if="offDays.length" class="tm-note">روزهای تعطیل هفتگیِ کسب‌وکار قابل انتخاب نیستند.</p>
        </div>

        <label class="tm-in"><span>توضیحات این فعالیت<small> · {{ fa(w.meta[n].desc.length) }} / {{ fa(400) }}</small></span>
          <textarea v-model="w.meta[n].desc" class="tm-ta" rows="3" maxlength="400" placeholder="مشتری چه چیزی دریافت می‌کند؟ مدت، شرایط، توصیه‌ها…" />
        </label>

        <div class="tm-fl"><span class="tm-fl__lab">عکس‌ها<small> · {{ fa(w.meta[n].photos.length) }} از {{ fa(MAX_PHOTOS) }}</small></span>
          <div class="tm-photos">
            <div v-for="(p, k) in w.meta[n].photos" :key="k" class="tm-photo"><img :src="p" :alt="`عکس ${fa(k + 1)} ${n}`" /><button :aria-label="`حذف عکس ${fa(k + 1)}`" @click="w.meta[n].photos.splice(k, 1)">×</button></div>
            <label v-if="w.meta[n].photos.length < MAX_PHOTOS" class="tm-photo add"><NavIcon name="plus" />افزودن<input type="file" accept="image/*" multiple :aria-label="`افزودن عکس برای ${n}`" @change="addPhotos(n, $event)" /></label>
          </div>
        </div>

        <p v-if="issueOf(n)" class="tm-err" role="alert">{{ issueOf(n) }}</p>

        <div class="tm-sv__del">
          <button class="tm-md__mini no" :class="{ sure: askDel === n }" @click="remove(n)"><NavIcon v-if="askDel !== n" name="trash" />{{ askDel === n ? 'مطمئنم، حذف شود' : 'حذف این فعالیت' }}</button>
          <small v-if="askDel === n && pageStore.counts[n]">{{ fa(pageStore.counts[n]) }} رزرو آینده‌ی این فعالیت هم با ثبت تغییرات لغو می‌شود.</small>
          <button v-if="askDel === n" class="tm-md__mini" @click="askDel = ''">انصراف</button>
        </div>
      </div>
    </article>

    <div class="tm-sv__add">
      <label class="tm-in"><span>افزودن فعالیت یا مورد جدید</span>
        <input v-model="name" type="text" maxlength="40" placeholder="مثلاً کوتاهی مو، ویزیت تخصصی…" @keydown.enter.prevent="add" />
      </label>
      <button class="tm-btn tm-btn--row" :disabled="!canAdd" @click="add"><NavIcon name="plus" />افزودن</button>
    </div>
    <p v-if="dup" class="tm-err">این نام قبلاً ثبت شده است.</p>
    <p class="tm-note">برای تغییر نام، فعالیت را حذف و دوباره با نام جدید اضافه کنید. زمان‌بندی فعالیت تازه در «تقویم و زمان‌بندی» دقیق‌تر تنظیم می‌شود.</p>
  </section>
</template>
