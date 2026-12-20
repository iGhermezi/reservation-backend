<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { cancelPageEdits, loadPageStore, pageDirty, pageProblems, pageStore, savePageStore } from '../stores/pageDraft.js'
import { toast } from '../composables/toast.js'
import { fa } from '../data/bookingsModel.js'
import PageBusinessForm from '../components/pagesettings/PageBusinessForm.vue'
import PageProfileForm from '../components/pagesettings/PageProfileForm.vue'
import NavIcon from '../components/layout/NavIcon.vue'

const router = useRouter()
onMounted(() => loadPageStore())

async function save() {
  if (!pageDirty.value || pageProblems.value.length || pageStore.busy) return
  try {
    const r = await savePageStore()
    toast(r.removed ? `ذخیره شد و ${fa(r.removed)} رزرو فعالیت‌های حذف‌شده لغو شد` : 'تغییرات ثبت شد')
  } catch (e) { toast(e.message, 'err') }
}
function cancel() { cancelPageEdits(); toast('تغییرات لغو شد') }
</script>

<template>
  <p v-if="!pageStore.ready" class="tm-load">در حال دریافت اطلاعات…</p>

  <section v-else class="tm-card tm-glass tm-glow tm-mg tm-ps">
    <div class="tm-card__head"><h2 class="tm-card__title">تنظیمات صفحه</h2></div>
    <p class="tm-note">همه‌ی چیزهایی که مشتری در صفحه‌ی شما می‌بیند. ساعت‌های کاری و نوبت‌ها در «تقویم و زمان‌بندی» تنظیم می‌شود.</p>

    <PageProfileForm />
    <PageBusinessForm />

    <div class="tm-savebar tm-savebar--page" role="region" aria-label="ثبت تغییرات">
      <span :class="{ err: pageDirty && pageProblems.length }">{{ pageDirty ? (pageProblems[0] || 'تغییرات ذخیره‌نشده دارید.') : 'همه‌ی تغییرات ثبت شده است.' }}</span>
      <button class="tm-md__no plain" :disabled="!pageDirty || pageStore.busy" @click="cancel">لغو تغییرات</button>
      <button class="tm-md__ok" :disabled="!pageDirty || !!pageProblems.length || pageStore.busy" @click="save">{{ pageStore.busy ? 'در حال ثبت…' : 'ثبت تغییرات' }}</button>
      <button class="tm-md__mini tm-prev" @click="router.push({ name: 'pagepreview' })"><NavIcon name="eye" />پیش‌نمایش صفحه</button>
    </div>
  </section>
</template>
