<template>
  <section class="nf">
    <h1>این صفحه پیدا نشد</h1>
    <p>شاید آدرس اشتباه تایپ شده یا صفحه جابه‌جا شده باشد.</p>
    <RouterLink to="/">برگشت به صفحه‌ی اصلی</RouterLink>
  </section>
</template>

<style scoped>
.nf {
  min-height: 60vh;
  display: grid;
  place-content: center;
  gap: 12px;
  text-align: center;
  padding: 24px;
}
</style>