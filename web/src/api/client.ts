// Typed client for the FastAPI service. Every path is relative, so the same build
// works behind the nginx proxy and against the Vite dev proxy.
import type {
  Backup, Catalog, ConvertResult, GameImportResult, GameList, GameSample, GameSummary, ImportResult, Prefs, Profile,
  ProfileCreate, ProfilePatch,
  ProfileSummary, Validation,
} from './types'
import type { TesterSpec } from '@/tester/decode'
import { errorCode, errorText, type ErrorCode } from '@/i18n/errors'
import { i18n } from '@/i18n'

export const API_BASE = '/api'

/**
 * `?lang=xx` for the page's language, read when the URL is built; nothing for English,
 * which is what the API speaks without one. Used by the catalog and the printed sheets.
 */
function langQuery(lang: string = i18n.global.locale.value) {
  return lang && lang !== 'en' ? `?lang=${encodeURIComponent(lang)}` : ''
}

/**
 * Sent on every request so the API can tell the app apart from a cross-site form
 * post (api/app/csrf.py). A custom header cannot be set by a `<form>`, an `<img>`
 * or a `<script>` tag, which is the whole class of "simple" requests that reach
 * the API without a CORS preflight. Not a secret and not a token — there is no
 * login (single-user), so this plus the server's Origin check *is* the CSRF
 * defence. Change it here and in api/app/csrf.py together.
 */
export const REQUESTED_WITH_HEADER = 'X-Requested-With'
export const REQUESTED_WITH = 'QuadStickProfileStudio'

/**
 * An API error that carries the validation findings, so the UI can say *why*. The
 * message is in the page's language (see messageFrom); `code` is which sentence it
 * is, when the API said.
 */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
    readonly validation?: Validation,
    readonly code?: ErrorCode | null,
  ) {
    super(message)
    this.name = 'ApiError'
  }

  /** Export and convert are refused with 409 while validation errors exist. */
  get isValidationBlock() {
    return this.status === 409
  }
}

type Query = Record<string, string | number | boolean | undefined | null>

function qs(params?: Query) {
  if (!params) return ''
  const p = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== '') p.set(k, String(v))
  }
  const s = p.toString()
  return s ? `?${s}` : ''
}

/**
 * FastAPI's error shapes: a string detail, a 422 validation list, or our 409 object.
 * The API also says which sentence it is (`code` and `params`, api/app/errors.py), so
 * the message is in the page's language; in English it is the server's text as sent.
 * A 422 list is pydantic's own words: other languages get one sentence naming the fields.
 */
function messageFrom(status: number, body: unknown): { message: string; validation?: Validation } {
  const detail = (body as { detail?: unknown } | null)?.detail
  const coded = errorCode(body)
  const failed = () =>
    errorText(`Request failed (${status})`, { code: 'request_failed', params: { status } })
  if (typeof detail === 'string') return { message: errorText(detail, coded) }
  if (Array.isArray(detail)) {
    // 422 from Pydantic: [{loc: [...], msg: "..."}]
    const parts = detail.map((d: { loc?: unknown[]; msg?: string }) => {
      const where = (d.loc ?? []).filter((x) => x !== 'body').join('.')
      return where ? `${where}: ${d.msg}` : String(d.msg)
    })
    const joined = parts.join('; ')
    if (!joined) {
      return {
        message: errorText(`Request rejected (${status})`, { code: 'request_rejected', params: { status } }),
      }
    }
    return { message: errorText(joined, coded) }
  }
  if (detail && typeof detail === 'object') {
    const d = detail as { message?: string; validation?: Validation }
    return {
      message: d.message === undefined ? failed() : errorText(d.message, coded),
      validation: d.validation,
    }
  }
  return { message: failed() }
}

async function raise(res: Response): Promise<never> {
  let body: unknown = null
  try {
    body = await res.json()
  } catch {
    /* a non-JSON error body (nginx, a proxy) leaves body null */
  }
  const { message, validation } = messageFrom(res.status, body)
  throw new ApiError(res.status, message, validation, errorCode(body))
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  // Headers, not a spread: an init may already carry Content-Type (json()) and a
  // FormData body must keep its browser-generated multipart boundary, so never
  // set Content-Type here.
  const headers = new Headers(init?.headers)
  headers.set(REQUESTED_WITH_HEADER, REQUESTED_WITH)
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers })
  if (!res.ok) await raise(res)
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

