<script setup>
import { useRouter } from 'vue-router'
const router = useRouter()
</script>

<template>
  <div class="sc-stub">
    <p>هنوز خدمتی اضافه نشده.</p>
    <p>این مرحله برای هر خدمت یا کالایی که در مرحله‌ی قبل نوشتید تنظیمات جدا می‌گیرد.</p>
    <button type="button" @click="router.push({ name: 'business-services' })">رفتن به محصولات و خدمات</button>
  </div>
</template>
