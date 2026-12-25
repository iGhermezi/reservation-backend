<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import SetupFrame from '../../components/business/setup/SetupFrame.vue'
import { draft } from '../../stores/setupDraft.js'
import { publishPage } from '../../services/businessApi.js'
import '../../components/business/schedule/schedule.css'
import { getPendingBusiness } from '../../api/auth.js'

const host = window.location.host
const router = useRouter()
const p = draft.profile
const err = ref('')
const done = ref(false)
const MAX_GAL = 8
const busy = ref(false)
if (!p.slug) p.slug = 'b-' + Math.random().toString(36).slice(2, 8)
if (!p.name) p.name = getPendingBusiness()?.name ?? ''
const slugOk = computed(() => /^[a-z0-9]+(-[a-z0-9]+)*$/.test(p.slug) && p.slug.length >= 3 && p.slug.length <= 30)
async function finish() {
  if (busy.value || done.value) return // جلوگیری از دوبار ساخته شدن
  if (!slugOk.value) {
  err.value = 'لینک فقط حروف کوچک انگلیسی، عدد و خط تیره، بین ۳ تا ۳۰ کاراکتر.'
  return
 }
  busy.value = true
  err.value = ''
  let saved = false
  try {
    saved = await publishPage()
  } catch {
    publishPage.lastError = ''
  }
  if (!saved) {
    busy.value = false
    err.value = publishPage.lastError || 'ذخیره‌ی صفحه ممکن نشد، دوباره تلاش کنید.'
    return
  }
  done.value = true // busy روشن می‌ماند تا صفحه عوض شود
  sessionStorage.setItem('taima_publish_success', 'کسب‌وکار شما منتشر شد.')
  setTimeout(() => {
   localStorage.removeItem('taima_setup_draft')
    window.location.assign(`${import.meta.env.BASE_URL}panel/`)
  }, 1500)
}

const fa = (n) => Number(n).toLocaleString('fa-IR')
const COLORS = ['#e8b04b', '#ff7a59', '#ef476f', '#c77dff', '#6c8cff', '#3ac2d6', '#2ec4a0', '#8ac926', '#f2f4ff', '#ff9ec7']
const CONTACTS = [
  ['phone', 'شماره تماس', 'tel', '۰۹۱۲…'],
  ['whatsapp', 'واتس‌اپ', 'tel', '۰۹۱۲…'],
  ['telegram', 'تلگرام', 'text', '@username'],
  ['instagram', 'اینستاگرام', 'text', '@username'],
  ['website', 'وب‌سایت', 'url', 'https://'],
  ['email', 'ایمیل', 'email', 'name@mail.com'],
]
const OWNER = [
  ['name', 'نام و نام‌خانوادگی', 'text'],
  ['bio', 'بیوگرافی کامل', 'area'],
  ['edu', 'تحصیلات', 'text'],
  ['exp', 'سابقه‌ی کار', 'text'],
  ['license', 'شماره پروانه یا مجوز', 'text'],
  ['phone', 'شماره شخصی', 'tel'],
  ['email', 'ایمیل شخصی', 'email'],
]

function read(e, cb) {
  const f = e.target.files?.[0]
  e.target.value = ''
  if (!f) return
  if (!f.type.startsWith('image/')) return (err.value = 'فقط فایل تصویری قابل قبول است.')
  if (f.size > 5 * 1024 * 1024) return (err.value = 'حجم هر تصویر باید کمتر از ۵ مگابایت باشد.')
  err.value = ''
  cb(URL.createObjectURL(f))
}
function setOne(obj, k, e) {
  read(e, (u) => { if (obj[k]) URL.revokeObjectURL(obj[k]); obj[k] = u })
}
function addGallery(e) {
  const files = [...(e.target.files ?? [])]
  e.target.value = ''
  err.value = ''
  for (const f of files) {
    if (p.gallery.length >= MAX_GAL) { err.value = `حداکثر ${fa(MAX_GAL)} تصویر.`; break }
    if (!f.type.startsWith('image/') || f.size > 5 * 1024 * 1024) { err.value = 'فقط تصویر زیر ۵ مگابایت قبول می‌شود.'; continue }
    p.gallery.push(URL.createObjectURL(f))
  }
}
function dropGallery(i) {
  URL.revokeObjectURL(p.gallery[i])
  p.gallery.splice(i, 1)
}

