/**
 * The game controllers, as the editor's controller tab draws them: each button the
 * QuadStick can press, where it sits on the drawing, and which output keywords it
 * owns. The keywords are the catalog's canonical (PlayStation) names on both
 * controllers — Xbox A is `x`, Menu is `start` — so the tab never stores an Xbox
 * name, and nothing here is free text.
 *
 * Both drawings are 880 × 608, and every spot is given in that drawing's pixels:
 * `assets/ps5-controller.webp` and `assets/xbox-controller.svg` (drawn by
 * `scripts/draw_xbox_controller.py`; keep its LABELS in step with XBOX_PARTS).
 * A part can have several spots — its label at the end of a leader line, and the
 * button on the controller itself — and any of them picks the part.
 *
 * Names and labels said in words ("Left stick", "Push up") are getters that look
 * the words up each time they are read, so they follow the page's language. Names
 * printed on the controller (L1, R2, LB, A) are the same in every language.
 */
import ps5Drawing from '@/assets/ps5-controller.webp'
import xboxDrawing from '@/assets/xbox-controller.svg'
import { i18n } from '@/i18n'

export type PadKind = 'ps5' | 'xbox'

export interface PadOutput {
  /** Canonical output keyword, as stored. */
  name: string
  /** What the owner calls it on this part: "Press", "Swipe left", "Push up". */
  readonly label: string
}

export interface PadSpot {
  x: number
  y: number
  /** Radius as a percentage of the image width, so the circle scales with it. */
  r: number
}

export type PadGroup = 'left' | 'face' | 'middle' | 'sticks'

/**
 * Where a part's game action is written on the drawing: a point beside its label,
 * which side of that point the text runs (`align`) and whether it sits above, below
 * or across it (`v`). Mostly just above the leader line, next to the label, so the
 * line still leads from the words to the button.
 */
export interface PadTag {
  x: number
  y: number
  align: 'start' | 'end' | 'center'
  v: 'above' | 'below' | 'middle'
  /** Said before the action, e.g. an arrow for each arm of the D-pad. */
  prefix?: string
}

export interface PadPart {
  key: string
  /** The button's name, as the console maker prints it in the manual. */
  readonly name: string
  /** The symbol on the button, when it has one. */
  glyph?: string
  /** Which list it belongs to under the picture. */
  group: PadGroup
  outputs: PadOutput[]
  /** Outputs folded away until asked for, because few profiles use them. */
  extra?: string[]
  spots: PadSpot[]
  /** Where its game action is written on the drawing; none for a part not drawn. */
  tag?: PadTag
}

export interface PadLayout {
  kind: PadKind
  /** The tab's name. */
  readonly name: string
  image: string
  readonly alt: string
  parts: PadPart[]
}

/** A message under `pad`, looked up when it is read (never at module load). */
const say = (key: string) => i18n.global.t(`pad.${key}`)

/** A text property that looks its words up each time it is read. */
function words<T extends object, K extends string>(obj: T, prop: K, key: string): T & Record<K, string> {
  return Object.defineProperty(obj, prop, { get: () => say(key), enumerable: true }) as T &
    Record<K, string>
}

/** The lists under the picture, in order. */
export const PAD_GROUPS: { key: PadGroup; readonly title: string }[] = (
  ['left', 'face', 'middle', 'sticks'] as const
).map((key) => words({ key }, 'title', `groups.${key}`))

const IMG_W = 880
const IMG_H = 608
/** Pixel position on the drawing to a percentage spot. r is in pixels too. */
const at = (x: number, y: number, r: number): PadSpot => ({
  x: +((x / IMG_W) * 100).toFixed(2),
  y: +((y / IMG_H) * 100).toFixed(2),
  r: +((r / IMG_W) * 100).toFixed(2),
})

const LABEL_R = 24

/** A tag at drawing pixel (x, y), as percentages like the spots. */
const tagAt = (x: number, y: number, align: PadTag['align'], v: PadTag['v']): PadTag => ({
  x: +((x / IMG_W) * 100).toFixed(2),
  y: +((y / IMG_H) * 100).toFixed(2),
  align,
  v,
})

