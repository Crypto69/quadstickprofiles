// Mirrors api/app/schemas.py. Outputs are always PlayStation names on the wire;
// `console` decides what the user sees and what an export writes.
export type Console = 'playstation' | 'xbox'
export type Severity = 'error' | 'warning' | 'info'
/** A mode's C3 cell: how that mode reaches the console. Per mode, never per profile. */
export type Channel = 'none' | 'usb' | 'bluetooth' | 'both'
export type MappingKind = 'mapping' | 'preference'

export interface InputEntry {
  name: string
  kind: string | null // mouthpiece | side | lip | joystick | digital | usb | legacy
  tube: string | null
  action: string | null // sip | puff, or a joystick direction
  strength: string | null // hard | soft, or a joystick ring
  label: string | null
  jack: string | null // digital_in_* -> the physical jack it lives on
}

export interface OutputEntry {
  name: string // canonical (PlayStation)
  grp: string | null
  ps_glyph: string | null
  xbox_name: string | null
  xbox_glyph: string | null
  label: string | null
}

export interface FunctionEntry {
  name: string
  max_params: number | null
  description: string | null
}

export type PreferenceEditor = 'integer' | 'toggle' | 'choice' | 'text'

export interface PreferenceEntry {
  label: string
  /** The category's name, in the language the catalog was asked for. */
  category: string
  /** The category's stable id (`sipAndPuff`), the same in every language. */
  category_id?: string
  editor: PreferenceEditor
  default?: string
  minimum?: number
  maximum?: number
  unit?: string
  description?: string
  /** For `choice`: the values the firmware accepts. */
  options?: string[]
  /** Human names for those values, where we have them from the manual. */
  optionLabels?: Record<string, string>
  /** Whether a per-mode override row may set it. */
  modeOverride?: boolean
  /** Hidden behind "show the fiddly ones" by default. */
  advanced?: boolean
}

export interface Limits {
  max_modes: number
  max_rows_per_mode: number
  max_keyword_chars: number
  max_line_bytes: number
  /** The largest function parameter the firmware stores (a 14-bit field). */
  max_function_param: number
}

export interface Catalog {
  inputs: InputEntry[]
  outputs: OutputEntry[]
  functions: FunctionEntry[]
  tubes: Record<string, string>
  tube_order: string[]
  joystick_directions: string[]
  joystick_zones: string[]
  digital_jacks: Record<string, string>
  xbox_to_ps: Record<string, string>
  no_xbox_equivalent: string[]
  mode_change_outputs: string[]
  output_families: Record<string, string>
  preferences: Record<string, PreferenceEntry>
  preference_categories: string[]
  /** The same categories by stable id, in the same order. */
  preference_category_ids?: string[]
  mode_overridable: string[]
  emulation_modes: Record<string, string>
  hidden_drive_modes: Record<string, number[]>
  firmware_versions: number[]
  default_firmware: number
  legacy_inputs: Record<string, string>
  limits: Limits
}

export interface Finding {
  severity: Severity
  mode: number | null
  row: number | null
  /** English, always. Show it through `findingText()`, which says it in the page's language. */
  message: string
  /**
   * Which sentence this is (core/qsprofile/messages.py), stable, so a view never has
   * to match on prose and a language file can say it in its own words.
   */
  code?: string | null
  /** What fills the sentence's blanks. */
  params?: Record<string, FindingParam> | null
}

/** A sentence part with its own code: "so cross never fires". */
export interface FindingPart {
  code: string
  params?: Record<string, FindingParam> | null
}

/**
 * A blank's value: a keyword, a number or a name as written (never translated), a
 * sentence part, or a list said as one phrase ("sip then puff").
 */
export type FindingParam = string | number | FindingPart | { join: string; items: FindingParam[] }

export interface ModeBudget {
  number: number
  name: string
  rows_used: number
  rows_free: number
  rows_active: number
  unused_inputs: string[]
}

export interface Budget {
  modes_used: number
  modes_max: number
  rows_max: number
  modes: ModeBudget[]
  preference_rows: number
  preference_rows_max: number
  firmware: number
}

export interface Validation {
  errors: number
  warnings: number
  info: number
  findings: Finding[]
  /** What the device actually does, per severity present. */
  consequence: Partial<Record<Severity, string>>
  budget: Budget | null
  /** Inputs free in every mode. */
  unused_inputs: string[]
}

