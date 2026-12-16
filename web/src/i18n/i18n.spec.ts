import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import {
  CHOICE_KEY,
  LOCALES,
  SYSTEM_KEY,
  chooseLocale,
  followSystemLanguage,
  i18n,
  initialLocale,
  matchLocale,
  setLocale,
} from '@/i18n'
import LanguagePicker from '@/components/LanguagePicker.vue'
import en from './locales/en.json'

type Tree = { [k: string]: string | Tree }

const files = import.meta.glob<Tree>('./locales/*.json', { eager: true, import: 'default' })

function flatten(tree: Tree, prefix = ''): Record<string, string> {
  const out: Record<string, string> = {}
  for (const [k, v] of Object.entries(tree)) {
    const key = prefix ? `${prefix}.${k}` : k
    if (typeof v === 'string') out[key] = v
    else Object.assign(out, flatten(v, key))
  }
  return out
}

const placeholders = (s: string) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort()
const branches = (s: string) => s.split('|').length

const source = flatten(en as Tree)

describe('the language files', () => {
  it('has a file for every language the menu offers, and no other', () => {
    const codes = Object.keys(files).map((p) => p.replace('./locales/', '').replace('.json', ''))
    expect(codes.sort()).toEqual(LOCALES.map((l) => l.code).sort())
  })

  for (const { code } of LOCALES.filter((l) => l.code !== 'en')) {
    describe(code, () => {
      const messages = flatten(files[`./locales/${code}.json`]!)

      it('translates every English message (a shipped language has no English holes)', () => {
        expect(Object.keys(source).filter((k) => !(k in messages))).toEqual([])
      })

      it('has nothing English has dropped', () => {
        expect(Object.keys(messages).filter((k) => !(k in source))).toEqual([])
      })

      it('keeps every {placeholder} and plural form of the English', () => {
        for (const [k, text] of Object.entries(messages)) {
          const english = source[k]
          if (english === undefined) continue
          expect(placeholders(text), k).toEqual(placeholders(english))
          expect(branches(text), k).toBe(branches(english))
        }
      })
    })
  }
})

describe('matchLocale', () => {
  it('takes an exact match, then the same language from another region', () => {
    expect(matchLocale(['pt-BR'])).toBe('pt-BR')
    expect(matchLocale(['es-MX'])).toBe('es')
    expect(matchLocale(['pt-PT'])).toBe('pt-BR')
    expect(matchLocale(['fr_CA'])).toBe('fr')
    expect(matchLocale(['de-CH', 'fr'])).toBe('de')
  })

  it('skips languages it does not have', () => {
    expect(matchLocale(['ja-JP', 'es-AR'])).toBe('es')
    expect(matchLocale(['ja-JP'])).toBeNull()
    expect(matchLocale([])).toBeNull()
  })
})

describe('choosing a language', () => {
  beforeEach(() => localStorage.clear())
  afterEach(async () => {
    delete window.pywebview
    await setLocale('en')
  })

  it('loads the language, shows it and sets <html lang> for screen readers', async () => {
    await setLocale('es')
    expect(i18n.global.locale.value).toBe('es')
    expect(i18n.global.t('nav.profiles')).toBe('Perfiles')
    expect(document.documentElement.lang).toBe('es')
  })

  it('remembers a language picked in the menu, over the browser', async () => {
    await chooseLocale('de')
    expect(localStorage.getItem(CHOICE_KEY)).toBe('de')
    expect(initialLocale()).toBe('de')
  })

  it('pluralises', async () => {
    await setLocale('fr')
    expect(i18n.global.t('findings.moreNotShown', { n: 1 }, 1)).toBe('1 autre note non affichée.')
    expect(i18n.global.t('findings.moreNotShown', { n: 3 }, 3)).toBe('3 autres notes non affichées.')
  })

  it('desktop app: follows the system language and remembers it for the next launch', async () => {
    window.pywebview = { api: { system_languages: async () => ['pt-BR', 'en-US'] } as never }
    await followSystemLanguage()
    expect(i18n.global.locale.value).toBe('pt-BR')
    expect(localStorage.getItem(SYSTEM_KEY)).toBe('pt-BR')
    expect(initialLocale()).toBe('pt-BR')
  })

  it('desktop app: a language picked in the menu beats the system', async () => {
    await chooseLocale('fr')
    window.pywebview = { api: { system_languages: async () => ['de-DE'] } as never }
    await followSystemLanguage()
    expect(i18n.global.locale.value).toBe('fr')
  })

  it('desktop app built before languages: stays as it is', async () => {
    window.pywebview = { api: {} as never }
    await followSystemLanguage()
    expect(i18n.global.locale.value).toBe('en')
  })
})

describe('LanguagePicker', () => {
  beforeEach(() => localStorage.clear())
  afterEach(() => setLocale('en'))

  it('names every language in itself and switches on pick', async () => {
    const w = mount(LanguagePicker)
    const options = w.findAll('option')
    expect(options.map((o) => o.text())).toEqual(LOCALES.map((l) => l.name))
    expect(options[1]!.attributes('lang')).toBe('es')
    expect(w.find('.sr-only').text()).toBe('Language')

    await w.find('select').setValue('es')
    await new Promise((r) => setTimeout(r, 0)) // the Spanish file loads
    expect(i18n.global.locale.value).toBe('es')
    expect(localStorage.getItem(CHOICE_KEY)).toBe('es')
    expect(w.find('.sr-only').text()).toBe('Idioma')
  })
})