/** An output whose label is the message `pad.outputs.<key>`. */
const out = (name: string, key: string): PadOutput => words({ name }, 'label', `outputs.${key}`)
const press = (name: string): PadOutput[] => [out(name, 'press')]

/** A part whose name is said in words: the message `pad.buttons.<key>`. */
function said(part: Omit<PadPart, 'name'>, key: string): PadPart {
  return words(part, 'name', `buttons.${key}`)
}

function stick(side: 'left' | 'right'): PadOutput[] {
  return [
    out(`${side}_joy_up`, 'pushUp'),
    out(`${side}_joy_down`, 'pushDown'),
    out(`${side}_joy_left`, 'pushLeft'),
    out(`${side}_joy_right`, 'pushRight'),
  ]
}

/**
 * The D-pad as four buttons, because a game gives each direction its own job: each
 * is its own part, picked by its own arm on the controller and on the label. The
 * diagonals are a fifth part, in the list only.
 */
function dpad(
  body: { x: number; y: number; arm: number; r: number },
  label: { x: number; y: number; arm: number; r: number },
  /** The four game actions, one line each, run from this point beside the label. */
  stack: { x: number; align: 'start' | 'end' },
): PadPart[] {
  // Up, left, right, down, top to bottom, each line marked with its arrow.
  const dirs = [
    { key: 'dpad_n', name: 'dpadUp', out: 'dpad_N', dx: 0, dy: -1, line: -1.5, arrow: '↑' },
    { key: 'dpad_s', name: 'dpadDown', out: 'dpad_S', dx: 0, dy: 1, line: 1.5, arrow: '↓' },
    { key: 'dpad_w', name: 'dpadLeft', out: 'dpad_W', dx: -1, dy: 0, line: -0.5, arrow: '←' },
    { key: 'dpad_e', name: 'dpadRight', out: 'dpad_E', dx: 1, dy: 0, line: 0.5, arrow: '→' },
  ]
  const LINE = 15
  return [
    ...dirs.map((d) =>
      said(
        {
          key: d.key,
          group: 'left' as const,
          outputs: press(d.out),
          spots: [
            at(label.x + d.dx * label.arm, label.y + d.dy * label.arm, label.r),
            at(body.x + d.dx * body.arm, body.y + d.dy * body.arm, body.r),
          ],
          tag: { ...tagAt(stack.x, label.y + d.line * LINE, stack.align, 'middle'), prefix: d.arrow },
        },
        d.name,
      ),
    ),
    said(
      {
        key: 'dpad_diag',
        group: 'left',
        outputs: [
          out('dpad_NE', 'upRight'),
          out('dpad_NW', 'upLeft'),
          out('dpad_SE', 'downRight'),
          out('dpad_SW', 'downLeft'),
        ],
        spots: [],
      },
      'dpadDiagonals',
    ),
  ]
}

