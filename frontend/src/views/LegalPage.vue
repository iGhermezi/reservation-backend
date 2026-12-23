<script setup>
import InfoPage from '../components/pages/InfoPage.vue'
import { terms, privacy } from '../data/legal'

const parse = (text) =>
  text.split('\n').reduce((blocks, line) => {
    if (line.startsWith('## ')) blocks.push({ tag: 'h2', text: line.slice(3) })
    else if (line.startsWith('- ')) {
      if (blocks.at(-1)?.tag !== 'ul') blocks.push({ tag: 'ul', items: [] })
      blocks.at(-1).items.push(line.slice(2))
    } else blocks.push({ tag: 'p', text: line })
    return blocks
  }, [])

const sections = [
  { id: 'terms', title: 'قوانین و مقررات استفاده از تایما', blocks: parse(terms) },
  { id: 'privacy', title: 'حریم خصوصی کاربران', blocks: parse(privacy) }
]
</script>

<template>
  <InfoPage title="قوانین و حریم خصوصی" lead="شرایط استفاده از تایما و نحوه‌ی نگهداری از اطلاعات شما.">
    <nav class="jump">
      <RouterLink v-for="s in sections" :key="s.id" :to="{ hash: `#${s.id}` }">{{ s.title }}</RouterLink>
    </nav>
    <section v-for="s in sections" :id="s.id" :key="s.id" class="part">
      <h2 class="part__title">{{ s.title }}</h2>
      <template v-for="(b, i) in s.blocks" :key="i">
        <ul v-if="b.tag === 'ul'"><li v-for="item in b.items" :key="item">{{ item }}</li></ul>
        <component :is="b.tag" v-else>{{ b.text }}</component>
      </template>
    </section>
  </InfoPage>
</template>

<style scoped>
.jump { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 32px; }
.jump a { padding: 4px 16px; border: 1px solid #c9bfae; border-radius: 99px; font-size: 13px; }
.part + .part { margin-top: 48px; padding-top: 40px; border-top: 1px solid #c9bfae; }
.part .part__title { margin-top: 0; font-size: 26px; }
</style>
