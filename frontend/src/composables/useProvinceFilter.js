import { ref } from 'vue'

const selected = ref([])

export function useProvinceFilter() {
  function apply(list) {
    selected.value = [...list]
  }

  function matches(name) {
    return selected.value.length === 0 || selected.value.includes(name)
  }

  return { selected, apply, matches }
}