/**
 * A function parameter. Canonically a number, but the device file may hold a
 * non-numeric token (the firmware reads it as 0) and the API round-trips it
 * unchanged rather than silently rewriting the user's file, so the editor has to
 * be able to carry a string through untouched.
 */
export type FunctionParam = number | string

export interface MappingIn {
  kind?: MappingKind
  output: string // an output name, or a preference key when kind === 'preference'
  value?: string
  function?: string
  params?: FunctionParam[]
  inputs?: string[]
  comment?: string | null
}

export interface Mapping extends MappingIn {
  id: number
  row_order: number
  row: number // spreadsheet row, for matching findings
  is_sequence: boolean
}

export interface ModeIn {
  name: string
  label?: string
  channel?: Channel
  mappings: MappingIn[]
}

export interface Mode extends ModeIn {
  id: number
  position: number // = mode number
  mappings: Mapping[]
}

export interface GameActionIn {
  output: string
  action: string
  mode_name?: string | null
}

export interface GameAction extends GameActionIn {
  id: number
}

export interface ProfileMeta {
  name: string
  csv_filename: string
  game?: string | null
  console: Console
  firmware: number
  notes?: string | null
  source_url?: string | null
  /** A starter profile to copy from, rather than one of the user's own. */
  is_template?: boolean
  template_note?: string | null
}

export interface ProfileSummary {
  id: number
  name: string
  csv_filename: string
  game: string | null
  console: Console
  /** Derived by the API from the `enable_DS3_emulation` preference row; never stored. */
  emulation_mode: number | null
  firmware: number
  is_template: boolean
  template_note: string | null
  mode_count: number
  updated_at: string | null
  validation: Validation | null
}

export interface Profile extends ProfileMeta {
  id: number
  format_version: string
  created_at: string | null
  updated_at: string | null
  modes: Mode[]
  preferences: Record<string, string>
  game_actions: GameAction[]
  input_names: Record<string, string>
}

export interface ProfileCreate extends Partial<ProfileMeta> {
  name: string
  csv_filename: string
  modes?: ModeIn[]
  preferences?: Record<string, string>
  game_actions?: GameActionIn[]
  input_names?: Record<string, string>
}

/**
 * The body PATCH /api/profiles/{id} accepts: metadata, the input renames and the
 * game actions. `modes` and `preferences` are deliberately absent — the server
 * ignores them on PATCH and answers 200, so a caller that sent them would think
 * the edit landed. Replacing those goes through PUT.
 */
export interface ProfilePatch extends Partial<ProfileMeta> {
  input_names?: Record<string, string>
  game_actions?: GameActionIn[]
}

export interface ImportResult {
  profile: Profile
  findings: Validation
}

export interface ConvertResult {
  profile: Profile
  notes: Finding[]
  suggested_csv_filename: string
}

export interface Prefs {
  preferences: Record<string, string>
  validation: Validation
}

// ---------------------------------------------------------------- flash-drive backups
export interface BackupFile {
  /** Relative to the drive's top level, '/'-separated. */
  path: string
  size: number
}

export interface Backup {
  id: number
  /** ISO 8601 with its UTC offset; shown in the browser's own time zone. */
  created_at: string
  file_count: number
  total_bytes: number
  files: BackupFile[]
}

/** One game mode of a game list: what each button does in it. */
export interface GameMode {
  name: string
  /** Canonical (PlayStation) output -> the game action, e.g. right_2 -> "Accelerate". */
  actions: Record<string, string>
}

/** A game list (GET /api/games): what each button does, per game mode. */
export interface GameList {
  game: string
  /** Actions that hold in every mode (the older JSON lists have them). */
  outputs: Record<string, string>
  modes: GameMode[]
}

/** A game list in the list of them (GET /api/games): enough to search and pick from. */
/** A bundled game list offered as a sample (GET /api/games/samples). */
export interface GameSample {
  game: string
  file: string
}

export interface GameSummary {
  game: string
  /** Its game modes' names, in order. */
  modes: string[]
}

/** A sentence with its code, like a finding's message, for the page to translate. */
export interface Coded {
  message: string
  code: string
  params: Record<string, FindingParam>
}

export interface GameImportResult {
  game: GameList
  /** A list for this game was there before and is replaced. */
  replaced: boolean
  /** Rows left out, e.g. a button name the app does not know. */
  warnings: Coded[]
}
