import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import PadButtonEditor from './PadButtonEditor.vue'
import PadView from './PadView.vue'
import { PAD_LAYOUTS, padPart } from '@/device/pad'
import type { PadKind } from '@/device/pad'
import { useCatalogStore } from '@/stores/catalog'
import { useDocumentStore } from '@/stores/document'
import { useGamesStore } from '@/stores/games'
import type { GameList, Profile } from '@/api/types'
import { flushPromises } from '@vue/test-utils'
import { budget, catalog, editableProfile, stubFetch, validation } from '@/test/factories'

const PS5 = PAD_LAYOUTS.ps5
const XBOX = PAD_LAYOUTS.xbox

/** A game list as GET /api/games gives it: two game modes, one named like a profile mode. */
const RACER: GameList = {
  game: 'Racer',
  outputs: { start: 'Pause' },
  modes: [
    { name: 'Left', actions: { right_2: 'Accelerate', x: 'Handbrake', left_joy_up: 'Steer', left_joy_left: 'Steer' } },
    { name: 'Boat', actions: { right_2: 'Throttle', dpad_N: 'Phone' } },
  ],
}

async function load(over: Partial<Profile> = {}) {
  vi.stubGlobal(
    'fetch',
    stubFetch({
      '/api/catalog': catalog(),
      '/api/games': [
        { game: 'Call of Duty', modes: [] },
        { game: 'Racer', modes: RACER.modes.map((m) => m.name) },
      ],
      '/api/games/Racer': RACER,
      '/api/profiles/1': editableProfile(over),
      'POST /api/profiles/validate': validation({ budget: budget() }),
    }),
  )
  await useCatalogStore().load()
  await useGamesStore().load()
  const docStore = useDocumentStore()
  await docStore.load(1)
  return docStore
}

function part(kind: PadKind, key: string) {
  return padPart(PAD_LAYOUTS[kind], key)!
}

describe('the controller layouts', () => {
  for (const layout of [PS5, XBOX]) {
    it(`${layout.name}: every output once, every spot on the drawing`, () => {
      const names = layout.parts.flatMap((p) => p.outputs.map((o) => o.name))
      expect(new Set(names).size).toBe(names.length)
      for (const p of layout.parts) {
        for (const s of p.spots) {
          expect(s.x).toBeGreaterThan(0)
          expect(s.x).toBeLessThan(100)
          expect(s.y).toBeGreaterThan(0)
          expect(s.y).toBeLessThan(100)
        }
      }
    })
  }

  it('offers the same outputs on both, so switching loses nothing', () => {
    const outs = (kind: PadKind) =>
      PAD_LAYOUTS[kind].parts.flatMap((p) => p.outputs.map((o) => o.name)).filter(
        (n) => !n.startsWith('touch_'), // swipes are PlayStation-only
      )
    expect(outs('xbox').sort()).toEqual(outs('ps5').sort())
  })

  it('stores the canonical PlayStation keywords, Xbox drawing included', () => {
    expect(part('ps5', 'cross').outputs[0]!.name).toBe('x')
    expect(part('ps5', 'create').outputs[0]!.name).toBe('select')
    expect(part('xbox', 'a').outputs[0]!.name).toBe('x')
    expect(part('xbox', 'b').outputs[0]!.name).toBe('circle')
    expect(part('xbox', 'menu').outputs[0]!.name).toBe('start')
    expect(part('xbox', 'view').outputs[0]!.name).toBe('select')
    expect(part('xbox', 'guide').outputs[0]!.name).toBe('ps3')
    expect(part('xbox', 'share').outputs[0]!.name).toBe('touch')
  })

  it('makes each D-pad direction its own button, picked by its own spots', () => {
    for (const kind of ['ps5', 'xbox'] as PadKind[]) {
      for (const [key, out] of [['dpad_n', 'dpad_N'], ['dpad_s', 'dpad_S'], ['dpad_w', 'dpad_W'], ['dpad_e', 'dpad_E']]) {
        const p = part(kind, key!)
        expect(p.outputs.map((o) => o.name)).toEqual([out])
        expect(p.spots.length).toBe(2) // its arm on the label and on the controller
      }
      const up = part(kind, 'dpad_n').spots[1]!
      const down = part(kind, 'dpad_s').spots[1]!
      expect(up.y).toBeLessThan(down.y)
    }
  })

  it('gives every drawn button a place for its game action, on the drawing', () => {
    for (const layout of [PS5, XBOX]) {
      for (const p of layout.parts) {
        if (!p.spots.length) continue
        expect(p.tag, `${layout.kind} ${p.key}`).toBeDefined()
        expect(p.tag!.x).toBeGreaterThan(0)
        expect(p.tag!.x).toBeLessThan(100)
        expect(p.tag!.y).toBeGreaterThan(0)
        expect(p.tag!.y).toBeLessThan(100)
      }
    }
  })

  it('has both stick clicks on both drawings', () => {
    for (const kind of ['ps5', 'xbox'] as PadKind[]) {
      expect(part(kind, 'l3').outputs[0]!.name).toBe('left_3')
      expect(part(kind, 'r3').outputs[0]!.name).toBe('right_3')
      expect(part(kind, 'r3').spots.length).toBeGreaterThan(0)
    }
  })
})

