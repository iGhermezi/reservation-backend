<script setup>
import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { loadPageStore, pageDirty, pageStore, previewPage } from '../stores/pageDraft.js'
import PublicPageView from '../components/public/PublicPageView.vue'

const router = useRouter()
onMounted(() => loadPageStore())
const page = computed(() => (pageStore.ready ? previewPage() : null))
const back = () => router.push({ name: 'pagesettings' })
</script>

<template>
  <p v-if="!page" class="tm-load">در حال دریافت اطلاعات…</p>
  <PublicPageView v-else :page="page" :style="{ '--font-fa': 'Vazirmatn, system-ui, sans-serif' }">
    <template #bar>
      <div class="pp-bar">
        <span><i />پیش‌نمایش صفحه‌ای که مشتری می‌بیند<template v-if="pageDirty"> · شامل تغییرات ذخیره‌نشده</template></span>
        <div><button type="button" class="pp-btn" @click="back">بازگشت به تنظیمات</button></div>
      </div>
    </template>
  </PublicPageView>
</template>
