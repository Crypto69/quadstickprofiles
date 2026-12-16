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
 */
import ps5Drawing from '@/assets/ps5-controller.webp'
import xboxDrawing from '@/assets/xbox-controller.svg'

export type PadKind = 'ps5' | 'xbox'

export interface PadOutput {
  /** Canonical output keyword, as stored. */
  name: string
  /** What the owner calls it on this part: "Press", "Swipe left", "Push up". */
  label: string
}

export interface PadSpot {
  x: number
  y: number
  /** Radius as a percentage of the image width, so the circle scales with it. */
  r: number
}

export type PadGroup = 'left' | 'face' | 'middle' | 'sticks'

export interface PadPart {
  key: string
  /** The button's name, as the console maker prints it in the manual. */
  name: string
  /** The symbol on the button, when it has one. */
  glyph?: string
  /** Which list it belongs to under the picture. */
  group: PadGroup
  outputs: PadOutput[]
  /** Outputs folded away until asked for, because few profiles use them. */
  extra?: string[]
  spots: PadSpot[]
}

export interface PadLayout {
  kind: PadKind
  /** The tab's name. */
  name: string
  image: string
  alt: string
  parts: PadPart[]
}

export const PAD_GROUPS: { key: PadGroup; title: string }[] = [
  { key: 'left', title: 'Left side' },
  { key: 'face', title: 'Right side' },
  { key: 'middle', title: 'Middle' },
  { key: 'sticks', title: 'Sticks' },
]

const IMG_W = 880
const IMG_H = 608
/** Pixel position on the drawing to a percentage spot. r is in pixels too. */
const at = (x: number, y: number, r: number): PadSpot => ({
  x: +((x / IMG_W) * 100).toFixed(2),
  y: +((y / IMG_H) * 100).toFixed(2),
  r: +((r / IMG_W) * 100).toFixed(2),
})

const LABEL_R = 24
const press = (name: string): PadOutput[] => [{ name, label: 'Press' }]