describe('PadView', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.unstubAllGlobals()
  })

  it('says what presses each button, and marks a free one', async () => {
    await load()
    const w = mount(PadView, { props: { layout: PS5, selected: null } })
    const cross = w.find('.entry[data-part="cross"]')
    expect(cross.text()).toContain('Cross')
    expect(cross.text()).toContain('Centre sip')
    expect(cross.classes()).not.toContain('free')
    expect(w.find('.entry[data-part="r2"]').classes()).toContain('free')
  })

  it('reads the same rows off the Xbox drawing under Xbox names', async () => {
    await load()
    const w = mount(PadView, { props: { layout: XBOX, selected: null } })
    expect(w.find('img').attributes('src')).toContain('xbox')
    expect(w.find('.entry[data-part="a"]').text()).toContain('Centre sip')
    expect(w.find('.entry[data-part="b"]').text()).toContain('Left sip then Right sip')
  })

  it('picks a button from the list or the drawing', async () => {
    await load()
    const w = mount(PadView, { props: { layout: PS5, selected: 'cross' } })
    expect(w.find('.entry[data-part="cross"]').attributes('aria-pressed')).toBe('true')
    await w.find('.entry[data-part="circle"]').trigger('click')
    await w.find('.spot[data-part="triangle"]').trigger('click')
    await w.findAll('.spot[data-part="dpad_s"]')[1]!.trigger('click')
    expect(w.emitted('select')).toEqual([['circle'], ['triangle'], ['dpad_s']])
  })

  it('keeps the drawing out of the tab order; the list is the keyboard path', async () => {
    await load()
    const w = mount(PadView, { props: { layout: PS5, selected: null } })
    for (const s of w.findAll('.spot')) expect(s.attributes('tabindex')).toBe('-1')
    for (const e of w.findAll('.entry')) expect(e.attributes('tabindex')).toBeUndefined()
  })
})

