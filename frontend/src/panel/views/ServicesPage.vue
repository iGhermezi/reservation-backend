<script setup>
import { onMounted } from 'vue'
import { cancelPageEdits, loadPageStore, pageDirty, pageProblems, pageStore, savePageStore } from '../stores/pageDraft.js'
import { toast } from '../composables/toast.js'
import { fa } from '../data/bookingsModel.js'
import ServicesEditor from '../components/pagesettings/ServicesEditor.vue'

onMounted(() => loadPageStore())
async function save() {
  if (!pageDirty.value || pageProblems.value.length || pageStore.busy) return
  try {
    const r = await savePageStore()
    toast(r.removed ? `ذخیره شد و ${fa(r.removed)} رزرو فعالیت‌های حذف‌شده لغو شد` : 'تغییرات ثبت شد')
  } catch (e) { toast(e.message || 'ذخیره انجام نشد', 'err') }
}
function cancel() { cancelPageEdits(); toast('تغییرات لغو شد') }
</script>

<template>
  <p v-if="!pageStore.ready" class="tm-load">در حال دریافت اطلاعات…</p>
  <section v-else class="tm-card tm-glass tm-glow tm-mg tm-ps">
    <div class="tm-card__head"><h2 class="tm-card__title">فعالیت‌ها و موارد قابل رزرو</h2></div>
    <p class="tm-note">فعالیت‌های قابل رزرو، قیمت، ظرفیت، روزهای ارائه و اطلاعاتی که مشتری در صفحه‌ی عمومی می‌بیند را مدیریت کنید.</p>
    <ServicesEditor />
    <div class="tm-savebar tm-savebar--page" role="region" aria-label="ثبت تغییرات">
      <span :class="{ err: pageDirty && pageProblems.length }">{{ pageDirty ? (pageProblems[0] || 'تغییرات ذخیره‌نشده دارید.') : 'همه‌ی تغییرات ثبت شده است.' }}</span>
      <button class="tm-md__no plain" :disabled="!pageDirty || pageStore.busy" @click="cancel">لغو تغییرات</button>
      <button class="tm-md__ok" :disabled="!pageDirty || !!pageProblems.length || pageStore.busy" @click="save">{{ pageStore.busy ? 'در حال ثبت…' : 'ثبت تغییرات' }}</button>
    </div>
  </section>
</template>
