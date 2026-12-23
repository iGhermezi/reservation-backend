<script setup>
import { ref, watch } from 'vue'
import IconSearch from '../../../components/icons/IconSearch.vue'
import IconArrow from '../../../components/icons/IconArrow.vue'
import IconFilter from '../../../components/icons/IconFilter.vue'
import HeroProvinceSelect from './HeroProvinceSelect.vue'

const props = defineProps({ initial: { type: String, default: '' } })
const emit = defineEmits(['submit', 'filter'])

const query = ref(props.initial)
watch(() => props.initial, (value) => (query.value = value))

function submit() {
  emit('submit', { query: query.value.trim() })
}
</script>

<template>
  <form class="search" role="search" @submit.prevent="submit">
    <IconSearch class="search__icon" />

    <input
      v-model="query"
      class="search__input"
      type="search"
      placeholder="جستجو"
      aria-label="جستجو"
    />

    <span class="search__divider" aria-hidden="true"></span>

    <HeroProvinceSelect class="search__select" />

    <button class="search__submit" type="submit" aria-label="جستجو">
      <IconArrow />
    </button>

    <button class="search__filter" type="button" aria-label="فیلتر" @click="emit('filter')">
      <IconFilter />
    </button>
  </form>
</template>

<style scoped>
.search {
  position: relative;
  display: flex;
  align-items: center;
  height: 66px;
  max-width: 100%;
  position: relative;
  z-index: 5;
  display: flex;
  margin-top: clamp(28px, 3.2vw, 44px);
  padding-inline-start: 22px;
  border-radius: var(--radius-pill);
  border: 1px solid transparent;
  background:
    linear-gradient(rgba(8, 18, 46, 0.86), rgba(8, 18, 46, 0.86)) padding-box,
    linear-gradient(120deg, rgba(227, 182, 118, 0.6), rgba(111, 155, 255, 0.45)) border-box;
  box-shadow: 0 18px 44px rgba(0, 6, 28, 0.5);
  transition: box-shadow 0.3s ease, transform 0.3s ease;
}

.search:hover {
  box-shadow: 0 20px 50px rgba(20, 60, 160, 0.32);
}

.search:focus-within {
  transform: translateY(-1px);
  box-shadow:
    0 0 0 4px rgba(111, 155, 255, 0.12),
    0 22px 56px rgba(30, 80, 200, 0.4);
}

.search__icon {
  flex-shrink: 0;
  font-size: 24px;
  color: var(--text-main);
}

.search__input {
  flex: 1;
  min-width: 0;
  height: 100%;
  padding: 0 14px;
  border: none;
  outline: none;
  background: transparent;
  font-size: 16px;
}

.search__input::placeholder {
  color: #8f9cc0;
}

.search__input::-webkit-search-cancel-button {
  display: none;
}

.search__divider {
  width: 1px;
  height: 30px;
  background: var(--line);
}

.search__select {
  height: 100%;
}

.search__submit {
  align-self: stretch;
  display: grid;
  place-items: center;
  width: 70px;
  margin: -1px;
  margin-inline-start: 0;
  border-start-end-radius: var(--radius-pill);
  border-end-end-radius: var(--radius-pill);
  font-size: 26px;
  color: var(--text-dark);
  background: linear-gradient(180deg, #f1cf98, #d9a863);
  transition: filter 0.25s ease;
}

.search__submit:hover {
  filter: brightness(1.08);
}

.search__submit svg {
  transition: transform 0.25s ease;
}

.search__submit:hover svg {
  transform: translateX(-3px);
}

.search__filter {
  display: none;
}

@media (max-width: 1023px) {
  .search {
    height: 62px;
    max-width: none;
    margin-top: 28px;
    padding-inline: 18px 7px;
    background:
      linear-gradient(rgba(246, 239, 227, 0.94), rgba(238, 229, 213, 0.94)) padding-box,
      linear-gradient(120deg, rgba(255, 255, 255, 0.8), rgba(227, 182, 118, 0.5)) border-box;
  }

  .search__icon {
    color: var(--bg-mid);
  }

  .search__input {
    color: var(--text-dark);
    font-size: 15px;
  }

  .search__input::placeholder {
    color: #7a7f93;
  }

  .search__divider,
  .search__select,
  .search__submit {
    display: none;
  }

  .search__filter {
    display: grid;
    place-items: center;
    flex-shrink: 0;
    width: 50px;
    height: 50px;
    border-radius: 50%;
    font-size: 24px;
    color: var(--cream);
    background: linear-gradient(160deg, #1b2c5e, #0c1737);
    box-shadow: 0 8px 18px rgba(8, 18, 52, 0.4);
  }
}

@media (max-width: 600px) {
  .search {
    height: 58px;
    margin-top: 22px;
    padding-inline: 16px 6px;
  }

  .search__filter {
    width: 46px;
    height: 46px;
    font-size: 22px;
  }
}
</style>