describe('PadView with a game list', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.unstubAllGlobals()
  })

  it("shows the profile's own labels until a game list is picked", async () => {
    await load()
    const w = mount(PadView, { props: { layout: PS5, selected: null } })
    await flushPromises()
    expect(w.find('[data-test="game"]').element).toHaveProperty('value', '')
    expect(w.find('.tag[data-tag="cross"]').text()).toBe('Jump')
    expect(w.find('.entry[data-part="cross"] .act').text()).toBe('Jump')
    expect(w.find('.tag[data-tag="r2"]').exists()).toBe(false)
  })

  it("opens on the profile's game, and writes each game action beside its button", async () => {
    await load({ game: 'racer' })
    const w = mount(PadView, { props: { layout: PS5, selected: null } })
    await flushPromises()
    expect(w.find('[data-test="game"]').element).toHaveProperty('value', 'Racer')
    expect(w.find('[data-test="game-clear"]').exists()).toBe(true)
    // the selected QuadStick mode is Left, and so is the game mode
    expect(w.find('[data-test="game-mode"]').element).toHaveProperty('value', 'Left')
    expect(w.find('.tag[data-tag="r2"]').text()).toBe('Accelerate')
    expect(w.find('.tag[data-tag="lstick"]').text()).toBe('Steer') // said once for the stick
    expect(w.find('.tag[data-tag="options"]').text()).toBe('Pause') // the every-mode one
    // the profile's own label wins in its own mode
    expect(w.find('.tag[data-tag="cross"]').text()).toBe('Jump')
    expect(w.find('[data-test="preview"]').exists()).toBe(false)
  })

  it('previews a game mode the profile has no mode for, then makes the modes', async () => {
    const docStore = await load({ game: 'Racer' })
    const w = mount(PadView, { props: { layout: PS5, selected: null } })
    await flushPromises()
    await w.find('[data-test="game-mode"]').setValue('Boat')
    expect(w.find('[data-test="preview"]').text()).toContain('Boat')
    expect(w.find('.tag[data-tag="r2"]').text()).toBe('Throttle')
    expect(w.find('.tag[data-tag="dpad_n"]').text()).toBe('↑ Phone')

    await w.find('[data-test="make-modes"]').trigger('click')
    expect(docStore.doc!.modes.map((m) => m.name)).toEqual(['Left', 'Right', 'Boat'])
    expect(w.find('[role="status"]').text()).toContain('Boat')
    expect(w.find('[data-test="make-modes"]').exists()).toBe(false)

    // picking the game mode now selects the QuadStick mode of that name
    await w.find('[data-test="game-mode"]').setValue('Boat')
    expect(docStore.selectedMode!.name).toBe('Boat')
    expect(w.find('[data-test="preview"]').exists()).toBe(false)
    expect(w.find('.tag[data-tag="r2"]').text()).toBe('Throttle')
  })
})

describe('the game search box', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.unstubAllGlobals()
  })

  it('finds a game by typing part of its name, and a click serves it', async () => {
    await load()
    const w = mount(PadView, { props: { layout: PS5, selected: null }, attachTo: document.body })
    await flushPromises()
    const box = w.find('[data-test="game"]')
    await box.trigger('focus')
    expect(w.findAll('[data-test="game-option"]').map((o) => o.text())).toEqual(['Call of Duty', 'Racer'])
    await box.setValue('cod')
    expect(w.findAll('[data-test="game-option"]').map((o) => o.text())).toEqual(['Call of Duty'])
    await box.setValue('rac')
    await w.find('[data-test="game-option"]').trigger('click')
    await flushPromises()
    expect(box.element).toHaveProperty('value', 'Racer')
    expect(w.find('.tag[data-tag="r2"]').text()).toBe('Accelerate') // the whole list was fetched
    w.unmount()
  })

  it('works by keyboard: arrows, Enter, Escape', async () => {
    await load()
    const w = mount(PadView, { props: { layout: PS5, selected: null }, attachTo: document.body })
    await flushPromises()
    const box = w.find('[data-test="game"]')
    await box.trigger('focus')
    await box.trigger('keydown', { key: 'ArrowDown' })
    expect(box.attributes('aria-activedescendant')).toMatch(/-1$/)
    await box.trigger('keydown', { key: 'Enter' })
    await flushPromises()
    expect(box.element).toHaveProperty('value', 'Racer')
    expect(box.attributes('aria-expanded')).toBe('false')

    await box.setValue('zzz')
    expect(w.find('.list').text()).toContain('zzz')     // says nothing matches
    await box.trigger('keydown', { key: 'Escape' })
    expect(box.element).toHaveProperty('value', 'Racer') // back to the game picked
    w.unmount()
  })

  it('clears back to the profile\'s own labels', async () => {
    await load({ game: 'Racer' })
    const w = mount(PadView, { props: { layout: PS5, selected: null } })
    await flushPromises()
    await w.find('[data-test="game-clear"]').trigger('click')
    expect(w.find('[data-test="game"]').element).toHaveProperty('value', '')
    expect(w.find('[data-test="game-mode"]').exists()).toBe(false)
    expect(w.find('.tag[data-tag="cross"]').text()).toBe('Jump')
  })
})

