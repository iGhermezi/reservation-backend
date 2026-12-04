<template>
  <svg class="wave" viewBox="0 0 390 90" preserveAspectRatio="none" aria-hidden="true">
    <defs>
      <linearGradient id="waveFill" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#f7f1e6" />
        <stop offset="1" stop-color="#efe5d3" />
      </linearGradient>
    </defs>
    <path d="M0 34 C 70 2 140 8 210 32 S 340 60 390 22 V90 H0 Z" fill="url(#waveFill)" />
  </svg>
</template>

<style scoped>
.wave {
  display: block;
  width: 100%;
  height: var(--wave-h);
}
</style>
