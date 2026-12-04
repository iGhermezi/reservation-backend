import { ref } from 'vue'

// shared between the hero (desktop list) and the category strip (tablet / phone)
const selectedCategory = ref('')

export function useCategorySelection() {
  function toggleCategory(slug) {
    selectedCategory.value = selectedCategory.value === slug ? '' : slug
  }

  return { selectedCategory, toggleCategory }
}
