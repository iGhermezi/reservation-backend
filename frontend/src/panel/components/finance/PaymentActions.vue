<script setup>
import { ref } from 'vue'
import { REJECT_REASONS } from '../../data/financeModel.js'
import { latin } from '../../data/schedule.js'

defineProps({ busy: Boolean })
const emit = defineEmits(['approve', 'reject'])
const asking = ref(false)
const reason = ref(REJECT_REASONS[0])
const amount = ref('')
const value = () => Number(latin(amount.value).replace(/\D/g, ''))
</script>

<template>
  <div class="tm-fn__act">
    <label v-if="!asking" class="tm-fl">
      <span class="tm-fl__lab">مبلغ واریزی طبق رسید (تومان)</span>
      <input v-model="amount" inputmode="numeric" dir="ltr" />
    </label>
    <div v-if="!asking" class="tm-md__act">
      <button class="tm-md__ok" :disabled="busy || !value()" @click="emit('approve', value())">تأیید پرداخت</button>
      <button class="tm-md__no" :disabled="busy" @click="asking = true">رد رسید</button>
    </div>
    <div v-else class="tm-fn__rej">
      <span class="tm-fl__lab">دلیل رد رسید (برای مشتری ارسال می‌شود)</span>
      <div class="tm-chips" role="group" aria-label="دلیل رد">
        <button v-for="r in REJECT_REASONS" :key="r" class="tm-chip sm" :class="{ on: reason === r }" @click="reason = r">{{ r }}</button>
      </div>
      <div class="tm-md__act">
        <button class="tm-md__no sure" :disabled="busy" @click="emit('reject', reason)">ثبت رد رسید</button>
        <button class="tm-md__no plain" :disabled="busy" @click="asking = false">انصراف</button>
      </div>
    </div>
  </div>
</template>
