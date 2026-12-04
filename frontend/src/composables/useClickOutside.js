import { onMounted, onBeforeUnmount } from 'vue'

export function useClickOutside(elementRef, onOutside) {
  function listener(event) {
    if (elementRef.value && !elementRef.value.contains(event.target)) {
      onOutside()
    }
  }

  onMounted(() => document.addEventListener('pointerdown', listener))
  onBeforeUnmount(() => document.removeEventListener('pointerdown', listener))
}
