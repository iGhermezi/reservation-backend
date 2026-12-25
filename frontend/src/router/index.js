import { createRouter, createWebHistory } from 'vue-router'

import MainLayout from '../layouts/MainLayout.vue'
import HomeView from '../views/HomeView.vue'
import LoginPage from '../views/auth/LoginPage.vue'
import VerifyCodePage from '../views/auth/VerifyCodePage.vue'
import BusinessRegisterPage from '../views/auth/BusinessRegisterPage.vue'
import SetPasswordPage from '../views/auth/SetPasswordPage.vue'
import CreateBusinessPage from '../views/auth/CreateBusinessPage.vue'

const stepsFlow = [
  'business-category',
  'business-location',
  'business-services',
  'business-schedule',
  'business-pricing',
  'business-profile',
]

const routes = [
  { path: '/login', name: 'login', component: LoginPage },
  { path: '/business/login', name: 'business-login', component: LoginPage },
  { path: '/verify-code', name: 'verify-code', component: VerifyCodePage, beforeEnter: (to) => (to.query.phone ? true : { name: 'login' }) },
  { path: '/business-register', name: 'business-register', component: BusinessRegisterPage },
  { path: '/set-password', name: 'set-password', component: SetPasswordPage },
  { path: '/create-business', name: 'create-business', component: CreateBusinessPage },

  {
    path: '/business',
    component: () => import('../layouts/BusinessLayout.vue'),
    children: [
      {
        path: 'steps/:step(\\d+)?',
        name: 'business-steps',
        beforeEnter: (to) => {
          const n = Number(to.params.step ?? 1)
          if (n > 1) return { name: stepsFlow[Math.min(n - 2, stepsFlow.length - 1)] }
        },
        component: () => import('../views/business/BusinessStepsPage.vue'),
      },
      { path: 'category', name: 'business-category', component: () => import('../views/business/CategoryStep.vue') },
      { path: 'location', name: 'business-location', component: () => import('../views/business/LocationStep.vue') },
      { path: 'services', name: 'business-services', component: () => import('../views/business/ServicesStep.vue') },
      { path: 'schedule', name: 'business-schedule', component: () => import('../views/business/ScheduleModelStep.vue') },
      { path: 'schedule/timed', name: 'business-schedule-timed', component: () => import('../views/business/ScheduleTimedStep.vue') },
      { path: 'schedule/capacity', name: 'business-schedule-capacity', component: () => import('../views/business/ScheduleCapacityStep.vue') },
      { path: 'schedule/units', name: 'business-schedule-units', redirect: { name: 'business-schedule' } },
      { path: 'schedule/rules', name: 'business-schedule-rules', redirect: { name: 'business-schedule' } },
      { path: 'pricing', name: 'business-pricing', component: () => import('../views/business/PricingStep.vue') },
      { path: 'profile', name: 'business-profile', component: () => import('../views/business/ProfileStep.vue') },
    ],
  },
  {
    path: '/business/preview',
    name: 'business-preview',
    props: { mode: 'preview' },
    component: () => import('../views/business/PublicPageLoader.vue'),
  },
  {
    path: '/b/:slug',
    name: 'public-page',
    props: (r) => ({ mode: 'public', slug: r.params.slug }),
    component: () => import('../views/business/PublicPageLoader.vue'),
  },

  {
    path: '/',
    component: MainLayout,
    children: [
      { path: '', name: 'home', component: HomeView },
      { path: 'listings', name: 'listings', component: () => import('../views/ListingsView.vue') },
      // صفحه‌ی جزئیات آگهی هنوز ساخته نشده است
      { path: 'listings/:id', redirect: { name: 'listings' } },
      { path: 'my-bookings', name: 'my-bookings', component: () => import('../views/MyBookingsPage.vue') },
      { path: 'about', name: 'about', component: () => import('../views/AboutPage.vue') },
      { path: 'legal', name: 'legal', component: () => import('../views/LegalPage.vue') },
      { path: 'terms', redirect: '/legal' },
      { path: 'privacy', redirect: { path: '/legal', hash: '#privacy' } },
      { path: ':pathMatch(.*)*', component: () => import('../views/NotFoundView.vue') },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to) {
    if (to.hash) {
      return { el: to.hash, top: 90, behavior: 'smooth' }
    }
    return { top: 0 }
  },
})

export default router