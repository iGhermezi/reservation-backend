import { blobPolygon } from '../utils/blobShape'

// Panel outlines: start at the top of the right wall (100, y), walk around the
// free (left) side and come back to the wall. All outlines have 12 points.
const shapes = {
  a: [[100, 3], [78, 1], [52, 5], [27, 2], [9, 20], [1, 43], [12, 66], [3, 86], [22, 98], [50, 94], [78, 99], [100, 97]],
  b: [[100, 3], [80, 5], [57, 0], [33, 6], [13, 14], [4, 36], [16, 54], [5, 76], [20, 95], [46, 100], [74, 94], [100, 97]],
  c: [[100, 3], [74, 0], [46, 6], [21, 3], [4, 24], [15, 44], [2, 64], [14, 84], [40, 91], [64, 99], [84, 95], [100, 97]]
}

// Floating decor. x / y / w are % of the art area; r = resting tilt (deg);
// d = stagger delay (s); bob = float duration (s).
export const slides = [
  {
    id: 'calendar',
    label: 'تقویم',
    image: '/showcase/calendar.webp',
    alt: 'تقویم سه‌بعدی با رزرو تأییدشده',
    titleLines: ['رزرو در', 'کمترین زمان'],
    panel: '#4f78d4',
    glow: 'rgba(79, 120, 212, 0.45)',
    title: '#ffffff',
    tilt: -16,
    shape: blobPolygon(shapes.a),
    decor: [
      { src: '/showcase/hourglass.webp', x: 38, y: 2, w: 14, r: 18, d: 0.05, bob: 7.5 },
      { src: '/showcase/bean-cream.webp', x: 64, y: 72, w: 22, r: -12, d: 0.12, bob: 8.5 }
    ]
  },
  {
    id: 'clock',
    label: 'ساعت',
    image: '/showcase/clock.webp',
    alt: 'ساعت رومیزی سه‌بعدی',
    titleLines: ['همیشه', 'سر وقت'],
    panel: '#c9913f',
    glow: 'rgba(201, 145, 63, 0.45)',
    title: '#ffffff',
    tilt: 14,
    shape: blobPolygon(shapes.b),
    decor: [
      { src: '/showcase/bell.webp', x: 40, y: 3, w: 12, r: -18, d: 0.04, bob: 6.5 },
      { src: '/showcase/bean-navy.webp', x: 62, y: 72, w: 25, r: 8, d: 0.1, bob: 8 }
    ]
  },
  {
    id: 'pin',
    label: 'نقشه',
    image: '/showcase/pin.webp',
    alt: 'نشانگر مکان سه‌بعدی روی نقشه',
   titleLines: ['نزدیک‌ترین', 'به شما'],
    panel: '#5f9279',
    glow: 'rgba(95, 146, 121, 0.45)',
    title: '#ffffff',
    tilt: -12,
    shape: blobPolygon(shapes.c),
    decor: [
      { src: '/showcase/sphere-gold.webp', x: 40, y: 3, w: 11, r: 0, d: 0.04, bob: 6 },
      { src: '/showcase/sphere-pearl.webp', x: 72, y: 72, w: 7.5, r: 0, d: 0.14, bob: 5 }
    ]
  }
]