<template>
  <RouterLink to="/" class="logo" aria-label="TAIMA">
    <svg class="logo__mark" viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <defs>
        <linearGradient id="logoGold" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#f6e0b4" />
          <stop offset="1" stop-color="#b98b4e" />
        </linearGradient>
      </defs>
      <path
        d="M6 13 Q20 3 34 13"
        stroke="url(#logoGold)"
        stroke-width="3.2"
        stroke-linecap="round"
      />
      <path
        d="M20 8.5 V27"
        stroke="url(#logoGold)"
        stroke-width="3.2"
        stroke-linecap="round"
      />
      <circle cx="20" cy="33" r="3.4" stroke="url(#logoGold)" stroke-width="2.4" />
    </svg>

    <span class="logo__text">TAIMA</span>
  </RouterLink>
</template>

<style scoped>
.logo {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  direction: ltr;
  flex-shrink: 0;
}

.logo__mark {
  width: 38px;
  height: 38px;
}

.logo__text {
  font-family: 'Cormorant Garamond', Georgia, 'Times New Roman', serif;
  font-size: 30px;
  font-weight: 600;
  letter-spacing: 0.12em;
  background: linear-gradient(180deg, #f8e6c4, #c99a5b);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

@media (max-width: 900px) {
  .logo {
    display: none;
  }
}
</style>