function json(method: string, body: unknown): RequestInit {
  return { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
}

/** A file download: returns the bytes plus the filename the server chose. */
export interface Download {
  blob: Blob
  filename: string
  /**
   * Where the api container also wrote it (the exports/ share), already decoded.
   * The server percent-encodes it (api/app/headers.py) because header values are
   * Latin-1 and a home directory can be called Łukasz; an ASCII path is unchanged.
   */
  exportPath: string | null
  /**
   * Desktop app only: where the file is now, once handed over (`saveBlob`). The
   * exports folder in most builds; in the Mac App Store build, wherever the person
   * picked in the Save dialog, or null when they cancelled it.
   */
  savedPath?: string | null
}

/** Undo the server's percent-encoding of `X-Export-Path`. A malformed value is
 *  shown as-is rather than throwing: the export itself already succeeded. */
function exportPathFrom(res: Response): string | null {
  const raw = res.headers.get('X-Export-Path')
  if (raw === null) return null
  try {
    return decodeURIComponent(raw)
  } catch {
    return raw
  }
}

function filenameFrom(res: Response, fallback: string) {
  const cd = res.headers.get('Content-Disposition') ?? ''
  return /filename="?([^";]+)"?/.exec(cd)?.[1] ?? fallback
}

async function download(path: string, fallback: string): Promise<Download> {
  const res = await fetch(`${API_BASE}${path}`)
  if (!res.ok) await raise(res)
  return {
    blob: await res.blob(),
    filename: filenameFrom(res, fallback),
    exportPath: exportPathFrom(res),
  }
}