export const PS5_PARTS: PadPart[] = [
  // --- left side ---------------------------------------------------------
  { key: 'l2', name: 'L2', group: 'left', outputs: press('left_2'),
    spots: [at(35, 137, LABEL_R), at(243, 150, 28)], tag: tagAt(63, 135, 'start', 'above') },
  { key: 'l1', name: 'L1', group: 'left', outputs: press('left_1'),
    spots: [at(35, 188, LABEL_R), at(245, 190, 26)], tag: tagAt(63, 186, 'start', 'above') },
  ...dpad({ x: 241, y: 323, arm: 26, r: 16 }, { x: 38, y: 325, arm: 18, r: 11 }, { x: 72, align: 'start' }),

  // --- face buttons and the right shoulder --------------------------------
  { key: 'r2', name: 'R2', group: 'face', outputs: press('right_2'),
    spots: [at(843, 139, LABEL_R), at(640, 150, 28)], tag: tagAt(815, 137, 'end', 'above') },
  { key: 'r1', name: 'R1', group: 'face', outputs: press('right_1'),
    spots: [at(843, 190, LABEL_R), at(638, 190, 26)], tag: tagAt(815, 188, 'end', 'above') },
  said({ key: 'triangle', glyph: '△', group: 'face', outputs: press('triangle'),
    spots: [at(843, 255, LABEL_R), at(638, 282, 20)], tag: tagAt(815, 253, 'end', 'above') }, 'triangle'),
  said({ key: 'circle', glyph: '○', group: 'face', outputs: press('circle'),
    spots: [at(843, 303, LABEL_R), at(686, 322, 20)], tag: tagAt(815, 301, 'end', 'above') }, 'circle'),
  said({ key: 'square', glyph: '□', group: 'face', outputs: press('square'),
    spots: [at(843, 352, LABEL_R), at(592, 323, 20)], tag: tagAt(815, 350, 'end', 'above') }, 'square'),
  said({ key: 'cross', glyph: '✕', group: 'face', outputs: press('x'),
    spots: [at(843, 405, LABEL_R), at(638, 362, 20)], tag: tagAt(815, 403, 'end', 'above') }, 'cross'),

  // --- the middle ----------------------------------------------------------
  said({ key: 'create', group: 'middle', outputs: press('select'),
    spots: [at(36, 256, 26), at(289, 261, 18)], tag: tagAt(66, 254, 'start', 'above') }, 'create'),
  said(
    {
      key: 'touchpad', group: 'middle',
      outputs: [
        out('touch', 'press'),
        out('touch_up', 'swipeUp'),
        out('touch_down', 'swipeDown'),
        out('touch_left', 'swipeLeft'),
        out('touch_right', 'swipeRight'),
      ],
      extra: ['touch_up', 'touch_down', 'touch_left', 'touch_right'],
      spots: [at(255, 72, LABEL_R), at(440, 268, 60)], tag: tagAt(255, 46, 'center', 'above'),
    },
    'touchpad',
  ),
  said({ key: 'options', group: 'middle', outputs: press('start'),
    spots: [at(632, 78, LABEL_R), at(590, 261, 18)], tag: tagAt(632, 52, 'center', 'above') }, 'options'),
  said({ key: 'ps', group: 'middle', outputs: press('ps3'),
    spots: [at(440, 531, 22), at(440, 384, 20)], tag: tagAt(440, 555, 'center', 'below') }, 'psButton'),

  // --- sticks --------------------------------------------------------------
  said({ key: 'lstick', group: 'sticks', outputs: stick('left'),
    spots: [at(338, 527, LABEL_R), at(340, 398, 48)], tag: tagAt(338, 501, 'center', 'above') }, 'leftStick'),
  { key: 'l3', name: 'L3', group: 'sticks',
    outputs: [out('left_3', 'clickLeftStick')],
    spots: [at(282, 527, LABEL_R)], tag: tagAt(254, 527, 'end', 'middle') },
  said({ key: 'rstick', group: 'sticks', outputs: stick('right'),
    spots: [at(541, 527, LABEL_R), at(541, 398, 48)], tag: tagAt(541, 501, 'center', 'above') }, 'rightStick'),
  { key: 'r3', name: 'R3', group: 'sticks',
    outputs: [out('right_3', 'clickRightStick')],
    spots: [at(598, 527, LABEL_R)], tag: tagAt(626, 527, 'start', 'middle') },
]

