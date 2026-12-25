<script setup>
import { computed, ref } from 'vue'
import { pageStore } from '../../stores/pageDraft.js'
import { MAX_GALLERY } from '../../data/pageModel.js'
import { readImage } from '../../composables/images.js'
import { toast } from '../../composables/toast.js'
import NavIcon from '../layout/NavIcon.vue'

const host = window.location.host
const p = computed(() => pageStore.work.profile)
const fa = (n) => Number(n).toLocaleString('fa-IR')
const COLORS = ['#e8b04b', '#ff7a59', '#ef476f', '#c77dff', '#6c8cff', '#3ac2d6', '#2ec4a0', '#8ac926', '#f2f4ff', '#ff9ec7']
const CONTACTS = [['phone', 'شماره تماس', 'tel', '۰۹۱۲…'], ['whatsapp', 'واتس‌اپ', 'tel', '۰۹۱۲…'], ['telegram', 'تلگرام', 'text', '@username'], ['instagram', 'اینستاگرام', 'text', '@username'], ['website', 'وب‌سایت', 'url', 'https://'], ['email', 'ایمیل', 'email', 'name@mail.com']]

async function setOne(obj, k, e, max) {
  const f = e.target.files?.[0]
  e.target.value = ''
  if (!f) return
  try { obj[k] = await readImage(f, max) } catch (err) { toast(err.message, 'err') }
}
async function addGallery(e) {
  const files = [...(e.target.files ?? [])]
  e.target.value = ''
  for (const f of files) {
    if (p.value.gallery.length >= MAX_GALLERY) { toast(`حداکثر ${fa(MAX_GALLERY)} تصویر.`, 'warn'); break }
    try { p.value.gallery.push(await readImage(f)) } catch (err) { toast(err.message, 'err') }
  }
}
const hasContact = computed(() => Object.values(p.value.contacts).some((v) => v.trim()))
</script>

<template>
  <section class="tm-sec">
    <h3>توضیحات و لینک صفحه</h3>
    <label class="tm-in" :class="{ bad: !p.name.trim() }"><span>نام تجاری</span><input v-model="p.name" type="text" maxlength="50" placeholder="مثلاً خانه وود" /></label>
    <div class="tm-in tm-linkbox">
      <span>لینک اختصاصی صفحه</span>
      <div class="tm-linkcard">
        <div class="tm-linkurl" dir="ltr"><em>{{ host }}/b/</em><input v-model="p.slug" type="text" maxlength="30" spellcheck="false" aria-label="شناسه لینک صفحه" /></div>
      </div>
      <small class="tm-linkhint">فقط حروف انگلیسی کوچک، عدد و خط تیره (۳ تا ۳۰ نویسه).</small>
    </div>
    <label class="tm-in"><span>توضیح کوتاه<small> · {{ fa(p.short.length) }} / {{ fa(120) }}</small></span><textarea v-model="p.short" class="tm-ta" rows="2" maxlength="120" placeholder="در یک جمله کسب‌وکارتان را معرفی کنید" /></label>
    <label class="tm-in"><span>اطلاعات تکمیلی<small> · اختیاری · {{ fa(p.long.length) }} / {{ fa(1500) }}</small></span><textarea v-model="p.long" class="tm-ta" rows="6" maxlength="1500" placeholder="سابقه، فعالیت‌ها، مزیت‌ها، قوانین و هر چیزی که مشتری باید بداند…" /></label>
  </section>

  <section class="tm-sec">
    <h3>بنر، آیکون و گالری</h3>
    <div class="tm-fl"><span class="tm-fl__lab">بنر صفحه<small> · اختیاری</small></span>
      <label class="tm-drop tm-drop--ban" :class="{ has: p.banner }">
        <img v-if="p.banner" :src="p.banner" alt="بنر" /><template v-else><NavIcon name="plus" />انتخاب بنر (تصویر عرضی)</template>
        <input type="file" accept="image/*" aria-label="انتخاب بنر" @change="setOne(p, 'banner', $event, 1600)" />
      </label>
      <button v-if="p.banner" class="tm-md__mini no tm-fit" @click="p.banner = null">حذف بنر</button>
    </div>
    <div class="tm-pf">
      <label class="tm-drop tm-drop--ava" :class="{ has: p.avatar }">
        <img v-if="p.avatar" :src="p.avatar" alt="آیکون" /><NavIcon v-else name="plus" />
        <input type="file" accept="image/*" aria-label="انتخاب آیکون" @change="setOne(p, 'avatar', $event, 600)" />
      </label>
      <p><b>آیکون یا عکس پروفایل</b><br />لوگو یا عکس واضح؛ دایره‌ای نمایش داده می‌شود.<button v-if="p.avatar" class="tm-md__mini no tm-fit" @click="p.avatar = null">حذف</button></p>
    </div>
    <div class="tm-fl"><span class="tm-fl__lab">گالری و نمونه‌کار<small> · {{ fa(p.gallery.length) }} از {{ fa(MAX_GALLERY) }}</small></span>
      <div class="tm-photos">
        <div v-for="(g, i) in p.gallery" :key="i" class="tm-photo"><img :src="g" :alt="`تصویر ${fa(i + 1)}`" /><button :aria-label="`حذف تصویر ${fa(i + 1)}`" @click="p.gallery.splice(i, 1)">×</button></div>
        <label v-if="p.gallery.length < MAX_GALLERY" class="tm-photo add"><NavIcon name="plus" />افزودن<input type="file" accept="image/*" multiple aria-label="افزودن تصاویر گالری" @change="addGallery" /></label>
      </div>
    </div>
  </section>

  <section class="tm-sec" :style="{ '--c': p.color }">
    <h3>رنگ صفحه</h3>
    <div class="tm-sw-row" role="radiogroup" aria-label="رنگ صفحه">
      <button v-for="c in COLORS" :key="c" role="radio" class="tm-color" :class="{ on: p.color === c }" :style="{ '--c': c }" :aria-checked="p.color === c" :aria-label="c" @click="p.color = c" />
      <label class="tm-color pick" title="رنگ دلخواه"><input v-model="p.color" type="color" aria-label="رنگ دلخواه" /></label>
      <span class="tm-hex">{{ p.color }}</span>
    </div>
  </section>

  <section class="tm-sec">
    <h3>راه‌های ارتباطی<small class="tm-h3s">{{ hasContact ? 'ثبت شده' : 'اختیاری' }}</small></h3>
    <div class="tm-fl2">
      <label v-for="[k, l, t, ph] in CONTACTS" :key="k" class="tm-in"><span>{{ l }}</span><input v-model="p.contacts[k]" :type="t" dir="ltr" :placeholder="ph" /></label>
    </div>
  </section>

</template>
