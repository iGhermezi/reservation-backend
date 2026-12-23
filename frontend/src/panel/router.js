import { createRouter, createWebHashHistory } from 'vue-router'
import { NAV } from './data/nav.js'
import DashboardPage from './views/DashboardPage.vue'
import CalendarPage from './views/CalendarPage.vue'
import CustomersPage from './views/CustomersPage.vue'
import SlotsPage from './views/SlotsPage.vue'
import PageSettingsPage from './views/PageSettingsPage.vue'
import ServicesPage from './views/ServicesPage.vue'
import PagePreview from './views/PagePreview.vue'
import FinancePage from './views/FinancePage.vue'
import SettingsHub from './views/settings/SettingsHub.vue'
import PersonalInfoPage from './views/settings/PersonalInfoPage.vue'
import SecurityPage from './views/settings/SecurityPage.vue'
import GeneralSettingsPage from './views/settings/GeneralSettingsPage.vue'
import LoggedOutPage from './views/settings/LoggedOutPage.vue'
import { session } from './stores/session.js'
import { t } from './i18n.js'
import PlaceholderPage from './views/PlaceholderPage.vue'

const routes = NAV.map((n) => ({
  path: n.to,
  name: n.name,
  component: { dashboard: DashboardPage, calendar: CalendarPage, slots: SlotsPage, pagesettings: PageSettingsPage, services: ServicesPage, customers: CustomersPage, finance: FinancePage, settings: SettingsHub }[n.name] ?? PlaceholderPage,
  meta: { title: n.label, tkey: `nav.${n.name}` },
}))

routes.push({ path: '/page-settings/preview', name: 'pagepreview', component: PagePreview, meta: { title: 'پیش‌نمایش صفحه', bare: true } })

routes.push(
  { path: '/settings/personal', name: 'settings-personal', component: PersonalInfoPage, meta: { title: 'اطلاعات شخصی', tkey: 'set.personal' } },
  { path: '/settings/security', name: 'settings-security', component: SecurityPage, meta: { title: 'امنیت', tkey: 'set.security' } },
  { path: '/settings/general', name: 'settings-general', component: GeneralSettingsPage, meta: { title: 'تنظیمات عمومی', tkey: 'set.general' } },
  { path: '/logged-out', name: 'loggedout', component: LoggedOutPage, meta: { title: 'خروج', tkey: 'o.bye', bare: true } },
)

export const router = createRouter({ history: createWebHashHistory(), routes })

router.beforeEach((to) => { if (!session.loggedIn && to.name !== 'loggedout') return { name: 'loggedout' } })
router.afterEach((to) => { document.title = `${to.meta.tkey ? t(to.meta.tkey) : to.meta.title ?? ''} · ${t('shell.brand')}` })
