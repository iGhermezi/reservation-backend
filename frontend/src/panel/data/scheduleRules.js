export const UNITS = [
  { id: 'hour', label: 'ساعتی' },
  { id: 'day', label: 'روزانه' },
  { id: 'night', label: 'شبانه' },
  { id: 'week', label: 'هفتگی' },
  { id: 'month', label: 'ماهانه' },
]

export const unitLabel = Object.fromEntries(UNITS.map((u) => [u.id, u.label]))

export const weekDays = ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه']

export function toMin(v) {
  const [h, m] = String(v).split(':').map(Number)
  return Number.isFinite(h) && Number.isFinite(m) ? h * 60 + m : NaN
}

const yesNo = [[1, 'بله'], [0, 'خیر']]

const period = (word) => [
  { k: 'min', l: `حداقل مدت رزرو (${word})`, t: 'num', d: 1 },
  { k: 'max', l: `حداکثر مدت رزرو (${word})`, t: 'num', d: null, o: true },
  { k: 'start', l: 'تاریخ شروع قرارداد', t: 'date', d: '' },
  { k: 'end', l: 'تاریخ پایان قرارداد', t: 'date', d: '' },
]

export const FIELDS = {
  hour: [
    { k: 'min', l: 'حداقل مدت رزرو (ساعت)', t: 'num', d: 1 },
    { k: 'max', l: 'حداکثر مدت رزرو (ساعت)', t: 'num', d: null, o: true },
    { k: 'from', l: 'ساعت شروع کار', t: 'time', d: '08:00' },
    { k: 'to', l: 'ساعت پایان کار', t: 'time', d: '22:00' },
  ],
  day: [
    { k: 'multi', l: 'می‌تواند چند روز متوالی رزرو کند؟', t: 'seg', o: yesNo, d: 1, full: true },
    { k: 'min', l: 'حداقل روز رزرو', t: 'num', d: 1 },
    { k: 'max', l: 'حداکثر روز رزرو', t: 'num', d: 7 },
    { k: 'pick', l: 'ساعت تحویل', t: 'time', d: '09:00' },
    { k: 'ret', l: 'ساعت بازگرداندن', t: 'time', d: '18:00' },
  ],
  night: [
    { k: 'in', l: 'ساعت ورود', t: 'time', d: '14:00' },
    { k: 'out', l: 'ساعت خروج', t: 'time', d: '12:00' },
    { k: 'min', l: 'حداقل مدت رزرو (شب)', t: 'num', d: null, o: true },
    { k: 'max', l: 'حداکثر مدت رزرو (شب)', t: 'num', d: null, o: true },
    { k: 'cap', l: 'ظرفیت (نفر)', t: 'num', d: null, o: true },
  ],
  week: period('هفته'),
  month: period('ماه'),
}

export const defaults = (unit) => Object.fromEntries(FIELDS[unit].map((f) => [f.k, f.d]))

export function problem(unit, it) {
  const backwards = it.min != null && it.max != null && it.max < it.min
  const order = 'حداکثر کمتر از حداقل است'

  if (unit === 'hour') {
    if (!(it.min >= 1)) return 'حداقل ساعت را وارد کنید'
    if (backwards) return order
    if (!it.from || !it.to) return 'ساعت کاری لازم است'
    if (it.to <= it.from) return 'پایان باید بعد از شروع باشد'
  }
  if (unit === 'day') {
    if (it.multi) {
      if (!(it.min >= 1)) return 'حداقل روز را وارد کنید'
      if (!(it.max >= 1)) return 'حداکثر روز را وارد کنید'
      if (backwards) return order
    }
    if (!it.pick || !it.ret) return 'ساعت تحویل و بازگرداندن لازم است'
  }
  if (unit === 'night') {
    if (!it.in || !it.out) return 'ساعت ورود و خروج لازم است'
    if (backwards) return order
  }
  if (unit === 'week' || unit === 'month') {
    if (!(it.min >= 1)) return 'حداقل مدت را وارد کنید'
    if (backwards) return order
    if (!it.start || !it.end) return 'تاریخ قرارداد را وارد کنید'
    if (it.end <= it.start) return 'پایان باید بعد از شروع باشد'
  }
  return ''
}