function stick(side: 'left' | 'right'): PadOutput[] {
  return [
    { name: `${side}_joy_up`, label: 'Push up' },
    { name: `${side}_joy_down`, label: 'Push down' },
    { name: `${side}_joy_left`, label: 'Push left' },
    { name: `${side}_joy_right`, label: 'Push right' },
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
): PadPart[] {
  const dirs = [
    { key: 'dpad_n', name: 'D-pad up', out: 'dpad_N', dx: 0, dy: -1 },
    { key: 'dpad_s', name: 'D-pad down', out: 'dpad_S', dx: 0, dy: 1 },
    { key: 'dpad_w', name: 'D-pad left', out: 'dpad_W', dx: -1, dy: 0 },
    { key: 'dpad_e', name: 'D-pad right', out: 'dpad_E', dx: 1, dy: 0 },
  ]
  return [
    ...dirs.map((d) => ({
      key: d.key,
      name: d.name,
      group: 'left' as const,
      outputs: press(d.out),
      spots: [
        at(label.x + d.dx * label.arm, label.y + d.dy * label.arm, label.r),
        at(body.x + d.dx * body.arm, body.y + d.dy * body.arm, body.r),
      ],
    })),
    {
      key: 'dpad_diag',
      name: 'D-pad diagonals',
      group: 'left',
      outputs: [
        { name: 'dpad_NE', label: 'Up and right' },
        { name: 'dpad_NW', label: 'Up and left' },
        { name: 'dpad_SE', label: 'Down and right' },
        { name: 'dpad_SW', label: 'Down and left' },
      ],
      spots: [],
    },
  ]
}

export const PS5_PARTS: PadPart[] = [
  // --- left side ---------------------------------------------------------
  { key: 'l2', name: 'L2', group: 'left', outputs: press('left_2'),
    spots: [at(35, 137, LABEL_R), at(243, 150, 28)] },
  { key: 'l1', name: 'L1', group: 'left', outputs: press('left_1'),
    spots: [at(35, 188, LABEL_R), at(245, 190, 26)] },
  ...dpad({ x: 241, y: 323, arm: 26, r: 16 }, { x: 38, y: 325, arm: 18, r: 11 }),

  // --- face buttons and the right shoulder --------------------------------
  { key: 'r2', name: 'R2', group: 'face', outputs: press('right_2'),
    spots: [at(843, 139, LABEL_R), at(640, 150, 28)] },
  { key: 'r1', name: 'R1', group: 'face', outputs: press('right_1'),
    spots: [at(843, 190, LABEL_R), at(638, 190, 26)] },
  { key: 'triangle', name: 'Triangle', glyph: '△', group: 'face', outputs: press('triangle'),
    spots: [at(843, 255, LABEL_R), at(638, 282, 20)] },
  { key: 'circle', name: 'Circle', glyph: '○', group: 'face', outputs: press('circle'),
    spots: [at(843, 303, LABEL_R), at(686, 322, 20)] },
  { key: 'square', name: 'Square', glyph: '□', group: 'face', outputs: press('square'),
    spots: [at(843, 352, LABEL_R), at(592, 323, 20)] },
  { key: 'cross', name: 'Cross', glyph: '✕', group: 'face', outputs: press('x'),
    spots: [at(843, 405, LABEL_R), at(638, 362, 20)] },

  // --- the middle ----------------------------------------------------------
  { key: 'create', name: 'Create', group: 'middle', outputs: press('select'),
    spots: [at(36, 256, 26), at(289, 261, 18)] },
  {
    key: 'touchpad', name: 'Touchpad', group: 'middle',
    outputs: [
      { name: 'touch', label: 'Press' },
      { name: 'touch_up', label: 'Swipe up' },
      { name: 'touch_down', label: 'Swipe down' },
      { name: 'touch_left', label: 'Swipe left' },
      { name: 'touch_right', label: 'Swipe right' },
    ],
    extra: ['touch_up', 'touch_down', 'touch_left', 'touch_right'],
    spots: [at(255, 72, LABEL_R), at(440, 268, 60)],
  },
  { key: 'options', name: 'Options', group: 'middle', outputs: press('start'),
    spots: [at(632, 78, LABEL_R), at(590, 261, 18)] },
  { key: 'ps', name: 'PS button', group: 'middle', outputs: press('ps3'),
    spots: [at(440, 531, 22), at(440, 384, 20)] },

  // --- sticks --------------------------------------------------------------
  { key: 'lstick', name: 'Left stick', group: 'sticks', outputs: stick('left'),
    spots: [at(338, 527, LABEL_R), at(340, 398, 48)] },
  { key: 'l3', name: 'L3', group: 'sticks',
    outputs: [{ name: 'left_3', label: 'Click the left stick in' }],
    spots: [at(282, 527, LABEL_R)] },
  { key: 'rstick', name: 'Right stick', group: 'sticks', outputs: stick('right'),
    spots: [at(541, 527, LABEL_R), at(541, 398, 48)] },
  { key: 'r3', name: 'R3', group: 'sticks',
    outputs: [{ name: 'right_3', label: 'Click the right stick in' }],
    spots: [at(598, 527, LABEL_R)] },
]

/** Same outputs, Xbox names and places. Keep in step with draw_xbox_controller.py. */
export const XBOX_PARTS: PadPart[] = [
  // --- left side ---------------------------------------------------------
  { key: 'lt', name: 'LT', group: 'left', outputs: press('left_2'),
    spots: [at(35, 118, LABEL_R), at(312, 148, 24)] },
  { key: 'lb', name: 'LB', group: 'left', outputs: press('left_1'),
    spots: [at(35, 170, LABEL_R), at(262, 184, 15)] },
  ...dpad({ x: 351, y: 365, arm: 23, r: 14 }, { x: 351, y: 567, arm: 18, r: 11 }),

  // --- face buttons and the right shoulder --------------------------------
  { key: 'rt', name: 'RT', group: 'face', outputs: press('right_2'),
    spots: [at(845, 118, LABEL_R), at(568, 148, 24)] },
  { key: 'rb', name: 'RB', group: 'face', outputs: press('right_1'),
    spots: [at(845, 170, LABEL_R), at(618, 184, 15)] },
  { key: 'y', name: 'Y', group: 'face', outputs: press('triangle'),
    spots: [at(845, 228, 20), at(575, 240, 18)] },
  { key: 'b', name: 'B', group: 'face', outputs: press('circle'),
    spots: [at(845, 282, 20), at(611, 276, 18)] },
  { key: 'a', name: 'A', group: 'face', outputs: press('x'),
    spots: [at(845, 336, 20), at(575, 312, 18)] },
  { key: 'x', name: 'X', group: 'face', outputs: press('square'),
    spots: [at(845, 390, 20), at(539, 276, 18)] },

  // --- the middle ----------------------------------------------------------
  { key: 'view', name: 'View', group: 'middle', outputs: press('select'),
    spots: [at(330, 60, LABEL_R), at(400, 271, 14)] },
  { key: 'guide', name: 'Xbox button', group: 'middle', outputs: press('ps3'),
    spots: [at(440, 60, LABEL_R), at(440, 217, 22)] },
  { key: 'menu', name: 'Menu', group: 'middle', outputs: press('start'),
    spots: [at(550, 60, LABEL_R), at(477, 271, 14)] },
  { key: 'share', name: 'Share', group: 'middle', outputs: press('touch'),
    spots: [at(440, 567, LABEL_R), at(440, 305, 13)] },

  // --- sticks --------------------------------------------------------------
  { key: 'lstick', name: 'Left stick', group: 'sticks', outputs: stick('left'),
    spots: [at(90, 277, 22), at(296, 277, 40)] },
  { key: 'l3', name: 'Left stick click (LS)', group: 'sticks',
    outputs: [{ name: 'left_3', label: 'Click the left stick in' }],
    spots: [at(35, 277, 22)] },
  { key: 'rstick', name: 'Right stick', group: 'sticks', outputs: stick('right'),
    spots: [at(521, 567, 22), at(521, 365, 40)] },
  { key: 'r3', name: 'Right stick click (RS)', group: 'sticks',
    outputs: [{ name: 'right_3', label: 'Click the right stick in' }],
    spots: [at(576, 567, 22)] },
]

export const PAD_LAYOUTS: Record<PadKind, PadLayout> = {
  ps5: {
    kind: 'ps5',
    name: 'PS5 controller',
    image: ps5Drawing,
    alt: 'A PlayStation 5 controller. Pick a button in the list below it.',
    parts: PS5_PARTS,
  },
  xbox: {
    kind: 'xbox',
    name: 'Xbox controller',
    image: xboxDrawing,
    alt: 'An Xbox controller. Pick a button in the list below it.',
    parts: XBOX_PARTS,
  },
}

export function padPart(layout: PadLayout, key: string | null): PadPart | null {
  return layout.parts.find((p) => p.key === key) ?? null
}

/** The friendly name for an input group, for the "pressed when you…" picker. */
export const INPUT_KIND_TITLES: Record<string, string> = {
  mouthpiece: 'Mouthpiece',
  side: 'Side tube',
  lip: 'Lip button',
  joystick: 'Joystick',
  digital: 'Switch inputs',
  usb: 'USB devices',
}
