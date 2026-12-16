/**
 * A finding in the page's language. The API sends each finding's English `message`
 * plus a `code` and `params` (core/qsprofile/messages.py); the words for each code are
 * under "finding" in the language files, and the English there is a copy of core's
 * (scripts/sync_finding_messages.py, tests/test_messages.py).
 *
 * In English, or for a finding with no code, the server's own text is shown as it
 * is. Elsewhere, a message whose code (or any part's code) the language does not
 * have falls back to the whole English sentence rather than a half-translated one.
 */
import type { Finding, FindingParam, FindingPart } from '@/api/types'
import { i18n } from './index'

type Values = Record<string, string>

function part(p: FindingPart): string | null {
  const { t, te } = i18n.global
  const key = `finding.${p.code}`
  if (!te(key)) return null
  const values: Values = {}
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

/** What to show for this finding. Reactive in a component: it follows the language. */
export function findingText(f: Pick<Finding, 'message' | 'code' | 'params'>): string {
  if (!f.code || i18n.global.locale.value === 'en') return f.message
  return part({ code: f.code, params: f.params ?? {} }) ?? f.message
}
