import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import LibraryView from './LibraryView.vue'
import { useProfilesStore } from '@/stores/profiles'
import {
  catalog, conflict, fileResponse, noContent, notFound, profile, stubFetch, summary, validation,
} from '@/test/factories'

const RouterLinkStub = {
  props: ['to'],
  template: '<a :href="String(to)"><slot /></a>',
}

function mountLibrary() {
  return mount(LibraryView, {
    attachTo: document.body,
    global: { stubs: { RouterLink: RouterLinkStub } },
  })
}

/** Find a button by its visible label, anywhere including teleported dialogs. */
function button(label: string) {
  return [...document.body.querySelectorAll('button')].find((b) =>
    (b.textContent ?? '').trim().includes(label),
  )
}

async function settle(times = 6) {
  for (let i = 0; i < times; i++) await Promise.resolve()
  await new Promise((r) => setTimeout(r, 0))
}

describe('LibraryView', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.unstubAllGlobals()
    document.body.innerHTML = ''
  })

  afterEach(() => {
    document.body.innerHTML = ''
  })

  it('lists profiles with their facts and validation badge', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [
          summary({ validation: validation({ warnings: 2 }) }),
          summary({ id: 2, name: 'Call of Duty', csv_filename: 'cod.csv', game: 'Call of Duty', mode_count: 8 }),
        ],
      }),
    )
    const w = mountLibrary()
    await settle()
    const text = w.text()
    expect(text).toContain('ddfortnite')
    expect(text).toContain('ddfortnite.csv')
    expect(text).toContain('7 modes')
    expect(text).toContain('PlayStation names')
    expect(text).toContain('2 warnings')
    expect(text).toContain('Call of Duty')
    w.unmount()
  })

  it('offers a conversion to the other naming set, not the one it already uses', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [
          summary({ console: 'playstation' }),
          summary({ id: 2, name: 'COD Xbox', csv_filename: 'codxbox.csv', console: 'xbox' }),
        ],
      }),
    )
    const w = mountLibrary()
    await settle()
    expect(w.text()).toContain('To Xbox')
    expect(w.text()).toContain('To PlayStation')
    w.unmount()
  })

  it('warns on a profile whose emulation mode hides the flash drive', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [
          summary({ emulation_mode: 6, firmware: 2373 }),
          summary({ id: 2, name: 'Safe', csv_filename: 'safe.csv', emulation_mode: 4, firmware: 2373 }),
        ],
      }),
    )
    const w = mountLibrary()
    await settle()
    const warnings = w.findAll('.drive-warning')
    expect(warnings).toHaveLength(1)
    expect(warnings[0]!.text()).toContain('mode 6 hides the flash drive')
    expect(warnings[0]!.text()).toContain('2373')
    w.unmount()
  })

  it('says it cannot tell, rather than nothing, on a firmware the catalog does not know', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [summary({ emulation_mode: 4, firmware: 9999 })],
      }),
    )
    const w = mountLibrary()
    await settle()
    const warnings = w.findAll('.drive-warning')
    expect(warnings).toHaveLength(1)
    const text = warnings[0]!.text()
    expect(text).toMatch(/cannot tell\s+whether the flash drive stays visible/i)
    expect(text).toContain('9999')
    expect(text).toContain('emulation mode 4')
    expect(text).not.toContain('hides the flash drive')
    w.unmount()
  })

  it('shows the import findings after an import, and the profile it made', async () => {
    const findings = validation({
      warnings: 1,
      findings: [{ severity: 'warning', mode: null, row: null, message: 'Reference Card is stale' }],
      consequence: { warning: 'The QuadStick still loads this profile, but…' },
    })
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [summary()],
        'POST /api/profiles/import': { profile: profile({ modes: [] }), findings },
      }),
    )
    const w = mountLibrary()
    await settle()
    const store = (await import('@/stores/profiles')).useProfilesStore()
    await store.importFile(new File(['x'], 'ddfortnite.csv'))
    await settle()
    expect(document.body.textContent).toContain('Reference Card is stale')
    expect(document.body.textContent).toContain('still loads this profile')
    w.unmount()
  })

  it('explains a refused export instead of failing silently', async () => {
    // The list said clean when it loaded, but the API re-checks on export and refuses:
    // the button was enabled, so the refusal has to be explained.
    const v = validation({
      errors: 1,
      findings: [{ severity: 'error', mode: 2, row: 9, message: "Unknown output 'nope'" }],
      consequence: { error: 'The QuadStick will not read this profile correctly.' },
    })
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [summary()],
        '/api/profiles/1/export.csv': conflict('Export refused: fix the validation errors first', v),
      }),
    )
    const w = mountLibrary()
    await settle()
    button('Export CSV')!.click()
    await settle()
    expect(document.body.textContent).toContain('Export refused')
    expect(document.body.textContent).toContain("Unknown output 'nope'")
    expect(document.body.textContent).toContain('Mode 2, row 9')
    w.unmount()
  })

  it('disables Export for a profile with errors, and says why', async () => {
    const v = validation({
      errors: 1,
      findings: [{ severity: 'error', mode: 1, row: 4, message: "Unknown output 'nope'" }],
    })
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [
          summary({ validation: v }),
          summary({ id: 2, name: 'Clean', csv_filename: 'clean.csv' }),
          summary({ id: 3, name: 'Unchecked', csv_filename: 'unchecked.csv', validation: null }),
        ],
      }),
    )
    const w = mountLibrary()
    await settle()
    const exports = w.findAll('button').filter((b) => b.text() === 'Export CSV')
    expect(exports).toHaveLength(3)
    expect(exports[0]!.attributes('disabled')).toBeDefined()
    expect(exports[0]!.attributes('title')).toMatch(/fix the errors first/i)
    // a clean profile, and one the API has not checked, both stay exportable
    expect(exports[1]!.attributes('disabled')).toBeUndefined()
    expect(exports[1]!.attributes('title')).toBe('')
    expect(exports[2]!.attributes('disabled')).toBeUndefined()
    w.unmount()
  })

  it('hands the file over and then shows the install checklist', async () => {
    const click = vi.fn()
    const orig = document.createElement.bind(document)
    vi.spyOn(document, 'createElement').mockImplementation((tag: string) => {
      const el = orig(tag) as HTMLElement
      if (tag === 'a') el.click = click
      return el
    })
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [summary()],
        '/api/profiles/1/export.csv': fileResponse('QuadStick Configuration,Version 1.4,,x\r\n', {
          filename: 'ddfortnite.csv',
          contentType: 'text/csv',
          exportPath: '/app/exports/ddfortnite.csv',
        }),
      }),
    )
    const w = mountLibrary()
    await settle()
    button('Export CSV')!.click()
    await settle()
    expect(click).toHaveBeenCalled() // the download happened
    expect(document.body.textContent).toContain('Put this profile on the QuadStick')
    expect(document.body.textContent).toContain('default.csv')
    w.unmount()
  })

  it('asks before deleting, and only deletes on confirmation', async () => {
    const fetchMock = stubFetch({
      '/api/catalog': catalog(),
      '/api/profiles?templates=true': [],
      '/api/profiles?validate=true': [summary()],
      'DELETE /api/profiles/1': noContent(),
    })
    vi.stubGlobal('fetch', fetchMock)
    const w = mountLibrary()
    await settle()

    button('Delete')!.click()
    await settle()
    expect(document.body.textContent).toContain('Delete this profile?')
    expect(fetchMock.mock.calls.some((c) => c[1]?.method === 'DELETE')).toBe(false)

    button('Keep it')!.click()
    await settle()
    expect(fetchMock.mock.calls.some((c) => c[1]?.method === 'DELETE')).toBe(false)

    button('Delete')!.click()
    await settle()
    // the dialog's own confirm button, not the row's
    const confirm = [...document.body.querySelectorAll('footer button')].find((b) =>
      (b.textContent ?? '').trim() === 'Delete',
    ) as HTMLButtonElement
    confirm.click()
    await settle()
    expect(fetchMock.mock.calls.some((c) => c[1]?.method === 'DELETE')).toBe(true)
    w.unmount()
  })

  /** The dialog's own confirm button, not the row's Delete. */
  function confirmButton() {
    return [...document.body.querySelectorAll('footer button')].find(
      (b) => (b.textContent ?? '').trim() === 'Delete',
    ) as HTMLButtonElement
  }

  it('sends one DELETE on a double activation, and disables the confirm meanwhile', async () => {
    // This audience activates a button twice more readily than most; a second DELETE
    // would answer 404 and show that as an error after the first one succeeded.
    let release: (() => void) | undefined
    const gate = new Promise<void>((r) => (release = r))
    const inner = stubFetch({
      '/api/catalog': catalog(),
      '/api/profiles?templates=true': [],
      '/api/profiles?validate=true': [summary()],
      'DELETE /api/profiles/1': noContent(),
    })
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      if (init?.method === 'DELETE') await gate
      return inner(input, init)
    })
    vi.stubGlobal('fetch', fetchMock)
    const w = mountLibrary()
    await settle()

    button('Delete')!.click()
    await settle()
    confirmButton().click()
    await settle()
    expect(confirmButton().disabled).toBe(true)
    confirmButton().click() // the second activation, while the first is away
    await settle()
    expect(fetchMock.mock.calls.filter((c) => c[1]?.method === 'DELETE')).toHaveLength(1)

    release!()
    // the DELETE, then the reload it triggers, must both land before the test ends,
    // or the reload's fetch turns up in the next test's call count
    await vi.waitFor(() => expect(document.body.textContent).not.toContain('Delete this profile?'))
    await settle()
    expect(useProfilesStore().busyId).toBeNull()
    expect(useProfilesStore().error).toBeNull()
    w.unmount()
  })

  it('keeps the delete dialog open, and says why, when the delete fails', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [summary()],
        'DELETE /api/profiles/1': notFound(),
      }),
    )
    const w = mountLibrary()
    await settle()

    button('Delete')!.click()
    await settle()
    confirmButton().click()
    await settle()

    // the page banner sits behind the scrim, so the reason has to be in the dialog
    expect(document.body.textContent).toContain('Delete this profile?')
    expect(document.body.textContent).toContain('Profile not found')
    const store = useProfilesStore()
    expect(store.busyId).toBeNull()
    expect(confirmButton().disabled).toBe(false)
    w.unmount()
  })

  it.each([
    ['Print detailed sheets', '/api/profiles/1/card.html'],
    ['Print summary', '/api/profiles/1/summary.html'],
  ])('opens %s in its own tab, from the API not the SPA route', async (label, url) => {
    const openSpy = vi.fn()
    vi.stubGlobal('open', openSpy)
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [summary()],
      }),
    )
    const w = mountLibrary()
    await settle()
    button(label)!.click()
    await settle()
    expect(openSpy).toHaveBeenCalledWith(url, '_blank', 'noopener')
    w.unmount()
  })

  it('sends the print pages to the system browser in the desktop build', async () => {
    const openSpy = vi.fn()
    vi.stubGlobal('open', openSpy)
    const open_external = vi.fn().mockResolvedValue(undefined)
    window.pywebview = { api: { reveal: vi.fn(), open_external } }
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [summary()],
      }),
    )
    const w = mountLibrary()
    await settle()
    button('Print detailed sheets')!.click()
    await settle()
    expect(open_external).toHaveBeenCalledWith(`${window.location.origin}/api/profiles/1/card.html`)
    expect(openSpy).not.toHaveBeenCalled()
    delete window.pywebview
    w.unmount()
  })

  it('invites an import when the library is empty', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [],
      }),
    )
    const w = mountLibrary()
    await settle()
    expect(w.text()).toContain('Nothing here yet')
    expect(w.text()).toContain('.xlsx')
    expect(w.text()).toContain('.csv')
    w.unmount()
  })

  it('offers two panels, Default or a game, and none of the other starters', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?validate=true': [summary()],
        '/api/profiles?templates=true': [
          summary({ id: 9, name: 'Default', csv_filename: 'default.csv', is_template: true, mode_count: 6 }),
          summary({ id: 10, name: 'Fortnite starter', is_template: true, mode_count: 7 }),
        ],
        '/api/games': [{ game: 'Racer (Xbox)', modes: ['Drive', 'Walk'] }],
      }),
    )
    const w = mountLibrary()
    await settle()
    button('New profile')!.click()
    await settle()
    const text = document.body.textContent ?? ''
    expect(text).toContain('Default')
    expect(text).toContain('6 modes')
    expect(text).toContain('Which game is it for?')
    expect(text).not.toContain('Fortnite starter')
    const box = document.body.querySelector<HTMLInputElement>('[data-test="game"]')!
    expect(box.placeholder).toBe('Choose your game profile')
    // the arrow makes it a drop-down: it opens every game
    document.body.querySelector<HTMLButtonElement>('[data-test="game-arrow"]')!.click()
    await settle()
    expect(document.body.querySelectorAll('[data-test="game-option"]')).toHaveLength(1)
    w.unmount()
  })

  it('is Default or a game, never both, and copies the Default starter', async () => {
    const fetchMock = stubFetch({
      '/api/catalog': catalog(),
      '/api/profiles?validate=true': [summary()],
      '/api/profiles?templates=true': [
        summary({ id: 9, name: 'Default', csv_filename: 'default.csv', is_template: true, mode_count: 6 }),
      ],
      '/api/games': [{ game: 'Racer (Xbox)', modes: ['Drive'] }],
      'POST /api/profiles/from-template/9': profile({ id: 24, name: 'Mine' }),
    })
    vi.stubGlobal('fetch', fetchMock)
    const w = mountLibrary()
    await settle()
    button('New profile')!.click()
    await settle()
    const name = document.body.querySelector<HTMLInputElement>('#np-name')!
    name.value = 'Mine'
    name.dispatchEvent(new Event('input'))
    await settle()
    // a name alone is not enough: it starts from one of the two
    expect(button('Create')!.disabled).toBe(true)

    const box = document.body.querySelector<HTMLInputElement>('[data-test="game"]')!
    box.value = 'Tetris'
    box.dispatchEvent(new Event('input'))
    await settle()
    expect(document.body.querySelector('[data-test="start-game"]')!.classList).toContain('on')

    // choosing Default empties the game
    const radio = document.body.querySelector<HTMLInputElement>('[data-test="start-default"] input')!
    radio.checked = true
    radio.dispatchEvent(new Event('change'))
    await settle()
    expect(box.value).toBe('')
    expect(document.body.querySelector('[data-test="start-game"]')!.classList).not.toContain('on')
    expect(button('Create')!.disabled).toBe(false)

    button('Create')!.click()
    await settle()
    const call = fetchMock.mock.calls.find((c) => String(c[0]).includes('from-template/9'))
    expect(JSON.parse(String(call![1]!.body))).toEqual({ name: 'Mine', csv_filename: 'mine.csv' })
    w.unmount()
  })

  it('makes a mode per game mode, with its labels and nothing mapped', async () => {
    const fetchMock = stubFetch({
      '/api/catalog': catalog(),
      '/api/profiles?validate=true': [summary()],
      '/api/games': [{ game: 'Racer (Xbox)', modes: ['Drive', 'Walk'] }],
      '/api/games/Racer%20(Xbox)': {
        game: 'Racer (Xbox)',
        outputs: { start: 'Pause' },
        modes: [
          { name: 'Drive', actions: { right_2: 'Gas' } },
          { name: 'Walk', actions: { x: 'Jump' } },
        ],
      },
      'POST /api/profiles': profile({ id: 22, name: 'Racer (Xbox)' }),
    })
    vi.stubGlobal('fetch', fetchMock)
    const w = mountLibrary()
    await settle()
    button('New profile')!.click()
    await settle()

    const box = document.body.querySelector<HTMLInputElement>('[data-test="game"]')!
    box.value = 'racer'
    box.dispatchEvent(new Event('input'))
    await settle()
    document.body.querySelector<HTMLElement>('[data-test="game-option"]')!.click()
    await settle()
    // picking the game names the profile and says what it will make
    expect(document.body.querySelector<HTMLInputElement>('#np-name')!.value).toBe('Racer (Xbox)')
    expect(document.body.querySelector('[data-test="game-modes"]')!.textContent).toContain('Drive, Walk')

    button('Create')!.click()
    await settle()
    const call = fetchMock.mock.calls.find((c) => String(c[0]).endsWith('/api/profiles') && c[1]?.method === 'POST')
    const body = JSON.parse(String(call![1]!.body))
    expect(body).toMatchObject({ name: 'Racer (Xbox)', game: 'Racer (Xbox)', console: 'xbox' })
    expect(body.modes.map((m: { name: string }) => m.name)).toEqual(['Drive', 'Walk'])
    expect(body.modes[0].mappings.map((m: { output: string }) => m.output))
      .toEqual(['increment_mode', 'decrement_mode'])
    expect(body.game_actions).toContainEqual({ output: 'x', action: 'Jump', mode_name: 'Walk' })
    w.unmount()
  })

  it('imports a game profile of your own and picks it, and explains the format', async () => {
    let imported = false
    const fetchMock = stubFetch({
      '/api/catalog': catalog(),
      '/api/profiles?validate=true': [summary()],
      '/api/games': () => (imported ? [{ game: 'Kart (PS5)', modes: ['Race', 'Menu'] }] : []),
      'POST /api/games/import': () => {
        imported = true
        return {
          game: { game: 'Kart (PS5)', outputs: {}, modes: [
            { name: 'Race', actions: { right_2: 'Gas' } }, { name: 'Menu', actions: { x: 'OK' } },
          ] },
          replaced: false,
          warnings: [{ message: 'Line 9: "Paddle" is not a button the app knows', code: null, params: {} }],
        }
      },
    })
    vi.stubGlobal('fetch', fetchMock)
    const w = mountLibrary()
    await settle()
    button('New profile')!.click()
    await settle()

    // the help: a small "?" that opens how a game profile is written
    const help = document.body.querySelector<HTMLButtonElement>('[data-test="np-game-help"]')!
    expect(help.getAttribute('aria-expanded')).toBe('false')
    help.click()
    await settle()
    const text = document.body.querySelector('[data-test="np-game-help-text"]')!.textContent!
    expect(text).toContain('Platform: PlayStation')
    expect(text).toContain('## On foot')
    expect(help.getAttribute('aria-expanded')).toBe('true')

    // the import: the same Markdown upload as the controller tab, then that game is picked
    expect(button('Import game profile')).toBeTruthy()
    const input = document.body.querySelector<HTMLInputElement>('input[type="file"][accept=".md,.markdown,.txt"]')!
    const file = new File(['# Kart\nPlatform: PS5\n'], 'kart.md', { type: 'text/markdown' })
    Object.defineProperty(input, 'files', { value: [file] })
    input.dispatchEvent(new Event('change'))
    await settle(10)
    expect(fetchMock.mock.calls.some((c) => String(c[0]).endsWith('/api/games/import'))).toBe(true)
    expect(document.body.querySelector<HTMLInputElement>('[data-test="game"]')!.value).toBe('Kart (PS5)')
    expect(document.body.querySelector('[data-test="np-game-notice"]')!.textContent).toContain('Kart (PS5)')
    expect(document.body.querySelector('[data-test="game-modes"]')!.textContent).toContain('Race, Menu')
    expect(document.body.textContent).toContain('Paddle')
    expect(document.body.querySelector<HTMLInputElement>('#np-name')!.value).toBe('Kart (PS5)')
    w.unmount()
  })

  it('downloads a sample game file, the game chosen from a drop-down', async () => {
    const click = vi.fn()
    const orig = document.createElement.bind(document)
    vi.spyOn(document, 'createElement').mockImplementation((tag: string) => {
      const el = orig(tag) as HTMLElement
      if (tag === 'a') el.click = click
      return el
    })
    URL.createObjectURL = vi.fn(() => 'blob:x')
    URL.revokeObjectURL = vi.fn()
    const fetchMock = stubFetch({
      '/api/catalog': catalog(),
      '/api/profiles?validate=true': [summary()],
      '/api/games': [],
      '/api/games/samples': [
        { game: 'Apex Legends (PS5)', file: 'Apex_Legends_PS5_Controls.md' },
        { game: 'Grand Theft Auto VI (PS5)', file: 'GTA_6_PS5_Controls.md' },
      ],
      '/api/games/samples/Apex_Legends_PS5_Controls.md': fileResponse('# Apex Legends\n', {
        filename: 'Apex_Legends_PS5_Controls.md', contentType: 'text/markdown',
      }),
    })
    vi.stubGlobal('fetch', fetchMock)
    const w = mountLibrary()
    await settle()
    button('New profile')!.click()
    await settle()
    document.body.querySelector<HTMLButtonElement>('[data-test="np-game-help"]')!.click()
    await settle()
    button('Download sample file')!.click()
    await settle()
    const select = document.body.querySelector<HTMLSelectElement>('[data-test="np-sample-game"]')!
    expect([...select.options].map((o) => o.text)).toEqual(['Apex Legends (PS5)', 'Grand Theft Auto VI (PS5)'])
    expect(select.value).toBe('GTA_6_PS5_Controls.md') // GTA 6 first, the fullest
    select.value = 'Apex_Legends_PS5_Controls.md'
    select.dispatchEvent(new Event('change'))
    await settle()
    document.body.querySelector<HTMLButtonElement>('[data-test="np-sample-save"]')!.click()
    await settle(10)
    expect(fetchMock.mock.calls.some((c) => String(c[0]).endsWith('/api/games/samples/Apex_Legends_PS5_Controls.md'))).toBe(true)
    expect(click).toHaveBeenCalled()
    expect(document.body.querySelector('[data-test="np-sample-note"]')!.textContent).toContain('Apex_Legends_PS5_Controls.md')
    w.unmount()
  })

  it('keeps a game with no list as just its name', async () => {
    const fetchMock = stubFetch({
      '/api/catalog': catalog(),
      '/api/profiles?validate=true': [summary()],
      '/api/games': [{ game: 'Racer (Xbox)', modes: ['Drive'] }],
      'POST /api/profiles': profile({ id: 23, name: 'Tetris' }),
    })
    vi.stubGlobal('fetch', fetchMock)
    const w = mountLibrary()
    await settle()
    button('New profile')!.click()
    await settle()
    const box = document.body.querySelector<HTMLInputElement>('[data-test="game"]')!
    box.value = 'Tetris'
    box.dispatchEvent(new Event('input'))
    box.dispatchEvent(new Event('blur'))
    await settle()
    expect(document.body.querySelector('[data-test="game-no-list"]')!.textContent).toContain('Tetris')
    const name = document.body.querySelector<HTMLInputElement>('#np-name')!
    name.value = 'Tetris'
    name.dispatchEvent(new Event('input'))
    await settle()
    button('Create')!.click()
    await settle()
    const call = fetchMock.mock.calls.find((c) => String(c[0]).endsWith('/api/profiles') && c[1]?.method === 'POST')
    const body = JSON.parse(String(call![1]!.body))
    expect(body).toEqual({ name: 'Tetris', csv_filename: 'tetris.csv', game: 'Tetris' })
    w.unmount()
  })

  it('keeps the starters off the library shelf', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        // the API filters, so the library request never returns a template
        '/api/profiles?validate=true': [summary({ name: 'Mine' })],
        '/api/profiles?templates=true': [
          summary({ id: 10, name: 'A starter', is_template: true, template_note: 'x' }),
        ],
      }),
    )
    const w = mountLibrary()
    await settle()
    const rows = w.findAll('.profile h2').map((h) => h.text())
    expect(rows).toEqual(['Mine'])
    w.unmount()
  })

  it('distinguishes "no results" from "no profiles"', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [],
        '/api/profiles?q=zzz&validate=true': [],
      }),
    )
    const w = mountLibrary()
    await settle()
    const store = (await import('@/stores/profiles')).useProfilesStore()
    store.search = 'zzz'
    await store.load()
    await settle()
    expect(w.text()).toContain('No profile matches')
    expect(w.text()).not.toContain('Nothing here yet')
    w.unmount()
  })

  // ------------------------------------------------- name and filename dialogs
  /**
   * The QuadStick loads a profile by its *filename*; the name is cosmetic. Duplicate
   * used to fire immediately and leave "cvcodww2 (copy)" living in `cvcodww2_copy.csv`,
   * so there was no telling which file on the stick was which.
   */
  function field(id: string) {
    return document.body.querySelector<HTMLInputElement>(`#${id}`)!
  }

  async function type(id: string, value: string) {
    const el = field(id)
    el.value = value
    el.dispatchEvent(new Event('input'))
    await settle()
  }

  /** The dialog's own confirm, not a row button of the same name. */
  function footerButton(label: string) {
    return [...document.body.querySelectorAll('footer button')].find(
      (b) => (b.textContent ?? '').trim() === label,
    ) as HTMLButtonElement
  }

  function oneProfile(extra: Record<string, unknown> = {}) {
    return stubFetch({
      '/api/catalog': catalog(),
      '/api/profiles?templates=true': [],
      '/api/profiles?validate=true': [
        summary({ id: 1, name: 'cvcodww2', csv_filename: 'cvcodww2.csv' }),
      ],
      ...extra,
    })
  }

  it('asks for a name before duplicating, instead of inventing a mismatched pair', async () => {
    const fetchMock = oneProfile({
      'POST /api/profiles/1/duplicate?name=cvcodww2_copy&csv_filename=cvcodww2_copy.csv':
        profile({ id: 2, name: 'cvcodww2_copy', csv_filename: 'cvcodww2_copy.csv' }),
    })
    vi.stubGlobal('fetch', fetchMock)
    const w = mountLibrary()
    await settle()

    button('Duplicate')!.click()
    await settle()
    // nothing sent yet — it asks first
    expect(fetchMock.mock.calls.some((c) => String(c[0]).includes('/duplicate'))).toBe(false)
    expect(document.body.textContent).toContain('Make a copy')

    // prefilled so that pressing the confirm straight away gives a matching pair
    expect(field('job-name').value).toBe('cvcodww2_copy')
    expect(field('job-file').placeholder).toBe('cvcodww2_copy.csv')

    footerButton('Make the copy').click()
    await settle()
    const call = fetchMock.mock.calls.find((c) => String(c[0]).includes('/duplicate'))!
    expect(String(call[0])).toContain('name=cvcodww2_copy')
    expect(String(call[0])).toContain('csv_filename=cvcodww2_copy.csv')
    w.unmount()
  })

  it('follows the typed name with the suggested filename, keeping _ and -', async () => {
    // The old slug() stripped _ and -, so `cod_ww2` became `codww2.csv` — a different
    // file from the one the owner has on the stick.
    vi.stubGlobal('fetch', oneProfile())
    const w = mountLibrary()
    await settle()
    button('Duplicate')!.click()
    await settle()

    await type('job-name', 'cod_ww2')
    expect(field('job-file').placeholder).toBe('cod_ww2.csv')
    await type('job-name', 'Call of Duty: WW2')
    expect(field('job-file').placeholder).toBe('call_of_duty_ww2.csv')
    w.unmount()
  })

  it('sends a filename the user typed over, rather than the suggestion', async () => {
    const fetchMock = oneProfile({
      'POST /api/profiles/1/duplicate?name=Tweaked&csv_filename=keepme.csv':
        profile({ id: 2, name: 'Tweaked', csv_filename: 'keepme.csv' }),
    })
    vi.stubGlobal('fetch', fetchMock)
    const w = mountLibrary()
    await settle()
    button('Duplicate')!.click()
    await settle()

    await type('job-name', 'Tweaked')
    await type('job-file', 'keepme.csv')
    // typing the name again must not stomp on the filename the user chose
    await type('job-name', 'Tweaked')
    expect(field('job-file').value).toBe('keepme.csv')

    footerButton('Make the copy').click()
    await settle()
    const call = fetchMock.mock.calls.find((c) => String(c[0]).includes('/duplicate'))!
    expect(String(call[0])).toContain('csv_filename=keepme.csv')
    w.unmount()
  })

  it('asks for a name before converting, and sends both through', async () => {
    const fetchMock = oneProfile({
      'POST /api/profiles/1/convert': {
        profile: profile({ id: 3, console: 'xbox' }),
        notes: [],
        suggested_csv_filename: 'cvcodww2_xbox.csv',
      },
    })
    vi.stubGlobal('fetch', fetchMock)
    const w = mountLibrary()
    await settle()

    button('To Xbox')!.click()
    await settle()
    expect(fetchMock.mock.calls.some((c) => String(c[0]).includes('/convert'))).toBe(false)
    expect(field('job-name').value).toBe('cvcodww2_xbox')

    footerButton('Convert').click()
    await settle()
    const call = fetchMock.mock.calls.find((c) => String(c[0]).includes('/convert'))!
    expect(JSON.parse(String(call[1]!.body))).toEqual({
      target: 'xbox', name: 'cvcodww2_xbox', csv_filename: 'cvcodww2_xbox.csv',
    })
    w.unmount()
  })

  it('renames from the library, and the list shows the new pair', async () => {
    const fetchMock = stubFetch({
      '/api/catalog': catalog(),
      '/api/profiles?templates=true': [],
      '/api/profiles?validate=true': (() => {
        let renamed = false
        return () => {
          const rows = renamed
            ? [summary({ id: 1, name: 'COD WW2', csv_filename: 'cod_ww2.csv' })]
            : [summary({ id: 1, name: 'cvcodww2', csv_filename: 'cvcodww2.csv' })]
          renamed = true
          return rows
        }
      })(),
      'PATCH /api/profiles/1': profile({ name: 'COD WW2', csv_filename: 'cod_ww2.csv' }),
    })
    vi.stubGlobal('fetch', fetchMock)
    const w = mountLibrary()
    await settle()

    button('Rename')!.click()
    await settle()
    // prefilled with what the profile has now, so an untouched save changes nothing
    expect(field('job-name').value).toBe('cvcodww2')
    expect(field('job-file').value).toBe('cvcodww2.csv')

    await type('job-name', 'COD WW2')
    await type('job-file', 'cod_ww2.csv')
    footerButton('Save').click()
    await settle()

    const call = fetchMock.mock.calls.find((c) => c[1]?.method === 'PATCH')!
    expect(JSON.parse(String(call[1]!.body))).toEqual({
      name: 'COD WW2', csv_filename: 'cod_ww2.csv',
    })
    expect(document.body.textContent).not.toContain('Rename this profile')
    expect(w.text()).toContain('cod_ww2.csv')
    w.unmount()
  })

  it('says nothing when the name and the filename differ — that is not a fault', async () => {
    // The firmware never reads the name, so "Fortnite - Dad's build" beside
    // ddfortnite.csv is a good label, not a problem. Auto-fill is a convenience; the
    // two fields are independent and neither nags about the other.
    vi.stubGlobal('fetch', oneProfile())
    const w = mountLibrary()
    await settle()
    button('Rename')!.click()
    await settle()

    await type('job-name', "Fortnite - Dad's build")
    const panel = document.body.querySelector('.panel')!
    expect(panel.textContent).not.toMatch(/do not match|goes by the file|will be the file/i)
    expect(panel.querySelectorAll('.mismatch')).toHaveLength(0)
    expect(field('job-file').getAttribute('aria-invalid')).toBeNull()
    // and nothing is rewritten under the user, nor is saving blocked
    expect(field('job-file').value).toBe('cvcodww2.csv')
    expect(footerButton('Save').disabled).toBe(false)
    w.unmount()
  })

  it('keeps the dialog open, and says why inside it, when the request fails', async () => {
    vi.stubGlobal('fetch', oneProfile({ 'PATCH /api/profiles/1': notFound() }))
    const w = mountLibrary()
    await settle()
    button('Rename')!.click()
    await settle()
    footerButton('Save').click()
    await settle()

    // the page banner sits behind the scrim, so the reason has to be in the dialog
    expect(document.body.textContent).toContain('Rename this profile')
    expect(document.body.querySelector('.panel')!.textContent).toContain('Profile not found')
    expect(useProfilesStore().busyId).toBeNull()
    expect(footerButton('Save').disabled).toBe(false)
    w.unmount()
  })

  it('sends one request on a double activation, and disables the confirm meanwhile', async () => {
    let release: (() => void) | undefined
    const gate = new Promise<void>((r) => (release = r))
    const inner = oneProfile({
      'POST /api/profiles/1/duplicate?name=cvcodww2_copy&csv_filename=cvcodww2_copy.csv':
        profile({ id: 2 }),
    })
    // Every request this test starts is tracked, so the end of the test can wait for
    // all of them to have *finished* rather than guessing from the DOM. A reload still
    // in flight when the test ends turns up in a later test's call count.
    const inFlight = new Set<Promise<unknown>>()
    const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const p = (async () => {
        if (String(input).includes('/duplicate')) await gate
        return inner(input, init)
      })()
      inFlight.add(p)
      void p.catch(() => {}).finally(() => inFlight.delete(p))
      return p
    })
    const quiet = async () => {
      while (inFlight.size) {
        await Promise.allSettled([...inFlight])
        await settle()
      }
    }
    vi.stubGlobal('fetch', fetchMock)
    const w = mountLibrary()
    await settle()

    button('Duplicate')!.click()
    await settle()
    footerButton('Make the copy').click()
    await settle()
    expect(footerButton('Make the copy').disabled).toBe(true)
    footerButton('Make the copy').click() // the second activation, while the first is away
    await settle()
    expect(fetchMock.mock.calls.filter((c) => String(c[0]).includes('/duplicate'))).toHaveLength(1)

    release!()
    // The POST and the reload it triggers must both finish before the test ends.
    await quiet()
    expect(document.body.textContent).not.toContain('Make a copy')
    expect(useProfilesStore().busyId).toBeNull()
    expect(useProfilesStore().error).toBeNull()
    w.unmount()
  })

  it('does not carry an earlier failure into a freshly opened dialog', async () => {
    vi.stubGlobal('fetch', oneProfile({ 'PATCH /api/profiles/1': notFound() }))
    const w = mountLibrary()
    await settle()
    button('Rename')!.click()
    await settle()
    footerButton('Save').click()
    await settle()
    expect(document.body.querySelector('.panel')!.textContent).toContain('Profile not found')

    button('Close')!.click()
    await settle()
    button('Duplicate')!.click()
    await settle()
    expect(document.body.querySelector('.panel')!.textContent).not.toContain('Profile not found')
    w.unmount()
  })

  it('suggests a filename that keeps _ and - for a brand-new profile too', async () => {
    const fetchMock = stubFetch({
      '/api/catalog': catalog(),
      '/api/profiles?validate=true': [summary()],
      '/api/profiles?templates=true': [],
      'POST /api/profiles': profile({ id: 21, name: 'cod_ww2' }),
    })
    vi.stubGlobal('fetch', fetchMock)
    const w = mountLibrary()
    await settle()
    button('New profile')!.click()
    await settle()
    const box = document.body.querySelector<HTMLInputElement>('[data-test="game"]')!
    box.value = 'Call of Duty WWII'      // a game with no list: the game panel, nothing copied
    box.dispatchEvent(new Event('input'))
    await type('np-name', 'cod_ww2')
    button('Create')!.click()
    await settle()
    const call = fetchMock.mock.calls.find(
      (c) => String(c[0]).endsWith('/api/profiles') && c[1]?.method === 'POST',
    )!
    // the old slug() stripped the underscore and produced codww2.csv
    expect(JSON.parse(String(call[1]!.body))).toMatchObject({ csv_filename: 'cod_ww2.csv' })
    w.unmount()
  })

  // ---------------------------------------------------------------- filters
  /** Three profiles spanning both consoles and both emulation modes the catalog knows. */
  function mixedLibrary() {
    return stubFetch({
      '/api/catalog': catalog(),
      '/api/profiles?templates=true': [],
      '/api/profiles?validate=true': [
        summary({ id: 1, name: 'PS four', console: 'playstation', emulation_mode: 4 }),
        summary({ id: 2, name: 'PS six', console: 'playstation', emulation_mode: 6 }),
        summary({ id: 3, name: 'Xbox four', console: 'xbox', emulation_mode: 4 }),
      ],
    })
  }

  /**
   * Click a filter chip by its visible label. Matched on the label span alone, and
   * exactly: the chip's own text also carries the count, and "PS4 / PS5" is a prefix
   * of "PS4 / PS5, no drive", so a loose match would tick the wrong one.
   */
  async function tick(w: ReturnType<typeof mountLibrary>, label: string) {
    const chip = w
      .findAll('.chip')
      .find((c) => c.findAll('span').some((s) => s.text() === label))
    if (!chip) throw new Error(`no filter chip labelled ${label}`)
    await chip.find('input').setValue(true)
    await settle()
  }

  function names(w: ReturnType<typeof mountLibrary>) {
    return w.findAll('.profile h2').map((h) => h.text())
  }

  /** The visible label of every filter chip on offer, in document order. */
  function chipLabels(w: ReturnType<typeof mountLibrary>) {
    return w.findAll('.chip').map((c) => c.find('span').text())
  }

  it('narrows the list by button names', async () => {
    vi.stubGlobal('fetch', mixedLibrary())
    const w = mountLibrary()
    await settle()
    expect(names(w)).toHaveLength(3)
    await tick(w, 'Xbox')
    expect(names(w)).toEqual(['Xbox four'])
    w.unmount()
  })

  it('narrows the list by device, using the short label', async () => {
    vi.stubGlobal('fetch', mixedLibrary())
    const w = mountLibrary()
    await settle()
    await tick(w, 'PS4 / PS5, no drive')
    expect(names(w)).toEqual(['PS six'])
    w.unmount()
  })

  it('ANDs across groups but ORs within one', async () => {
    vi.stubGlobal('fetch', mixedLibrary())
    const w = mountLibrary()
    await settle()
    // Both device modes ticked = every profile that has either.
    await tick(w, 'PS4 / PS5, no drive')
    await tick(w, 'PS4 / PS5')
    expect(names(w)).toHaveLength(3)
    // Adding a console narrows it, because the groups combine with AND.
    await tick(w, 'PlayStation')
    expect(names(w)).toEqual(['PS four', 'PS six'])
    w.unmount()
  })

  it('counts ignore the chip’s own group, so a sibling never reads as zero', async () => {
    vi.stubGlobal('fetch', mixedLibrary())
    const w = mountLibrary()
    await settle()
    await tick(w, 'PlayStation')
    const xbox = w.findAll('.chip').find((c) => c.text().includes('Xbox'))
    // Ticking PlayStation must not make the Xbox chip claim there are no Xbox profiles.
    expect(xbox?.find('.count').text()).toBe('1')
    w.unmount()
  })

  it('hides a profile with no emulation mode from every device filter', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [
          summary({ id: 1, name: 'Known', emulation_mode: 4 }),
          // A second mode, so the Device group has something to narrow and appears.
          summary({ id: 2, name: 'Other', emulation_mode: 6 }),
          summary({ id: 3, name: 'Unknown', emulation_mode: null }),
        ],
      }),
    )
    const w = mountLibrary()
    await settle()
    expect(names(w)).toHaveLength(3)
    await tick(w, 'PS4 / PS5')
    expect(names(w)).toEqual(['Known'])
    w.unmount()
  })

  it('offers only the devices some profile actually uses', async () => {
    vi.stubGlobal('fetch', mixedLibrary())
    const w = mountLibrary()
    await settle()
    const labels = chipLabels(w)
    // The catalog knows modes 4 and 6; the fixtures use both, and no others exist.
    expect(labels).toContain('PS4 / PS5')
    expect(labels).toContain('PS4 / PS5, no drive')
    // No chip may read zero — every one offered must lead somewhere.
    for (const chip of w.findAll('.chip')) {
      expect(chip.find('.count').text()).not.toBe('0')
    }
    w.unmount()
  })

  it('drops a group that cannot narrow anything', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        // Both PlayStation, both mode 4: neither group can split them, so no bar.
        '/api/profiles?validate=true': [
          summary({ id: 1, name: 'One', console: 'playstation', emulation_mode: 4 }),
          summary({ id: 2, name: 'Two', console: 'playstation', emulation_mode: 4 }),
        ],
      }),
    )
    const w = mountLibrary()
    await settle()
    expect(w.find('.filters').exists()).toBe(false)
    expect(names(w)).toHaveLength(2)
    w.unmount()
  })

  it('keeps the Device group when only the consoles differ', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [
          summary({ id: 1, name: 'PS', console: 'playstation', emulation_mode: 4 }),
          summary({ id: 2, name: 'XB', console: 'xbox', emulation_mode: 4 }),
        ],
      }),
    )
    const w = mountLibrary()
    await settle()
    const legends = w.findAll('.group legend').map((l) => l.text())
    expect(legends).toEqual(['Button names'])
    w.unmount()
  })

  it('offers a way back when the filters hide everything', async () => {
    vi.stubGlobal('fetch', mixedLibrary())
    const w = mountLibrary()
    await settle()
    // Xbox exists, but no Xbox profile uses mode 6 — an empty combination the user
    // can reach by ticking two boxes that each look fruitful on their own.
    await tick(w, 'Xbox')
    await tick(w, 'PS4 / PS5, no drive')
    expect(names(w)).toHaveLength(0)
    expect(w.text()).toContain('No profile matches the filters')
    expect(w.text()).not.toContain('Nothing here yet')

    const clear = w.findAll('button').find((b) => b.text().includes('Clear filters'))
    await clear?.trigger('click')
    await settle()
    expect(names(w)).toHaveLength(3)
    w.unmount()
  })

  it('keeps a ticked chip on offer after it stops matching', async () => {
    vi.stubGlobal('fetch', mixedLibrary())
    const w = mountLibrary()
    await settle()
    await tick(w, 'Xbox')
    await tick(w, 'PS4 / PS5, no drive')
    // Both are now zero-count, but yanking a ticked chip away would strand the user
    // with a filter applied and no control to undo it.
    const labels = chipLabels(w)
    expect(labels).toContain('Xbox')
    expect(labels).toContain('PS4 / PS5, no drive')
    w.unmount()
  })

  it('shows no filter bar when there is nothing to narrow', async () => {
    vi.stubGlobal(
      'fetch',
      stubFetch({
        '/api/catalog': catalog(),
        '/api/profiles?templates=true': [],
        '/api/profiles?validate=true': [summary()],
      }),
    )
    const w = mountLibrary()
    await settle()
    expect(w.find('.filters').exists()).toBe(false)
    w.unmount()
  })

  it('filters without asking the API again', async () => {
    const fetchSpy = vi.fn(mixedLibrary())
    vi.stubGlobal('fetch', fetchSpy)
    const w = mountLibrary()
    await settle()
    const before = fetchSpy.mock.calls.length
    await tick(w, 'Xbox')
    expect(fetchSpy.mock.calls.length).toBe(before)
    w.unmount()
  })
})
