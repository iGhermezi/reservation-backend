<script setup>
import { computed, ref, watch } from 'vue'
import IconPin from '../../../components/icons/IconPin.vue'
import IconChevron from '../../../components/icons/IconChevron.vue'
import { provinces } from '../../../data/provinces'
import { useProvinceFilter } from '../../../composables/useProvinceFilter'
import { useClickOutside } from '../../../composables/useClickOutside'

const { selected, apply } = useProvinceFilter()

const open = ref(false)
const root = ref(null)
const draft = ref([...selected.value])
watch(selected, (value) => (draft.value = [...value]))

const label = computed(() => {
  const count = draft.value.length
  if (count === 0) return 'همه استان‌ها'
  if (count === 1) return draft.value[0]
  return `${draft.value[0]} و ${(count - 1).toLocaleString('fa-IR')} مورد دیگر`
})

const summary = computed(() => {
  const count = draft.value.length
  return count ? `${count.toLocaleString('fa-IR')} استان انتخاب شده` : 'همه استان‌ها'
})

function close() {
  if (!open.value) return
  open.value = false
  apply(draft.value)
}

function toggle() {
  if (open.value) close()
  else open.value = true
}

function clearAll() {
  draft.value = []
}

useClickOutside(root, close)
</script>

<template>
  <div ref="root" class="select">
    <button class="select__button" type="button" :aria-expanded="open" @click="toggle">
      <IconPin class="select__pin" />
      <span class="select__label">{{ label }}</span>
      <IconChevron class="select__chevron" :class="{ 'select__chevron--open': open }" />
    </button>

    <Transition name="panel">
      <div v-if="open" class="select__panel">
        <div class="select__top">
          <span>{{ summary }}</span>
          <button class="select__clear" type="button" @click="clearAll">پاک کردن همه</button>
        </div>

        <ul class="select__list">
          <li v-for="name in provinces" :key="name">
            <label class="select__row">
              <input v-model="draft" class="select__check" type="checkbox" :value="name" />
              <span class="select__box" aria-hidden="true"></span>
              <span class="select__name">{{ name }}</span>
            </label>
          </li>
        </ul>

        <button class="select__done" type="button" @click="close">اعمال</button>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.select {
  position: relative;
  flex-shrink: 0;
}

.select__button {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  height: 100%;
  padding: 0 clamp(12px, 1.5vw, 20px);
  font-size: 15px;
  color: var(--text-main);
  transition: color 0.25s ease;
}

.select__button:hover {
  color: var(--gold);
}

.select__pin {
  font-size: 20px;
  color: var(--blue-soft);
}

.select__label {
  max-width: 11ch;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.select__chevron {
  font-size: 16px;
  transition: transform 0.25s ease;
}

.select__chevron--open {
  transform: rotate(180deg);
}

.select__panel {
  position: absolute;
  top: calc(100% + 14px);
  inset-inline-end: 0;
  z-index: 30;
  width: 400px;
  max-width: 90vw;
  padding: 14px;
  border-radius: var(--radius-md);
  border: 1px solid var(--line);
  background: #081230;
  color-scheme: dark;
  box-shadow: 0 26px 60px rgba(0, 4, 20, 0.7);
}

.select__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 2px 6px 12px;
  font-size: 13px;
  color: var(--text-muted);
}

.select__clear {
  font-size: 13px;
  color: var(--gold);
}

.select__list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 2px 6px;
  max-height: clamp(160px, 30vh, 264px);
  overflow-y: auto;
  padding: 2px 2px 2px 6px;
  scrollbar-width: thin;
  scrollbar-color: rgba(169, 196, 255, 0.35) transparent;
}

.select__list::-webkit-scrollbar {
  width: 6px;
}

.select__list::-webkit-scrollbar-thumb {
  border-radius: 6px;
  background: rgba(169, 196, 255, 0.3);
}

.select__row {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 40px;
  padding: 6px 10px;
  border-radius: 10px;
  font-size: 14px;
  line-height: 1.5;
  color: var(--text-muted);
  cursor: pointer;
  transition: background 0.2s ease, color 0.2s ease;
}

.select__row:hover {
  background: rgba(111, 155, 255, 0.12);
  color: var(--text-main);
}

.select__name {
  min-width: 0;
}

.select__check {
  position: absolute;
  opacity: 0;
  pointer-events: none;
}

.select__box {
  position: relative;
  flex-shrink: 0;
  width: 18px;
  height: 18px;
  border-radius: 5px;
  border: 1.5px solid rgba(169, 196, 255, 0.45);
  transition: background 0.2s ease, border-color 0.2s ease;
}

.select__box::after {
  content: '';
  position: absolute;
  top: 2px;
  left: 5px;
  width: 4px;
  height: 8px;
  border: solid var(--text-dark);
  border-width: 0 2px 2px 0;
  transform: rotate(45deg) scale(0);
  transition: transform 0.18s ease;
}

.select__check:checked + .select__box {
  background: linear-gradient(180deg, #f1cf98, #d9a863);
  border-color: transparent;
}

.select__check:checked + .select__box::after {
  transform: rotate(45deg) scale(1);
}

.select__check:checked ~ .select__name {
  color: var(--text-main);
}

.select__check:focus-visible + .select__box {
  outline: 2px solid var(--blue-soft);
  outline-offset: 2px;
}

.select__done {
  width: 100%;
  margin-top: 12px;
  padding: 11px;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-dark);
  background: linear-gradient(180deg, #f1cf98, #d9a863);
  transition: filter 0.25s ease;
}

.select__done:hover {
  filter: brightness(1.08);
}

.panel-enter-active,
.panel-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.panel-enter-from,
.panel-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>