export const api = {
  health: () => request<{ status: string }>('/health'),

  /** The catalog with its labels in `lang` (the page's language unless given). */
  catalog: (lang?: string) => request<Catalog>(`/catalog${langQuery(lang)}`),

  listProfiles: (opts?: { q?: string; validate?: boolean; templates?: boolean }) =>
    request<ProfileSummary[]>(
      `/profiles${qs({ q: opts?.q, validate: opts?.validate, templates: opts?.templates })}`,
    ),

  /** Start a profile from a starter one; the copy is never itself a starter. */
  createFromTemplate: (
    templateId: number,
    body: { name: string; csv_filename: string; game?: string },
  ) => request<Profile>(`/profiles/from-template/${templateId}`, json('POST', body)),

  getProfile: (id: number) => request<Profile>(`/profiles/${id}`),

  createProfile: (body: ProfileCreate) => request<Profile>('/profiles', json('POST', body)),

  replaceProfile: (id: number, body: ProfileCreate) =>
    request<Profile>(`/profiles/${id}`, json('PUT', body)),

  patchProfile: (id: number, body: ProfilePatch) =>
    request<Profile>(`/profiles/${id}`, json('PATCH', body)),

  deleteProfile: (id: number) => request<void>(`/profiles/${id}`, { method: 'DELETE' }),

  duplicateProfile: (id: number, opts?: { name?: string; csv_filename?: string }) =>
    request<Profile>(`/profiles/${id}/duplicate${qs(opts)}`, { method: 'POST' }),

  convertProfile: (id: number, body: { target: string; name?: string; csv_filename?: string }) =>
    request<ConvertResult>(`/profiles/${id}/convert`, json('POST', body)),

  importProfile: (file: File, opts?: { game?: string; name?: string; firmware?: number }) => {
    const form = new FormData()
    form.append('file', file)
    if (opts?.game) form.append('game', opts.game)
    if (opts?.name) form.append('name', opts.name)
    if (opts?.firmware) form.append('firmware', String(opts.firmware))
    return request<ImportResult>('/profiles/import', { method: 'POST', body: form })
  },

  // ---------------------------------------------------------------- game lists
  /** Every game list's name and game modes: small, to search and pick from. */
  games: () => request<GameSummary[]>('/games'),

  /** One game list whole: what each button does in each game mode. */
  game: (name: string) => request<GameList>(`/games/${encodeURIComponent(name)}`),

  /** Upload a Markdown game list; it replaces the list of the same game. */
  importGame: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<GameImportResult>('/games/import', { method: 'POST', body: form })
  },

  /** The bundled game lists, to download one as a sample. */
  gameSamples: () => request<GameSample[]>('/games/samples'),
  /** One bundled game list, byte for byte (written to exports/ for the desktop app). */
  gameSample: (file: string) => download(`/games/samples/${encodeURIComponent(file)}`, file),
  deleteGame: (game: string) => request<void>(`/games/${encodeURIComponent(game)}`, { method: 'DELETE' }),

  validateProfile: (id: number) => request<Validation>(`/profiles/${id}/validate`),

  /** Live checks for an unsaved document; writes nothing. */
  validateDocument: (body: ProfileCreate) =>
    request<Validation>('/profiles/validate', json('POST', body)),

  exportCsv: (id: number, filename?: string) =>
    download(`/profiles/${id}/export.csv${qs({ filename })}`, filename ?? 'profile.csv'),

  exportXlsx: (id: number, filename?: string) =>
    download(`/profiles/${id}/export.xlsx${qs({ filename })}`, filename ?? 'profile.xlsx'),

  /** The printed sheets come in the page's language. */
  cardUrl: (id: number) => `${API_BASE}/profiles/${id}/card.html${langQuery()}`,

  /** The compact three-column cheat sheet: game action | QuadStick | console button. */
  summaryUrl: (id: number) => `${API_BASE}/profiles/${id}/summary.html${langQuery()}`,

  /** Every control down the side, every mode across the top (after QCM's reference sheet). */
  controlsUrl: (id: number) => `${API_BASE}/profiles/${id}/controls.html${langQuery()}`,

  // ---------------------------------------------------------------- global prefs
  /**
   * The device's own settings (prefs.csv), underneath every profile. Which
   * emulation modes hide the flash drive depends on the firmware, so every call
   * carries the firmware the page is showing; the API falls back to its default
   * when none is given.
   */
  getPrefs: (firmware?: number | null) => request<Prefs>(`/prefs${qs({ firmware })}`),

  putPrefs: (preferences: Record<string, string>, firmware?: number | null) =>
    request<Prefs>(`/prefs${qs({ firmware })}`, json('PUT', { preferences })),

  importPrefs: (file: File, firmware?: number | null) => {
    const form = new FormData()
    form.append('file', file)
    return request<Prefs>(`/prefs/import${qs({ firmware })}`, { method: 'POST', body: form })
  },

  exportPrefs: (firmware?: number | null) =>
    download(`/prefs/export.csv${qs({ firmware })}`, 'prefs.csv'),

  // ---------------------------------------------------------------- drive backups
  /** Every backup of the QuadStick's flash drive, newest first. Names and sizes only. */
  listBackups: () => request<Backup[]>('/backups'),

  /** Store every file read off the drive; `path` is where it sits on the drive. */
  createBackup: (files: { path: string; data: Blob }[]) => {
    const form = new FormData()
    for (const f of files) {
      form.append('files', f.data, f.path.split('/').pop())
      form.append('paths', f.path)
    }
    return request<Backup>('/backups', { method: 'POST', body: form })
  },

  /** The backup as one .zip whose top level is the drive's; also written to exports/. */
  downloadBackup: (id: number, filename: string) =>
    download(`/backups/${id}/download.zip${qs({ filename })}`, filename),

  deleteBackup: (id: number) => request<void>(`/backups/${id}`, { method: 'DELETE' }),

  // ---------------------------------------------------------------- tester
  /** Which report bit is which input in each qstest mode (core/qsprofile/tester.py). */
  testerSpec: () => request<TesterSpec>('/tester/spec'),

  /** The qstest profile the tester page reads; also written to exports/. */
  exportTesterProfile: () => download('/tester/qstest.csv', 'qstest.csv'),
}

export type Api = typeof api