/** Same outputs, Xbox names and places. Keep in step with draw_xbox_controller.py. */
export const XBOX_PARTS: PadPart[] = [
  // --- left side ---------------------------------------------------------
  { key: 'lt', name: 'LT', group: 'left', outputs: press('left_2'),
    spots: [at(35, 118, LABEL_R), at(312, 148, 24)], tag: tagAt(63, 116, 'start', 'above') },
  { key: 'lb', name: 'LB', group: 'left', outputs: press('left_1'),
    spots: [at(35, 170, LABEL_R), at(262, 184, 15)], tag: tagAt(63, 168, 'start', 'above') },
  ...dpad({ x: 351, y: 365, arm: 23, r: 14 }, { x: 351, y: 567, arm: 18, r: 11 }, { x: 316, align: 'end' }),

  // --- face buttons and the right shoulder --------------------------------
  { key: 'rt', name: 'RT', group: 'face', outputs: press('right_2'),
    spots: [at(845, 118, LABEL_R), at(568, 148, 24)], tag: tagAt(817, 116, 'end', 'above') },
  { key: 'rb', name: 'RB', group: 'face', outputs: press('right_1'),
    spots: [at(845, 170, LABEL_R), at(618, 184, 15)], tag: tagAt(817, 168, 'end', 'above') },
  { key: 'y', name: 'Y', group: 'face', outputs: press('triangle'),
    spots: [at(845, 228, 20), at(575, 240, 18)], tag: tagAt(821, 226, 'end', 'above') },
  { key: 'b', name: 'B', group: 'face', outputs: press('circle'),
    spots: [at(845, 282, 20), at(611, 276, 18)], tag: tagAt(821, 280, 'end', 'above') },
  { key: 'a', name: 'A', group: 'face', outputs: press('x'),
    spots: [at(845, 336, 20), at(575, 312, 18)], tag: tagAt(821, 334, 'end', 'above') },
  { key: 'x', name: 'X', group: 'face', outputs: press('square'),
    spots: [at(845, 390, 20), at(539, 276, 18)], tag: tagAt(821, 388, 'end', 'above') },

  // --- the middle ----------------------------------------------------------
  said({ key: 'view', group: 'middle', outputs: press('select'),
    spots: [at(330, 60, LABEL_R), at(400, 271, 14)], tag: tagAt(330, 34, 'center', 'above') }, 'view'),
  said({ key: 'guide', group: 'middle', outputs: press('ps3'),
    spots: [at(440, 60, LABEL_R), at(440, 217, 22)], tag: tagAt(440, 34, 'center', 'above') }, 'xboxButton'),
  said({ key: 'menu', group: 'middle', outputs: press('start'),
    spots: [at(550, 60, LABEL_R), at(477, 271, 14)], tag: tagAt(550, 34, 'center', 'above') }, 'menu'),
  said({ key: 'share', group: 'middle', outputs: press('touch'),
    spots: [at(440, 567, LABEL_R), at(440, 305, 13)], tag: tagAt(440, 592, 'center', 'below') }, 'share'),

  // --- sticks --------------------------------------------------------------
  said({ key: 'lstick', group: 'sticks', outputs: stick('left'),
    spots: [at(90, 277, 22), at(296, 277, 40)], tag: tagAt(116, 275, 'start', 'above') }, 'leftStick'),
  said({ key: 'l3', group: 'sticks',
    outputs: [out('left_3', 'clickLeftStick')],
    spots: [at(35, 277, 22)], tag: tagAt(13, 301, 'start', 'below') }, 'leftStickClick'),
  said({ key: 'rstick', group: 'sticks', outputs: stick('right'),
    spots: [at(521, 567, 22), at(521, 365, 40)], tag: tagAt(521, 543, 'center', 'above') }, 'rightStick'),
  said({ key: 'r3', group: 'sticks',
    outputs: [out('right_3', 'clickRightStick')],
    spots: [at(576, 567, 22)], tag: tagAt(602, 567, 'start', 'middle') }, 'rightStickClick'),
]

export const PAD_LAYOUTS: Record<PadKind, PadLayout> = {
  ps5: {
    kind: 'ps5',
    get name() {
      return say('layouts.ps5.name')
    },
    image: ps5Drawing,
    get alt() {
      return say('layouts.ps5.alt')
    },
    parts: PS5_PARTS,
  },
  xbox: {
    kind: 'xbox',
    get name() {
      return say('layouts.xbox.name')
    },
    image: xboxDrawing,
    get alt() {
      return say('layouts.xbox.alt')
    },
    parts: XBOX_PARTS,
  },
}

export function padPart(layout: PadLayout, key: string | null): PadPart | null {
  return layout.parts.find((p) => p.key === key) ?? null
}

/** The QuadStick's input groups, as the catalog's `kind` names them. */
const INPUT_KINDS = ['mouthpiece', 'side', 'lip', 'joystick', 'digital', 'usb'] as const

/** The friendly name for an input group, for the "pressed when you…" picker. */
export function inputKindTitle(kind: string | null | undefined): string {
  return (INPUT_KINDS as readonly string[]).includes(kind ?? '')
    ? say(`inputKinds.${kind}`)
    : say('inputKinds.other')
}
