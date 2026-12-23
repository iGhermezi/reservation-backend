<script setup>
defineProps({ title: String, lead: String })
</script>

<template>
  <article class="info">
    <header class="info__head">
      <h1>{{ title }}</h1>
      <p>{{ lead }}</p>
    </header>
    <div class="info__sheet"><slot /></div>
  </article>
</template>

<style scoped>
.info { position: relative; isolation: isolate; padding: calc(var(--header-h) + 48px) 0 72px; }
.info::before { content: ''; position: fixed; inset: 0; z-index: -1; background: linear-gradient(rgba(5, 13, 38, 0.45), rgba(5, 13, 38, 0.1) 55%, rgba(5, 13, 38, 0.5)), url('../../assets/pages/lake.webp') center 63% / cover, #0d1927; }
.info__head { max-width: 820px; margin: 0 auto 32px; padding: 0 20px; }
.info__head h1 { font-size: clamp(30px, 4.5vw, 48px); font-weight: 800; line-height: 1.5; color: #fff1da; }
.info__head p { color: #dfe6fa; line-height: 2; }
.info__sheet { position: relative; max-width: 820px; margin-inline: auto; padding: clamp(24px, 5vw, 52px); border-radius: 28px; background: rgba(246, 239, 227, 0.84); backdrop-filter: blur(18px) saturate(1.2); box-shadow: 0 0 0 1px rgba(5, 13, 38, 0.5), 0 0 34px rgba(227, 182, 118, 0.45), 0 30px 70px rgba(0, 6, 28, 0.45); color: #252b45; line-height: 2.2; }
/* نور طلایی که دور کادر می‌چرخد */
.info__sheet::after { content: ''; position: absolute; inset: 0; padding: 4px; border-radius: inherit; pointer-events: none; background: conic-gradient(from var(--edge-angle), #c8934c, #e9bd78 55%, #fffaf0 68%, #3f74ff 80%, #1c2a5a 88%, #c8934c); -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor; mask: linear-gradient(#000 0 0) content-box exclude, linear-gradient(#000 0 0); animation: edge-spin 7s linear infinite; }
@property --edge-angle { syntax: '<angle>'; inherits: false; initial-value: 0deg; }
@keyframes edge-spin { to { --edge-angle: 360deg; } }
@media (prefers-reduced-motion: reduce) { .info__sheet::after { animation: none; } }
@media (max-width: 860px) { .info__sheet { margin-inline: 12px; } }
.info__sheet :deep(h2) { margin: 36px 0 8px; font-size: 20px; font-weight: 800; color: #151b36; }
.info__sheet :deep(h2:first-child) { margin-top: 0; }
.info__sheet :deep(p) { margin-bottom: 10px; }
.info__sheet :deep(ul) { margin-bottom: 10px; padding-inline-start: 20px; list-style: disc; }
.info__sheet :deep(li::marker) { color: #b98b4e; }
</style>
