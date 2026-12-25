<script setup>
import Logo from '../Logo.vue'
import NavIcon from './NavIcon.vue'
import { NAV } from '../../data/nav.js'
import { t } from '../../i18n.js'
import { onMounted } from 'vue'
import { pageStore, loadPageStore } from '../../stores/pageDraft.js'
import { copyPageLink, sharePageLink } from '../../composables/pageLink.js'
 
const host = window.location.host
defineProps({ open: Boolean, mobile: Boolean })
defineEmits(['close'])
onMounted(() => { loadPageStore().catch(() => {}) })
</script>

<template>
  <aside id="tm-side" class="tm-side tm-glass" :inert="open ? null : ''" :aria-label="t('shell.menu')">
    <div class="tm-side__panel">
      <div class="tm-side__top">
        <Logo />
        <button v-if="mobile" class="tm-iconbtn tm-side__x" :aria-label="t('shell.close')" @click="$emit('close')"><NavIcon name="close" /></button>
      </div>
      <nav>
        <ul class="tm-nav">
          <li v-for="item in NAV" :key="item.name">
            <RouterLink :to="item.to" class="tm-nav__link" active-class="is-active">
              <NavIcon :name="item.icon" />
              <span>{{ t(`nav.${item.name}`) }}</span>
            </RouterLink>
          </li>
        </ul>
      </nav>
      <div v-if="pageStore.full?.profile?.slug" class="tm-side__foot">
        <span class="tm-side__lab">لینک اختصاصی صفحه</span>
        <div class="tm-sidelink">
          <span class="tm-sidelink__url" dir="ltr"><em>{{ host }}/b/</em><b>{{ pageStore.full.profile.slug }}</b></span>
          <button type="button" class="tm-sidelink__btn" aria-label="کپی لینک" title="کپی" @click="copyPageLink(pageStore.full.profile.slug)"><NavIcon name="copy" /></button>
          <button type="button" class="tm-sidelink__btn gold" aria-label="اشتراک‌گذاری لینک" title="اشتراک‌گذاری" @click="sharePageLink(pageStore.full.profile.slug, pageStore.full.profile.name)"><NavIcon name="share" /></button>
        </div>
      </div>
    </div>
  </aside>
</template>
