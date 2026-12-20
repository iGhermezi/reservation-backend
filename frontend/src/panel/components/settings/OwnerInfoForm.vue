<script setup>
import { computed, onMounted } from 'vue'
import { loadPageStore, pageStore, savePageStore } from '../../stores/pageDraft.js'
import { readImage } from '../../composables/images.js'
import { toast } from '../../composables/toast.js'

const FIELDS = [
  { key: 'name', label: 'نام و نام‌خانوادگی', type: 'text' },
  { key: 'bio', label: 'بیوگرافی کامل', type: 'area' },
  { key: 'edu', label: 'تحصیلات', type: 'text' },
  { key: 'exp', label: 'سابقه‌ی کار', type: 'text' },
  { key: 'license', label: 'شماره پروانه یا مجوز', type: 'text' },
  { key: 'phone', label: 'شماره شخصی', type: 'tel' },
  { key: 'email', label: 'ایمیل شخصی', type: 'email' },
]

const owner = computed(() => pageStore.work?.profile.owner)
onMounted(loadPageStore)

async function pickPhoto(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  try {
    owner.value.photo.v = await readImage(file, 600)
    owner.value.photo.on = true
  } catch (e) {
    toast(e.message, 'err')
  }
}

async function save() {
  try {
    await savePageStore()
    toast('اطلاعات صاحب کسب‌وکار ذخیره شد')
  } catch (e) {
    toast(e.message, 'err')
  }
}
</script>

<template>
  <section v-if="owner" class="tm-card tm-glass tm-glow tm-mg">
    <div class="tm-card__head"><h2 class="tm-card__title">اطلاعات صاحب کسب‌وکار</h2></div>

    <div class="tm-rule">
      <b>نمایش عکس پروفایل شخصی</b>
      <button class="tm-switch" :class="{ on: owner.photo.on }" role="switch" :aria-checked="owner.photo.on" @click="owner.photo.on = !owner.photo.on"><i /></button>
    </div>
    <label v-if="owner.photo.on" class="tm-drop tm-drop--ava" :class="{ has: owner.photo.v }">
      <img v-if="owner.photo.v" :src="owner.photo.v" alt="عکس صاحب کسب‌وکار" />
      <span v-else>انتخاب عکس</span>
      <input type="file" accept="image/*" aria-label="انتخاب عکس شخصی" @change="pickPhoto" />
    </label>

    <div v-for="field in FIELDS" :key="field.key" class="tm-own">
      <div class="tm-rule">
        <b>{{ field.label }}</b>
        <button class="tm-switch" :class="{ on: owner[field.key].on }" role="switch" :aria-checked="owner[field.key].on" @click="owner[field.key].on = !owner[field.key].on"><i /></button>
      </div>
      <template v-if="owner[field.key].on">
        <textarea v-if="field.type === 'area'" v-model="owner[field.key].v" class="tm-ta" rows="4" />
        <label v-else class="tm-in">
          <input v-model="owner[field.key].v" :type="field.type" :dir="field.type === 'text' ? 'rtl' : 'ltr'" />
        </label>
      </template>
    </div>

    <div class="tm-savebar">
      <button class="tm-md__ok" :disabled="pageStore.busy" @click="save">ذخیره اطلاعات</button>
    </div>
  </section>
</template>
