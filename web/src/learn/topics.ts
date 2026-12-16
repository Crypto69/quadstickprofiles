/**
 * The Learn section's content, as data so it can be routed, searched and tested.
 * Every fact here is from docs/ or the fixtures — nothing is invented. Where a
 * claim comes from a specific file, the source is named in the text.
 */
import { i18n } from '@/i18n'

/**
 * The words live in `locales/<lang>/learn.json`; the getters below look them up
 * each time they are read, so a page re-renders in the new language when the
 * language changes (never translate at module load: the text would freeze).
 */
const { t } = i18n.global

type TopicKey =
  | 'threeParts'
  | 'filesAndModes'
  | 'changingMode'
  | 'lights'
  | 'softAndHard'
  | 'functions'
  | 'patterns'
  | 'settings'
  | 'safety'

export interface Topic {
  slug: string
  /** Where its words are: `learn.topics.<key>` and `learn.pages.<key>`. */
  key: TopicKey
  readonly title: string
  /** One line for the index. */
  readonly blurb: string
}

function topic(slug: string, key: TopicKey): Topic {
  return {
    slug,
    key,
    get title() {
      return t(`learn.topics.${key}.title`)
    },
    get blurb() {
      return t(`learn.topics.${key}.blurb`)
    },
  }
}

export const TOPICS: Topic[] = [
  topic('three-parts', 'threeParts'),
  topic('files-and-modes', 'filesAndModes'),
  topic('changing-mode', 'changingMode'),
  topic('lights', 'lights'),
  topic('soft-and-hard', 'softAndHard'),
  topic('functions', 'functions'),
  topic('patterns', 'patterns'),
  topic('settings', 'settings'),
  topic('safety', 'safety'),
]

export const topicBySlug = (slug: string) => TOPICS.find((t) => t.slug === slug) ?? null

type DemoKey =
  | 'normal'
  | 'toggle'
  | 'repeat'
  | 'pulse'
  | 'tap'
  | 'delayOn'
  | 'delayOff'
  | 'delayedLatch'
  | 'greaterThan'

/** The demos that carry a second line (`learn.demos.<key>.note`). */
type NoteKey = 'toggle' | 'repeat' | 'delayOn' | 'greaterThan'

/**
 * The output functions worth animating, in teaching order. `name` is the
 * firmware keyword (never translated); `plain` is the same idea without jargon.
 * `input`/`output` drive the animation over equal slices of the loop.
 */
export interface FunctionDemo {
  name: string
  readonly plain: string
  /** True where the input is held, over 12 equal ticks. */
  input: boolean[]
  /** True where the output is pressed, over the same 12 ticks. */
  output: boolean[]
  readonly note?: string
}

const T = true
const F = false

function demo(
  name: string,
  key: DemoKey,
  input: boolean[],
  output: boolean[],
  noteKey?: NoteKey,
): FunctionDemo {
  return {
    name,
    input,
    output,
    get plain() {
      return t(`learn.demos.${key}.plain`)
    },
    get note() {
      return noteKey ? t(`learn.demos.${noteKey}.note`) : undefined
    },
  }
}

export const FUNCTION_DEMOS: FunctionDemo[] = [
  demo(
    'normal',
    'normal',
    [F, F, T, T, T, T, T, F, F, F, F, F],
    [F, F, T, T, T, T, T, F, F, F, F, F],
  ),
  demo(
    'toggle',
    'toggle',
    [F, T, F, F, F, F, T, F, F, F, F, F],
    [F, T, T, T, T, T, F, F, F, F, F, F],
    'toggle',
  ),
  demo(
    'repeat',
    'repeat',
    [F, T, T, T, T, T, T, T, F, F, F, F],
    [F, T, F, T, F, T, F, T, F, F, F, F],
    'repeat',
  ),
  demo(
    'pulse',
    'pulse',
    [F, T, T, T, T, T, T, F, F, F, F, F],
    [F, T, F, F, F, F, F, F, F, F, F, F],
  ),
  demo(
    'tap',
    'tap',
    [F, T, F, F, T, T, T, T, T, F, F, F],
    [F, T, F, F, F, F, F, F, F, F, F, F],
  ),
  demo(
    'delay_on',
    'delayOn',
    [F, T, T, T, T, T, T, F, F, F, F, F],
    [F, F, F, T, T, T, T, F, F, F, F, F],
    'delayOn',
  ),
  demo(
    'delay_off',
    'delayOff',
    [F, T, T, T, F, F, F, F, F, F, F, F],
    [F, T, T, T, T, T, F, F, F, F, F, F],
  ),
  demo(
    'delayed_latch',
    'delayedLatch',
    [F, T, F, F, T, T, T, T, F, F, F, F],
    [F, T, F, F, T, T, T, T, T, T, T, T],
  ),
  demo(
    'greater_than',
    'greaterThan',
    [F, F, T, T, T, T, T, F, F, F, F, F],
    [F, F, F, F, T, T, F, F, F, F, F, F],
    'greaterThan',
  ),
]

type PatternKey =
  | 'threeAimModes'
  | 'aimDownSights'
  | 'stickySprint'
  | 'autoSprint'
  | 'bothStickClicks'
  | 'gentlePuff'

/**
 * Real rows from the fixtures, used as worked examples. Each one was read out of
 * the file named in `source` — see the Stage 3 tests, which check they are still
 * there. The rows are keywords and stay as they are; the words are translated.
 */
export interface Pattern {
  key: PatternKey
  readonly title: string
  readonly what: string
  rows: { output: string; fn: string; input: string }[]
  /** The file (`file`, never translated) and the modes it came from. */
  file: string
  readonly source: string
}

function pattern(key: PatternKey, file: string, rows: Pattern['rows']): Pattern {
  return {
    key,
    rows,
    file,
    get title() {
      return t(`learn.patterns.${key}.title`)
    },
    get what() {
      return t(`learn.patterns.${key}.what`)
    },
    get source() {
      return t(`learn.patterns.${key}.source`, { file })
    },
  }
}

export const PATTERNS: Pattern[] = [
  pattern('threeAimModes', 'ddfortnite.csv', []),
  pattern('aimDownSights', 'ddfortnite.csv', [
    { output: 'left_2', fn: 'toggle', input: 'mp_left_puff' },
  ]),
  pattern('stickySprint', 'cod.csv', [
    { output: 'left_3', fn: 'toggle', input: 'mp_left_center_sip' },
  ]),
  pattern('autoSprint', 'ddfortnite.csv', [{ output: 'left_3', fn: 'normal', input: 'up' }]),
  pattern('bothStickClicks', 'ddfortnite.csv', [
    { output: 'left_3', fn: 'normal', input: 'mp_left_center_sip' },
    { output: 'right_3', fn: 'normal', input: 'mp_left_center_sip' },
  ]),
  pattern('gentlePuff', 'ddfortnite.csv', [
    { output: 'right_3', fn: 'delay_on', input: 'mp_left_puff_soft' },
  ]),
]