const hasContact = computed(() => Object.values(p.contacts).some((v) => v.trim()))
const issue = computed(() => {
  if (!p.name.trim()) return 'نام تجاری را وارد کنید.'
  return ''
})
const ready = computed(() => !issue.value)
</script>

<template>
  <SetupFrame :current="5" title="پروفایل را کامل کنید" sub="تصویر، رنگ و توضیحات صفحه‌ی شما همان چیزی است که مشتری‌ها اول می‌بینند.">
    <div class="sc-head"><h2>تکمیل پروفایل و تصاویر</h2><span>آخرین مرحله</span></div>

    <div class="sc-items">
      <div class="sc-item">
        <div class="sc-ih"><span class="sc-num">۱</span><b>بنر و آیکون</b></div>
        <div class="sc-fld">
          <span class="sc-fl">بنر صفحه<small>اختیاری</small></span>
          <label class="pf-drop pf-ban" :class="{ has: p.banner }">
            <img v-if="p.banner" :src="p.banner" alt="بنر" />
            <template v-else><svg viewBox="0 0 24 24"><path d="M12 16V5m0 0l-4 4m4-4l4 4M5 19h14" /></svg>انتخاب بنر (نسبت عرضی توصیه می‌شود)</template>
            <input type="file" accept="image/*" aria-label="انتخاب بنر" @change="setOne(p, 'banner', $event)" />
          </label>
        </div>
        <div class="pf-row">
          <label class="pf-drop pf-ava" :class="{ has: p.avatar }">
            <img v-if="p.avatar" :src="p.avatar" alt="پروفایل" />
            <svg v-else viewBox="0 0 24 24"><path d="M12 16V5m0 0l-4 4m4-4l4 4M5 19h14" /></svg>
            <input type="file" accept="image/*" aria-label="انتخاب آیکون یا پروفایل" @change="setOne(p, 'avatar', $event)" />
          </label>
          <p><b>آیکون یا عکس پروفایل</b><br />لوگو یا عکس واضح؛ به‌صورت دایره نمایش داده می‌شود.</p>
        </div>
      </div>

      <div class="sc-item">
        <div class="sc-ih"><span class="sc-num">۲</span><b>گالری و نمونه‌کار</b><em>{{ fa(p.gallery.length) }} از {{ fa(MAX_GAL) }}</em></div>
        <div class="pf-gal">
          <div v-for="(g, i) in p.gallery" :key="g" class="pf-th">
            <img :src="g" :alt="`تصویر ${fa(i + 1)}`" />
            <button type="button" class="pf-x" :aria-label="`حذف تصویر ${fa(i + 1)}`" @click="dropGallery(i)">×</button>
          </div>
          <label v-if="p.gallery.length < MAX_GAL" class="pf-drop">
            <svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14" /></svg>افزودن
            <input type="file" accept="image/*" multiple aria-label="افزودن تصاویر گالری" @change="addGallery" />
          </label>
        </div>
        <p class="pr-note">نمونه‌کار، تصاویر محیط یا هر عکسی که کارتان را نشان می‌دهد.</p>
      </div>

      <div class="sc-item" :style="{ '--c': p.color }">
        <div class="sc-ih"><span class="sc-num">۳</span><b>رنگ صفحه</b></div>
        <div class="pf-sw" role="radiogroup" aria-label="رنگ صفحه">
          <button v-for="c in COLORS" :key="c" type="button" role="radio" class="pf-c" :class="{ on: p.color === c }" :style="{ '--c': c }" :aria-checked="p.color === c" :aria-label="c" @click="p.color = c" />
          <label class="pf-pick" title="انتخاب رنگ دلخواه"><input v-model="p.color" type="color" aria-label="رنگ دلخواه" /></label>
          <span class="pf-hex">{{ p.color }}</span>
        </div>
        <div class="pf-prev"><span>این‌طور در صفحه‌ی شما دیده می‌شود</span><i>رزرو کنید</i></div>
      </div>

      <div class="sc-item">
        <div class="sc-ih"><span class="sc-num">۴</span><b>توضیحات</b></div>
        <label class="sc-fld">
          <span class="sc-fl">نام تجاری</span>
          <input v-model="p.name" class="pf-tin" type="text" maxlength="50" placeholder="مثلاً خانه وود" />
        </label>
        <label class="sc-fld">
          <span class="sc-fl">لینک اختصاصی صفحه</span>
          <span class="pr-money" dir="ltr"><small>{{ host }}/b/</small><input v-model="p.slug" type="text" maxlength="30" dir="ltr" style="text-align:left" aria-label="آدرس صفحه" /></span>
        </label>
        <div class="sc-fld">
          <span class="sc-fl">توضیح کوتاه</span>
          <textarea v-model="p.short" class="pf-ta" rows="2" maxlength="120" placeholder="در یک جمله کسب‌وکارتان را معرفی کنید" />
          <span class="pf-cnt">{{ fa(p.short.length) }} / {{ fa(120) }}</span>
        </div>
        <div class="sc-fld">
          <span class="sc-fl">اطلاعات تکمیلی<small>اختیاری</small></span>
          <textarea v-model="p.long" class="pf-ta" rows="6" maxlength="1500" placeholder="سابقه، خدمات، مزیت‌ها، قوانین و هر چیزی که مشتری باید بداند…" />
          <span class="pf-cnt">{{ fa(p.long.length) }} / {{ fa(1500) }}</span>
        </div>
      </div>

      <div class="sc-item">
        <div class="sc-ih"><span class="sc-num">۵</span><b>راه‌های ارتباطی</b><em>{{ hasContact ? 'ثبت شد' : 'اختیاری' }}</em></div>
        <div class="sc-fg">
          <label v-for="[k, l, t, ph] in CONTACTS" :key="k" class="sc-fld">
            <span class="sc-fl">{{ l }}</span>
            <input v-model="p.contacts[k]" class="pf-tin" :type="t" dir="ltr" :placeholder="ph" />
          </label>
        </div>
      </div>

      <div class="sc-item">
        <div class="sc-ih"><span class="sc-num">۶</span><b>اطلاعات صاحب کسب‌وکار</b></div>
        <p class="pr-note">هر کدام را که روشن کنید برای مشتری‌ها نمایش داده می‌شود.</p>

        <div class="pf-own">
          <label>عکس پروفایل شخصی<input v-model="p.owner.photo.on" type="checkbox" class="pf-sw2" /></label>
          <label v-if="p.owner.photo.on" class="pf-drop pf-ava" :class="{ has: p.owner.photo.v }">
            <img v-if="p.owner.photo.v" :src="p.owner.photo.v" alt="عکس صاحب کسب‌وکار" />
            <svg v-else viewBox="0 0 24 24"><path d="M12 16V5m0 0l-4 4m4-4l4 4M5 19h14" /></svg>
            <input type="file" accept="image/*" aria-label="انتخاب عکس شخصی" @change="setOne(p.owner.photo, 'v', $event)" />
          </label>
        </div>

        <div v-for="[k, l, t] in OWNER" :key="k" class="pf-own">
          <label>{{ l }}<input v-model="p.owner[k].on" type="checkbox" class="pf-sw2" /></label>
          <template v-if="p.owner[k].on">
            <textarea v-if="t === 'area'" v-model="p.owner[k].v" class="pf-ta" rows="4" :aria-label="l" />
            <input v-else v-model="p.owner[k].v" class="pf-tin" :type="t" :dir="t === 'text' ? 'rtl' : 'ltr'" :aria-label="l" />
          </template>
        </div>
      </div>
    </div>

    <p class="sc-hint" :class="{ err: issue || err, 'pf-ok': done }">{{ done ? 'کسب‌وکار شما منتشر شد. در حال رفتن به پنل…' : err || issue || 'فقط نام تجاری لازم است؛ بقیه را بعداً از پنل هم می‌توانید کامل کنید.' }}</p>

    <div class="sc-foot">
      <button type="button" class="sc-back" :disabled="busy" @click="router.push({ name: 'business-pricing' })">بازگشت</button>
      <button type="button" class="sc-next" :disabled="!ready || busy" @click="finish">{{ done ? 'منتشر شد ✓' : busy ? 'در حال ثبت…' : 'ثبت و انتشار' }}</button>
    </div>
  </SetupFrame>
</template>
