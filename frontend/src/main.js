import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { createI18n } from 'vue-i18n'
import App from './App.vue'
import router from './router'
import en from './i18n/en.json'
import pl from './i18n/pl.json'
import './assets/styles/base.css'

// Default UI language is English; the choice is persisted in localStorage
// and can be changed from Settings.
const savedLang = localStorage.getItem('tv-lang') || 'en'

const i18n = createI18n({
  legacy: false,
  locale: savedLang,
  fallbackLocale: 'en',
  messages: { en, pl },
})

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(i18n)
app.mount('#app')
