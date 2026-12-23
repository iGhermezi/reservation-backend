<template>
  <RouterLink to="/" class="logo" aria-label="TAIMA">
    <svg class="logo__mark" viewBox="270 330 710 600" fill="none" aria-hidden="true">
  <defs>
    <linearGradient id="logoGold" gradientUnits="userSpaceOnUse" x1="300" y1="347" x2="950" y2="900">
      <stop offset="0" stop-color="#f8e6c4" />
      <stop offset="1" stop-color="#b98b4e" />
    </linearGradient>
  </defs>
  <path fill="url(#logoGold)" d="M285 582C279 480 360 347 470 347L965 347Q975 347 972 360C950 440 890 512 800 512L415 512C360 512 315 540 285 582Z" />
  <path fill="url(#logoGold)" d="M463 600C463 545 478 512 500 512L700 512C650 522 630 560 630 612L630 780C630 860 570 905 500 912C478 912 463 898 463 878Z" />
  <path fill="url(#logoGold)" d="M878 582C920 608 957 660 957 715C957 810 870 885 760 885C735 885 710 880 688 870C678 864 678 842 692 837C704 833 720 836 735 836C830 836 908 780 908 710C908 660 895 618 878 582Z" />
  <path fill="url(#logoGold)" d="M738 575C726 575 718 584 718 596L718 682C718 697 730 712 745 712L828 712C841 712 848 704 848 692C848 680 841 672 828 672L760 672L760 596C760 584 750 575 738 575Z" />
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
  width: 46px;
  height: 46px;
  padding: 8px;
  border-radius: 14px;
  background: linear-gradient(160deg, #2c355a, #141a30);
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.22),
    0 8px 16px -8px rgba(20, 26, 48, 0.7);
}

.logo__text {
  font-family: 'Cormorant Garamond', Georgia, 'Times New Roman', serif;
  font-size: 30px;
  font-weight: 600;
  letter-spacing: 0.12em;
  background: linear-gradient(180deg, #2c355a, #141a30);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

@media (max-width: 1180px) {
  .logo__text {
    font-size: 26px;
  }

  .logo__mark {
    width: 42px;
    height: 42px;
    padding: 7px;
  }
}

@media (max-width: 600px) {
  .logo__text { font-size: 16px; letter-spacing: .04em; }
  .logo__mark { width: 30px; height: 30px; padding: 5px; }
}
</style>
