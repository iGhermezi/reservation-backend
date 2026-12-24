import { reactive, watch } from 'vue'

export const draft = reactive({
  category: '',
  categoryOther: '',
  items: [],
  bookingModel: '',
  timed: { start: '09:00', end: '17:00', gap: 0, dur: {}, mode: '', slotDur: null, off: [6] },
  capacity: { brk: 10, classes: {} },
  range: { units: {}, rules: {} },
  pricing: {},
  location: null,
  profile: {
    name: '', slug: '',
    banner: null, avatar: null, gallery: [],
    color: '#e8b04b',
    short: '', long: '',
    contacts: { phone: '', whatsapp: '', telegram: '', instagram: '', website: '', email: '' },
    owner: {
      photo: { on: false, v: null }, name: { on: false, v: '' }, bio: { on: false, v: '' },
      edu: { on: false, v: '' }, exp: { on: false, v: '' }, license: { on: false, v: '' },
      phone: { on: false, v: '' }, email: { on: false, v: '' },
    },
  },
})

export function pruneSchedule() {
  const keep = new Set(draft.items)
  const bags = [draft.timed.dur, draft.capacity.classes, draft.range.units, draft.range.rules, draft.pricing]
  for (const bag of bags) {
    for (const k of Object.keys(bag)) if (!keep.has(k)) delete bag[k]
  }
  for (const [name, byUnit] of Object.entries(draft.range.rules)) {
    const chosen = draft.range.units[name] ?? []
    for (const id of Object.keys(byUnit)) if (!chosen.includes(id)) delete byUnit[id]
  }
}

watch(() => [...draft.items], pruneSchedule, { flush: 'sync' })

export const suggestions = {
  car: ['اجاره روزانه سدان', 'اجاره با راننده', 'اجاره ماشین عروس', 'اجاره شاسی‌بلند'],
  clinic: ['ویزیت عمومی', 'ویزیت تخصصی', 'مشاوره آنلاین', 'آزمایش خون', 'سونوگرافی'],
  garage: ['تعویض روغن', 'تعمیر موتور', 'صافکاری و نقاشی', 'تنظیم موتور', 'بالانس و تراز'],
  house: ['اجاره روزانه ویلا', 'سوئیت شبانه', 'آپارتمان مبله', 'اقامت هفتگی'],
  beauty: ['کوتاهی مو', 'رنگ مو', 'اصلاح صورت', 'کاشت ناخن', 'میکاپ', 'پاکسازی پوست'],
  storage: ['اجاره انبار ماهانه', 'اجاره تجهیزات', 'اجاره ابزار ساختمانی', 'نگهداری کالا'],
}
// پیش‌نویس ثبت‌نام بعد از رفرش هم می‌ماند (تا وقتی تب باز است)
const DRAFT_KEY = 'taima_setup_draft'

try {
  const saved = JSON.parse(sessionStorage.getItem(DRAFT_KEY))
  if (saved) {
    saved.profile.gallery = saved.profile.gallery.filter(Boolean)
    Object.assign(draft, saved)
  }
} catch {
  // پیش‌نویس خراب نادیده گرفته می‌شود
}

watch(draft, () => {
  // آدرس موقت عکس‌ها (blob) بعد از رفرش کار نمی‌کند، پس ذخیره نمی‌شود
  const json = JSON.stringify(draft, (k, v) =>
    typeof v === 'string' && v.startsWith('blob:') ? null : v,
  )
  sessionStorage.setItem(DRAFT_KEY, json)
})