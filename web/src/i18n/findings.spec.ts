import { afterEach, describe, expect, it } from 'vitest'
import { i18n, setLocale } from '@/i18n'
import { findingText } from '@/i18n/findings'
import en from './locales/en.json'

afterEach(() => setLocale('en'))

describe('findingText', () => {
  it('shows the server English as it is, in English', () => {
    expect(findingText({ message: 'Row 4: whatever', code: 'row_prefix', params: { row: 4 } })).toBe('Row 4: whatever')
  })

  it('shows the English for a finding with no code, in any language', async () => {
    await setLocale('es')
    expect(findingText({ message: 'Something old', code: null })).toBe('Something old')
  })

  it('says a coded finding in the language, nested parts and lists included', async () => {
    await setLocale('es')
    i18n.global.mergeLocaleMessage('es', {
      finding: { t_outer: 'Fila {row}: {inner}', t_inner: 'pulsa {inputs}' },
      findingJoin: { then: ' y luego ' },
    } as never)
    const f = {
      message: 'English',
      code: 't_outer',
      params: { row: 3, inner: { code: 't_inner', params: { inputs: { join: 'then', items: ['lip', 'push'] } } } },
    }
    expect(findingText(f)).toBe('Fila 3: pulsa lip y luego push')
  })

  it('falls back to the whole English sentence when any part has no words yet', async () => {
    await setLocale('es')
    i18n.global.mergeLocaleMessage('es', { finding: { t_outer: 'Fila {row}: {inner}' } } as never)
    const f = { message: 'Row 3: English part', code: 't_outer', params: { row: 3, inner: { code: 'no_such_code' } } }
    expect(findingText(f)).toBe('Row 3: English part')
  })
})

describe('the English finding messages', () => {
  // vue-i18n reads | @ { } as syntax and might trim; the page's English must come out
  // exactly as core writes it (tests/test_messages.py holds core's side).
  for (const [code, template] of Object.entries(en.finding)) {
    it(`${code} renders as core writes it`, () => {
      const names = [...template.matchAll(/\{(\w+)\}/g)].map((m) => m[1]!)
      const values = Object.fromEntries(names.map((n) => [n, `<${n}>`]))
      const expected = template.replace(/\{(\w+)\}/g, (_, n: string) => `<${n}>`)
      expect(i18n.global.t(`finding.${code}`, values)).toBe(expected)
    })
  }
  it('keeps the spaces around the list joiners', () => {
    expect(i18n.global.t('findingJoin.then')).toBe(' then ')
    expect(i18n.global.t('findingJoin.semicolon')).toBe('; ')
  })
})
