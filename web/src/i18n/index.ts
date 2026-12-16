/**
 * The app's languages (vue-i18n, Composition API mode).
 *
 * English is the source: `locales/en/` is bundled with the app and is the
 * fallback for any key another language has not translated yet. Each language is
 * a folder of JSON files, one per part of the app, named after its top-level key.
 * The others are loaded on first use, one chunk per language, from the app's own
 * files (offline: nothing is fetched from a server).
 *
 * Which language shows, first match wins:
 *   1. the one the person picked in the language menu (remembered in this browser,
 *      or in the desktop app's own storage);
 *   2. desktop apps: the operating system's languages (`system_languages`), because
 *      the web view only reports the languages the app bundle declares;
 *   3. the browser's languages (`navigator.languages`);
 *   4. English.
 *
 * What is never translated: the keywords that go into a profile (`ps`, `r2`,
 * `mouse_left`...), file names, and anything the device reads. Those come from
 * the catalog and stay as the firmware spells them.
 */
import { createI18n } from 'vue-i18n'
import { desktopApi } from '@/desktop'
import en from './locales/en'

export type MessageSchema = typeof en

declare module 'vue-i18n' {
  // Typed keys: t('nav.profiles') is checked against the English files at build time.
  // eslint-disable-next-line @typescript-eslint/no-empty-object-type
  export interface DefineLocaleMessage extends MessageSchema {}
}

/** Every language the menu offers, each named in its own language. */
export const LOCALES = [
  { code: 'en', name: 'English' },
  { code: 'es', name: 'Español' },
  { code: 'fr', name: 'Français' },
  { code: 'de', name: 'Deutsch' },
  { code: 'pt-BR', name: 'Português (Brasil)' },
  { code: 'ja', name: '日本語' },
  { code: 'zh-CN', name: '简体中文' },
  { code: 'ko', name: '한국어' },
] as const

export type Locale = (typeof LOCALES)[number]['code']

const CODES: readonly string[] = LOCALES.map((l) => l.code)

/** Picked in the menu. Only an explicit choice is kept here. */
export const CHOICE_KEY = 'qs.locale'
/** What the desktop app last said the system uses, so the next launch starts in it. */
export const SYSTEM_KEY = 'qs.locale.system'

export const i18n = createI18n({
  legacy: false,
  locale: 'en' as Locale,
  fallbackLocale: 'en',
  // Only English at start; the others arrive through load(). The cast tells the
  // types which languages there will be.
  messages: { en } as Record<Locale, MessageSchema>,
  // A missing key falls back to English on purpose while translations catch up;
  // the locale tests are what catch a key that is missing everywhere.
  missingWarn: false,
  fallbackWarn: false,
})

const TRADITIONAL_CHINESE = /^zh[-_](hant|tw|hk|mo)\b/i

/**
 * The first supported language in `wanted` (BCP 47 tags, most wanted first).
 * An exact match wins, then the same language in another region: "es-MX" → "es",
 * "pt-PT" → "pt-BR", "fr-CA" → "fr", "zh-SG" → "zh-CN". Null when none is supported.
 */
export function matchLocale(wanted: readonly string[]): Locale | null {
  for (const tag of wanted) {
    if (!tag) continue
    // Simplified Chinese is not offered to someone who reads Traditional
    // (zh-TW, zh-HK, zh-MO, zh-Hant): their next language, or English, instead.
    if (TRADITIONAL_CHINESE.test(tag)) continue
    const exact = CODES.find((c) => c.toLowerCase() === tag.toLowerCase())
    if (exact) return exact as Locale
    const base = tag.toLowerCase().split(/[-_]/)[0]
    const sameLanguage = CODES.find((c) => c.toLowerCase().split('-')[0] === base)
    if (sameLanguage) return sameLanguage as Locale
  }
  return null
}

const loaders = import.meta.glob<{ default: MessageSchema }>(['./locales/*/index.ts', '!./locales/en/index.ts'])

async function load(locale: Locale): Promise<void> {
  if (i18n.global.availableLocales.includes(locale)) return
  const loader = loaders[`./locales/${locale}/index.ts`]
  if (!loader) throw new Error(`no messages for ${locale}`)
  i18n.global.setLocaleMessage(locale, (await loader()).default)
}

function stored(key: string): string | null {
  try {
    return localStorage.getItem(key)
  } catch {
    return null // storage refused (a locked-down browser): detection still works
  }
}

function store(key: string, value: string): void {
  try {
    localStorage.setItem(key, value)
  } catch {
    /* not remembered, but still used for this visit */
  }
}

/**
 * Desktop apps: the shell's own words (its message boxes, the Save dialog's title,
 * the drive refusals) follow the page's language (desktop/words.py).
 */
function tellDesktop(locale: Locale): void {
  try {
    void Promise.resolve(desktopApi()?.set_language?.(locale)).catch(() => {
      /* an older build, or the bridge going away: its words stay as they were */
    })
  } catch {
    /* the same */
  }
}

/** Load a language and show it. `<html lang>` follows, for screen readers. */
export async function setLocale(locale: Locale): Promise<void> {
  try {
    await load(locale)
  } catch {
    locale = 'en' // a broken chunk must not leave the app without words
  }
  i18n.global.locale.value = locale
  if (typeof document !== 'undefined') document.documentElement.lang = locale
  tellDesktop(locale)
}

/** The menu: show this language and remember it was chosen. */
export async function chooseLocale(locale: Locale): Promise<void> {
  store(CHOICE_KEY, locale)
  await setLocale(locale)
}

/** The language to start in, without asking the desktop app (it may not be ready yet). */
export function initialLocale(): Locale {
  const browser = typeof navigator === 'undefined' ? [] : [...(navigator.languages ?? []), navigator.language]
  return (
    matchLocale([stored(CHOICE_KEY) ?? '']) ??
    matchLocale([stored(SYSTEM_KEY) ?? '']) ??
    matchLocale(browser) ??
    'en'
  )
}

/**
 * Desktop apps: once the bridge is up, follow the system's language unless the
 * person picked one. Remembers the answer so the next launch starts in it.
 */
export async function followSystemLanguage(): Promise<void> {
  if (stored(CHOICE_KEY)) return
  const langs = (await desktopApi()?.system_languages?.()) ?? []
  const match = matchLocale(langs)
  if (!match) return
  store(SYSTEM_KEY, match)
  if (match !== i18n.global.locale.value) await setLocale(match)
}

/** Start-up: show the best language now, then let the desktop app correct it. */
export async function setupLocale(): Promise<void> {
  await setLocale(initialLocale())
  if (typeof window === 'undefined') return
  if (desktopApi()) void followSystemLanguage()
  else {
    window.addEventListener(
      'pywebviewready',
      () => {
        tellDesktop(i18n.global.locale.value)
        void followSystemLanguage()
      },
      { once: true },
    )
  }
}
