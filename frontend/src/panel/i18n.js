import { prefs } from './stores/prefs.js'

const DICT = {
  fa: {
    'nav.dashboard': 'داشبورد اصلی', 'nav.calendar': 'تقویم و زمان‌بندی', 'nav.slots': 'اضافه کردن نوبت‌ها', 'nav.pagesettings': 'تنظیمات صفحه',
    'nav.services': 'فعالیت‌ها و موارد قابل رزرو', 'nav.customers': 'مشتریان', 'nav.finance': 'مالی و پرداخت‌ها', 'nav.settings': 'تنظیمات حساب',
    'shell.brand': 'تایما', 'shell.menu': 'منوی اصلی', 'shell.toggle': 'باز و بسته کردن منو', 'shell.close': 'بستن منو', 'shell.notif': 'اعلان‌ها', 'shell.account': 'حساب کاربری', 'shell.version': 'نسخه ۱.۰.۰',
    'common.back': 'بازگشت به تنظیمات حساب', 'common.save': 'ثبت تغییرات', 'common.cancel': 'لغو تغییرات', 'common.close': 'بستن', 'common.saving': 'در حال ذخیره…', 'common.loading': 'در حال دریافت اطلاعات…',
    'set.title': 'تنظیمات حساب', 'set.personal': 'اطلاعات شخصی',
    'set.security': 'امنیت', 'set.general': 'تنظیمات عمومی',
    'set.logout': 'خروج از حساب',
    'set.noname': 'نام خود را وارد کنید',
    'p.title': 'اطلاعات شخصی', 'p.first': 'نام', 'p.last': 'نام خانوادگی', 'p.mobile': 'شماره موبایل', 'p.email': 'ایمیل', 'p.emailOpt': 'ایمیل (اختیاری)',
    'p.saved': 'اطلاعات شخصی ذخیره شد',
    'p.e.first': 'نام را وارد کنید.', 'p.e.last': 'نام خانوادگی را وارد کنید.', 'p.e.mobile': 'شماره موبایل باید با ۰۹ شروع شود و ۱۱ رقم باشد.', 'p.e.email': 'ایمیل معتبر نیست.',
    's.title': 'امنیت', 's.pass': 'تغییر رمز عبور', 's.cur': 'رمز عبور فعلی', 's.new': 'رمز عبور جدید', 's.rep': 'تکرار رمز عبور جدید', 's.show': 'نمایش', 's.hide': 'پنهان',
    's.rule': 'حداقل ۸ نویسه، شامل حرف و عدد.', 's.change': 'تغییر رمز عبور', 's.done': 'رمز عبور تغییر کرد',
    's.weak': 'ضعیف', 's.mid': 'متوسط', 's.strong': 'قوی',
    's.e.cur': 'رمز فعلی را وارد کنید.', 's.e.len': 'رمز جدید باید حداقل ۸ نویسه باشد.', 's.e.mix': 'رمز جدید باید هم حرف داشته باشد هم عدد.', 's.e.same': 'رمز جدید نباید با رمز فعلی یکی باشد.', 's.e.rep': 'تکرار رمز با رمز جدید یکی نیست.',
    's.two': 'ورود دو مرحله‌ای', 's.two.d': 'هنگام ورود، علاوه بر رمز، یک کد پیامکی هم لازم است.', 's.two.on': 'ورود دو مرحله‌ای فعال شد', 's.two.off': 'ورود دو مرحله‌ای غیرفعال شد',
    'g.title': 'تنظیمات عمومی', 'g.lang': 'زبان', 'g.theme': 'ظاهر پنل',
    'g.dark': 'تاریک', 'g.light': 'روشن', 'g.fa': 'فارسی', 'g.en': 'English', 'g.saved': 'تنظیمات ذخیره شد',
    'o.title': 'خروج از حساب', 'o.ask': 'از حساب خود خارج می‌شوید؟', 'o.d': 'برای ورود دوباره به رمز عبور خود نیاز دارید.', 'o.yes': 'بله، خارج شو', 'o.no': 'انصراف',
    'o.bye': 'از حساب خارج شدید', 'o.bye.d': 'برای ادامه دوباره وارد شوید.', 'o.again': 'ورود دوباره',
  },
  en: {
    'nav.dashboard': 'Dashboard', 'nav.calendar': 'Calendar & Scheduling', 'nav.slots': 'Add Slots', 'nav.pagesettings': 'Page Settings',
    'nav.services': 'Services & Bookables', 'nav.customers': 'Customers', 'nav.finance': 'Finance & Payments', 'nav.settings': 'Account Settings',
    'shell.brand': 'Taima', 'shell.menu': 'Main menu', 'shell.toggle': 'Toggle menu', 'shell.close': 'Close menu', 'shell.notif': 'Notifications', 'shell.account': 'Account', 'shell.version': 'Version 1.0.0',
    'common.back': 'Back to account settings', 'common.save': 'Save changes', 'common.cancel': 'Discard changes', 'common.close': 'Close', 'common.saving': 'Saving…', 'common.loading': 'Loading…',
    'set.title': 'Account Settings', 'set.personal': 'Personal information',
    'set.security': 'Security', 'set.general': 'General settings',
    'set.logout': 'Log out',
    'set.noname': 'Add your name',
    'p.title': 'Personal information', 'p.first': 'First name', 'p.last': 'Last name', 'p.mobile': 'Mobile number', 'p.email': 'Email', 'p.emailOpt': 'Email (optional)',
    'p.saved': 'Personal information saved',
    'p.e.first': 'Enter your first name.', 'p.e.last': 'Enter your last name.', 'p.e.mobile': 'The mobile number must start with 09 and have 11 digits.', 'p.e.email': 'This email is not valid.',
    's.title': 'Security', 's.pass': 'Change password', 's.cur': 'Current password', 's.new': 'New password', 's.rep': 'Repeat new password', 's.show': 'Show', 's.hide': 'Hide',
    's.rule': 'At least 8 characters, with letters and numbers.', 's.change': 'Change password', 's.done': 'Password changed',
    's.weak': 'Weak', 's.mid': 'Fair', 's.strong': 'Strong',
    's.e.cur': 'Enter your current password.', 's.e.len': 'The new password must be at least 8 characters.', 's.e.mix': 'The new password needs both letters and numbers.', 's.e.same': 'The new password must differ from the current one.', 's.e.rep': 'The repeated password does not match.',
    's.two': 'Two-step verification', 's.two.d': 'Besides your password, a code sent by SMS is required at login.', 's.two.on': 'Two-step verification turned on', 's.two.off': 'Two-step verification turned off',
    'g.title': 'General settings', 'g.lang': 'Language', 'g.theme': 'Appearance',
    'g.dark': 'Dark', 'g.light': 'Light', 'g.fa': 'فارسی', 'g.en': 'English', 'g.saved': 'Settings saved',
    'o.title': 'Log out', 'o.ask': 'Log out of your account?', 'o.d': 'You will need your password to sign in again.', 'o.yes': 'Yes, log out', 'o.no': 'Cancel',
    'o.bye': 'You are logged out', 'o.bye.d': 'Sign in again to continue.', 'o.again': 'Sign in again',
  },
}

export const t = (k) => DICT[prefs.lang][k] ?? DICT.fa[k] ?? k

export const num = (n) => (prefs.lang === 'fa' ? String(n).replace(/\d/g, (d) => '۰۱۲۳۴۵۶۷۸۹'[d]) : String(n))
