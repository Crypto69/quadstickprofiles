/**
 * An API error in the page's language. The API sends each error's English `detail`
 * plus a `code` and `params` (api/app/errors.py); the words for each code are under
 * "error" in the language files, and the English there is a copy of the API's
 * (scripts/sync_error_messages.py, api/tests/test_error_messages.py).
 *
 * A param may be a sentence part with its own code: one of the errors (under "error")
 * or a finding's (under "finding", e.g. why a filename is refused); the two never
 * share a code. Lists join as a finding's do.
 *
 * Same rule as findingText: in English, or for an error with no code, the server's
 * own text is shown as it is. Elsewhere, a message whose code (or any part's code)
 * the language does not have falls back to the whole English sentence.
 */
import type { FindingParam, FindingPart } from '@/api/types'
import { findingText } from './findings'
import { i18n } from './index'

/** What the API sends beside an error's English `detail`. */
export interface ErrorCode {
  code: string
  params?: Record<string, FindingParam> | null
}

function part(p: FindingPart): string | null {
  const { t, te } = i18n.global
  const key = `error.${p.code}`
  if (!te(key)) {
    // a finding's own sentence inside an error; '' is findingText's English fallback
    // here (no English message given), so it means "no words for it"
    const said = findingText({ code: p.code, params: p.params ?? {}, message: '' })
    return said === '' ? null : said
  }
  const values: Record<string, string> = {}
  for (const [name, v] of Object.entries(p.params ?? {})) {
    const said = param(v)
    if (said === null) return null
    values[name] = said
  }
  return t(key, values)
}

function param(v: FindingParam): string | null {
  if (typeof v === 'string' || typeof v === 'number') return String(v)
  if ('join' in v) {
    const items = v.items.map(param)
    if (items.some((i) => i === null)) return null
    return items.join(i18n.global.t(`findingJoin.${v.join}`))
  }
  return part(v)
}

/** A body's `code` and `params`, when it has them. */
export function errorCode(body: unknown): ErrorCode | null {
  const b = body as { code?: unknown; params?: unknown } | null
  if (!b || typeof b.code !== 'string' || !b.code) return null
  const params = b.params && typeof b.params === 'object' ? (b.params as ErrorCode['params']) : {}
  return { code: b.code, params }
}

/** What to show for an error: `english` itself, or its words in the page's language. */
export function errorText(english: string, coded: ErrorCode | null | undefined): string {
  if (!coded?.code || i18n.global.locale.value === 'en') return english
  return part({ code: coded.code, params: coded.params ?? {} }) ?? english
}
