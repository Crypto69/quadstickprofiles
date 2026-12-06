import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import UpdateButton from './UpdateButton.vue'
import UpdateDialog from './UpdateDialog.vue'
import type { UpdateState } from '@/desktop'
import { resetUpdateForTests, startUpdatePolling } from '@/composables/useUpdate'

const base: UpdateState = {
  enabled: true,
  status: 'available',
  os: 'mac',
  app: 'QuadStick Profile Studio',
  current: '1.28',
  latest: '1.29',
  notes: '### Faster\n\n- **Quicker** export',
  page: 'https://github.com/Crypto69/quadstickprofiles/releases/tag/v1.29',
  message: '',
  size: 200e6,
  received: 0,
}

let current: UpdateState
const update_download = vi.fn()
const update_cancel = vi.fn()

function stubDesktop(state: Partial<UpdateState>) {
  current = { ...base, ...state }
  update_download.mockImplementation(async () => {
    current = { ...current, status: 'downloading', received: 84e6 }
    return current
  })
  update_cancel.mockImplementation(async () => current)
  window.pywebview = {
    api: {
      reveal: vi.fn(),
      open_external: vi.fn(),
      update_state: vi.fn(async () => current),
      update_check: vi.fn(async () => current),
      update_download,
      update_cancel,
    },
  }
}

async function settle(times = 6) {
  for (let i = 0; i < times; i++) await Promise.resolve()
  await new Promise((r) => setTimeout(r, 0))
}

let wrapper: ReturnType<typeof mount> | undefined

function both() {
  wrapper = mount(
    { components: { UpdateButton, UpdateDialog }, template: '<UpdateButton /><UpdateDialog />' },
    { attachTo: document.body },
  )
  return wrapper
}

describe('the update button and dialog', () => {
  beforeEach(() => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    resetUpdateForTests()
  })
  afterEach(() => {
    wrapper?.unmount()
    wrapper = undefined
    resetUpdateForTests()
    delete window.pywebview
    vi.useRealTimers()
  })

  it('shows nothing in a browser', async () => {
    const w = both()
    startUpdatePolling()
    await settle()
    expect(w.find('.update-btn').exists()).toBe(false)
  })

  it('shows nothing when this copy does not update itself (store builds)', async () => {
    stubDesktop({ enabled: false, status: 'idle', latest: '' })
    const w = both()
    startUpdatePolling()
    await settle()
    expect(w.find('.update-btn').exists()).toBe(false)
  })

  it('offers the new version; pressing it opens the notes and starts the download', async () => {
    stubDesktop({})
    const w = both()
    startUpdatePolling()
    await settle()
    const btn = w.find('.update-btn')
    expect(btn.text()).toBe('Update to 1.29')

    await btn.trigger('click')
    await settle()
    expect(update_download).toHaveBeenCalledOnce()
    const dialog = document.querySelector('[role="dialog"]')!
    expect(dialog.getAttribute('aria-label')).toBe('Update available')
    expect(dialog.textContent).toContain('QuadStick Profile Studio 1.29 is available.')
    expect(dialog.textContent).toContain('You have 1.28.')
    expect(dialog.querySelector('.notes strong')?.textContent).toBe('Quicker')
    expect(dialog.textContent).toContain('Downloading… 84 of 200 MB')
    expect(w.find('.update-btn').text()).toBe('Downloading 42%')
    const cancel = [...dialog.querySelectorAll('button')].find((b) => b.textContent?.includes('Cancel download'))
    cancel!.click()
    await settle()
    expect(update_cancel).toHaveBeenCalledOnce()
    expect(dialog.querySelector('a[href^="https://github.com/"]')?.textContent).toBe('Open the release page')
  })

  it('says what to do once the download is checked', async () => {
    stubDesktop({ status: 'ready', message: 'The disk image is open and checked. Quit …' })
    const w = both()
    startUpdatePolling()
    await settle()
    await w.find('.update-btn').trigger('click')
    await settle()
    expect(update_download).not.toHaveBeenCalled() // already here: not fetched again
    const dialog = document.querySelector('[role="dialog"]')!
    expect(dialog.querySelector('.ready')?.textContent).toContain('The disk image is open')
    expect(dialog.textContent).toContain('Show the disk image again')
  })

  it('says why it stopped and offers to try again', async () => {
    stubDesktop({ status: 'error', message: 'The download does not match the file in the release.' })
    const w = both()
    startUpdatePolling()
    await settle()
    await w.find('.update-btn').trigger('click')
    await settle()
    const dialog = document.querySelector('[role="dialog"]')!
    expect(dialog.querySelector('.error')?.textContent).toContain('does not match')
    const again = [...dialog.querySelectorAll('button')].find((b) => b.textContent?.includes('Try again'))
    again!.click()
    await settle()
    expect(update_download).toHaveBeenCalledOnce()
  })
})
