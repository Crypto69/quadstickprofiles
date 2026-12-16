import '@fontsource/atkinson-hyperlegible/400.css'
import '@fontsource/atkinson-hyperlegible/700.css'
import './styles/base.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import { router } from './router'
import { i18n, setupLocale } from './i18n'

// The language is settled before the first paint, so nothing flashes in English
// first. Its file is part of the app: no network wait.
void setupLocale().finally(() => {
  createApp(App).use(createPinia()).use(router).use(i18n).mount('#app')
})
