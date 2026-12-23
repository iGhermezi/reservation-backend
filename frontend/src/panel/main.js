import { createApp } from 'vue'
import './styles/fonts.css'
import './style.css'
import './styles/panel.css'
import './styles/manage.css'
import './styles/pagesettings.css'
import './styles/finance.css'
import './styles/settings.css'
import './styles/responsive.css'
import './styles/theme-light.css'
import App from './App.vue'
import { router } from './router.js'
import { applyPrefs } from './stores/prefs.js'

applyPrefs()
createApp(App).use(router).mount('#app')