describe('PadButtonEditor', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.unstubAllGlobals()
  })

  it('shows what presses the button and its game action', async () => {
    await load()
    const w = mount(PadButtonEditor, { props: { part: part('ps5', 'cross'), kind: 'ps5' } })
    expect((w.find('select').element as HTMLSelectElement).value).toBe('mp_center_sip')
    expect((w.find('input[type="text"]').element as HTMLInputElement).value).toBe('Jump')
    expect(w.text()).not.toContain('This profile uses')
  })

  it('says the file keeps the profile names when the drawing is the other console', async () => {
    await load()
    const w = mount(PadButtonEditor, { props: { part: part('xbox', 'a'), kind: 'xbox' } })
    expect(w.text()).toContain('This profile uses PlayStation names')
    expect(w.find('code').text()).toBe('x')
  })

  it('adds a row for the button and sets its input from the catalog list', async () => {
    const docStore = await load()
    const w = mount(PadButtonEditor, {
      props: { part: part('ps5', 'r2'), kind: 'ps5' },
      attachTo: document.body,
    })
    expect(w.text()).toContain('Nothing on the QuadStick presses this')
    await w.find('button.add').trigger('click')
    const select = w.find('select')
    // every option is a catalog input, under the profile's own names
    const options = select.findAll('option').map((o) => o.attributes('value'))
    expect(options).toContain('lip')
    expect(w.find('option[value="lip"]').text()).toBe('Chin switch')
    await select.setValue('lip')
    const rows = docStore.mappingsForOutput('right_2')
    expect(rows).toHaveLength(1)
    expect(rows[0]!.inputs).toEqual(['lip'])
    expect(docStore.dirty).toBe(true)
    w.unmount()
  })

  it('keeps a sequence read-only', async () => {
    await load()
    const w = mount(PadButtonEditor, { props: { part: part('ps5', 'circle'), kind: 'ps5' } })
    expect(w.text()).toContain('Left sip then Right sip')
    expect(w.find('select').exists()).toBe(false)
  })

  it('removes a row', async () => {
    const docStore = await load()
    const w = mount(PadButtonEditor, { props: { part: part('ps5', 'cross'), kind: 'ps5' } })
    await w.find('.btn--danger').trigger('click')
    expect(docStore.mappingsForOutput('x')).toHaveLength(0)
  })

  it('counts a blank row already in the file instead of showing an empty picker', async () => {
    const docStore = await load()
    docStore.addMapping(docStore.doc!.modes[0]!.key, { output: 'right_1', inputs: [] })
    const w = mount(PadButtonEditor, { props: { part: part('ps5', 'r1'), kind: 'ps5' } })
    expect(w.find('select').exists()).toBe(false)
    expect(w.text()).toContain('also has a row for this with nothing to press it')
  })

  it('folds the touchpad swipes away until asked for', async () => {
    await load()
    const w = mount(PadButtonEditor, { props: { part: part('ps5', 'touchpad'), kind: 'ps5' } })
    expect(w.findAll('.output')).toHaveLength(1)
    const more = w.findAll('button').find((b) => b.text().includes('Show 4 more'))!
    await more.trigger('click')
    expect(w.findAll('.output')).toHaveLength(5)
  })
})
