<script setup>
const lines = [
  {
    id: 'orbit',
    d: 'M 0 905 C 19 912 77 933 115 946 C 153 959 181 971 229 983 C 277 995 344 1011 401 1020 C 458 1029 506 1034 573 1037 C 640 1040 735 1043 802 1041 C 869 1039 917 1032 974 1023 C 1031 1014 1098 1000 1146 986 C 1194 972 1234 957 1261 940 C 1288 923 1298 906 1307 883 C 1316 860 1316 816 1318 802',
    width: 3.2,
    duration: 11,
    delay: 0,
    direction: 'normal'
  },
  {
    id: 'left',
    d: 'M 215 245 C 204 246 171 245 150 248 C 129 251 107 256 90 262 C 73 268 58 278 50 285 C 42 292 41 298 45 305 C 49 312 61 320 75 325 C 89 330 118 333 130 335 C 142 337 147 338 150 338',
    width: 2.6,
    duration: 6,
    delay: -1,
    direction: 'normal'
  },
  {
    id: 'rightTop',
    d: 'M 1255 438 C 1262 438 1285 439 1300 440 C 1315 441 1339 445 1347 446',
    width: 2.4,
    duration: 4,
    delay: -2,
    direction: 'normal'
  },
  {
    id: 'rightLow',
    d: 'M 1240 714 C 1248 715 1272 714 1290 718 C 1308 722 1338 732 1347 735',
    width: 2.4,
    duration: 4,
    delay: -3,
    direction: 'reverse'
  },
  {
    id: 'road1',
    d: 'M 407 597 C 419 599 454 604 480 607 C 506 610 533 611 560 615 C 587 619 616 626 640 630 C 664 634 685 638 707 641 C 729 644 754 646 773 649 C 792 652 812 657 820 659',
    width: 2.2,
    duration: 7,
    delay: -2,
    direction: 'normal'
  },
  {
    id: 'road2',
    d: 'M 663 615 C 667 613 674 607 687 605 C 700 603 721 606 740 605 C 759 604 781 603 800 601 C 819 599 836 598 853 595 C 870 592 892 582 900 580',
    width: 2.2,
    duration: 6,
    delay: -4,
    direction: 'reverse'
  },
  {
    id: 'road3',
    d: 'M 793 467 C 802 466 830 463 847 459 C 864 455 887 451 897 445 C 907 439 910 428 908 421 C 906 414 896 405 883 401 C 870 397 841 397 833 396',
    width: 2.2,
    duration: 6,
    delay: -1,
    direction: 'normal'
  },
  {
    id: 'road4',
    d: 'M 510 447 C 514 444 523 433 537 428 C 551 423 574 420 593 419 C 612 418 643 423 653 424',
    width: 2.2,
    duration: 6,
    delay: -3,
    direction: 'normal'
  },
  {
    id: 'road5',
    d: 'M 328 573 C 330 569 334 556 343 550 C 352 544 365 540 380 540 C 395 540 416 545 433 550 C 450 555 472 567 480 570',
    width: 2.2,
    duration: 5,
    delay: -2,
    direction: 'reverse'
  }
]
</script>

<template>
  <svg class="neon" viewBox="0 0 1347 1167" preserveAspectRatio="none" aria-hidden="true">
    <defs>
      <filter id="neonBlur" x="-10%" y="-10%" width="120%" height="120%">
        <feGaussianBlur stdDeviation="8" />
      </filter>
    </defs>

    <g
      v-for="line in lines"
      :key="line.id"
      :style="{
        '--duration': line.duration + 's',
        '--delay': line.delay + 's',
        '--direction': line.direction
      }"
    >
      <path class="neon__base" :d="line.d" :stroke-width="line.width" />

      <path
        class="neon__halo"
        :d="line.d"
        :stroke-width="line.width * 5"
        pathLength="100"
        filter="url(#neonBlur)"
      />

      <path
        class="neon__spark"
        :d="line.d"
        :stroke-width="line.width"
        pathLength="100"
      />
    </g>
  </svg>
</template>

<style scoped>
.neon {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  mix-blend-mode: screen;
}

.neon path {
  fill: none;
  stroke-linecap: round;
}

.neon__base {
  stroke: #6fa2ff;
  opacity: 0.14;
}

.neon__halo {
  stroke: #4f86ff;
  stroke-dasharray: 18 32;
  opacity: 0.8;
  animation: neon-flow var(--duration) linear infinite;
  animation-delay: var(--delay);
  animation-direction: var(--direction);
}

.neon__spark {
  stroke: #d6e6ff;
  stroke-dasharray: 6 44;
  animation: neon-flow var(--duration) linear infinite;
  animation-delay: var(--delay);
  animation-direction: var(--direction);
}

@keyframes neon-flow {
  to {
    stroke-dashoffset: -50;
  }
}

@media (prefers-reduced-motion: reduce) {
  .neon__halo,
  .neon__spark {
    animation: none;
  }
}
</style>
