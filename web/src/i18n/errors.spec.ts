import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, api } from '@/api/client'
import { i18n, setLocale } from '@/i18n'
import { errorText } from '@/i18n/errors'
import { stubFetch, validation } from '@/test/factories'
import en from './locales/en'

function json(status: number, body: unknown) {
  return { status, body: JSON.stringify(body), headers: { 'Content-Type': 'application/json' } }
}

async function messageOf(p: Promise<unknown>): Promise<string> {
  try {
    await p
  } catch (e) {
    return (e as ApiError).message
  }
  throw new Error('did not reject')
}

beforeEach(() => vi.unstubAllGlobals())
afterEach(() => setLocale('en'))

describe('an API error in the page language', () => {
  it('shows the server English as it is, in English', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/profiles/7': json(404, {
          detail: 'Profile 7 not found',
          code: 'profile_not_found',
          params: { id: 7 },
        }),
      }),
    )
    expect(await messageOf(api.getProfile(7))).toBe('Profile 7 not found')
  })

  it('says a coded error in the language, with a finding part inside it', async () => {
    await setLocale('es')
    i18n.global.mergeLocaleMessage('es', {
      error: { csv_filename_refused: 'csv_filename: {problem}' },
      finding: { filename_whitespace: "'{name}' tiene espacios" },
    } as never)
    vi.stubGlobal(
      'fetch',
      stubFetch({
        'POST /api/profiles/1/duplicate?csv_filename=a+b.csv': json(422, {
          detail: "csv_filename: 'a b.csv' contains whitespace; use _ or - between words",
          code: 'csv_filename_refused',
          params: { problem: { code: 'filename_whitespace', params: { name: 'a b.csv' } } },
        }),
      }),
    )
    expect(await messageOf(api.duplicateProfile(1, { csv_filename: 'a b.csv' }))).toBe(
      "csv_filename: 'a b.csv' tiene espacios",
    )
  })

  it('translates the message of a refusal that carries findings, and keeps the findings', async () => {
    expect.assertions(4)
    await setLocale('es')
    i18n.global.mergeLocaleMessage('es', { error: { export_refused: 'Exportación rechazada' } } as never)
    const v = validation({ errors: 1 })
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/profiles/1/export.csv': json(409, {
          detail: { message: 'Export refused: fix the validation errors first', validation: v },
          code: 'export_refused',
          params: {},
        }),
      }),
    )
    try {
      await api.exportCsv(1)
    } catch (e) {
      const err = e as ApiError
      expect(err.message).toBe('Exportación rechazada')
      expect(err.isValidationBlock).toBe(true)
      expect(err.validation?.errors).toBe(1)
      expect(err.code?.code).toBe('export_refused')
    }
  })

  it('gives a schema 422 one sentence naming the fields, not pydantic English', async () => {
    await setLocale('fr')
    i18n.global.mergeLocaleMessage('fr', { error: { request_invalid_fields: 'Champs refusés : {fields}' } } as never)
    vi.stubGlobal(
      'fetch',
      stubFetch({
        'POST /api/profiles': json(422, {
          detail: [{ loc: ['body', 'csv_filename'], msg: 'Field required' }],
          code: 'request_invalid_fields',
          params: { fields: 'csv_filename' },
        }),
      }),
    )
    expect(await messageOf(api.createProfile({ name: 'x', csv_filename: '' }))).toBe(
      'Champs refusés : csv_filename',
    )
  })

  it('keeps the English 422 list as it always was', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        'POST /api/profiles': json(422, {
          detail: [{ loc: ['body', 'csv_filename'], msg: 'Field required' }],
          code: 'request_invalid_fields',
          params: { fields: 'csv_filename' },
        }),
      }),
    )
    expect(await messageOf(api.createProfile({ name: 'x', csv_filename: '' }))).toBe(
      'csv_filename: Field required',
    )
  })

  it("translates the page's own words for a body that is not JSON", async () => {
    await setLocale('de')
    i18n.global.mergeLocaleMessage('de', { error: { request_failed: 'Anfrage fehlgeschlagen ({status})' } } as never)
    vi.stubGlobal('fetch', stubFetch({ '/api/backups': { status: 502, body: '<html>502</html>' } }))
    expect(await messageOf(api.listBackups())).toBe('Anfrage fehlgeschlagen (502)')
  })

  it('falls back to the English sentence when the language has no words for it', async () => {
    await setLocale('ja')
    expect(errorText('Profile 7 not found', { code: 'no_such_error', params: { id: 7 } })).toBe(
      'Profile 7 not found',
    )
    i18n.global.mergeLocaleMessage('ja', { error: { t_outer: '{inner}' } } as never)
    expect(errorText('English', { code: 't_outer', params: { inner: { code: 'no_such_part' } } })).toBe(
      'English',
    )
  })
})

describe('the English error messages', () => {
  // the page's English must come out exactly as the API writes it
  // (api/tests/test_error_messages.py holds the API's side)
  for (const [code, template] of Object.entries(en.error as Record<string, string>)) {
    it(`${code} renders as the API writes it`, () => {
      const names = [...template.matchAll(/\{(\w+)\}/g)].map((m) => m[1]!)
      const values = Object.fromEntries(names.map((n) => [n, `<${n}>`]))
      const expected = template.replace(/\{(\w+)\}/g, (_, n: string) => `<${n}>`)
      expect(i18n.global.t(`error.${code}` as never, values)).toBe(expected)
    })
  }
})
