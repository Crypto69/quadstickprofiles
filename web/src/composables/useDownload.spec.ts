import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { deliver, resetSavesWithDialog, saveBlob, useSavesWithDialog } from './useDownload'

function trapAnchors() {
  const anchors: HTMLAnchorElement[] = []
  const orig = document.createElement.bind(document)
  vi.spyOn(document, 'createElement').mockImplementation((tag: string) => {
    const el = orig(tag) as HTMLElement
    if (tag === 'a') {
      el.click = vi.fn()
      anchors.push(el as HTMLAnchorElement)
    }
    return el
  })
  return anchors
}

describe('saveBlob', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
    delete window.pywebview
  })

  it('clicks a download link for the blob and releases the object URL later', async () => {
    const anchors = trapAnchors()
    const create = vi.spyOn(URL, 'createObjectURL').mockReturnValue('blob:one')
    const revoke = vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => {})

    const blob = new Blob(['x'], { type: 'text/csv' })
    expect(await saveBlob(blob, 'ddfortnite.csv')).toEqual({ how: 'downloaded' })

    expect(create).toHaveBeenCalledWith(blob)
    expect(anchors).toHaveLength(1)
    expect(anchors[0]!.getAttribute('href')).toBe('blob:one')
    expect(anchors[0]!.download).toBe('ddfortnite.csv')
    expect(anchors[0]!.click).toHaveBeenCalledTimes(1)
    // Revoking in the same tick as the click blanks the download in Safari and in
    // some Firefox versions: the browser has not read the blob yet.
    expect(revoke).not.toHaveBeenCalled()

    vi.runAllTimers()
    expect(revoke).toHaveBeenCalledTimes(1)
    expect(revoke).toHaveBeenCalledWith('blob:one')
  })

  it('reveals the file the server wrote in a desktop build from before save_export', async () => {
    const anchors = trapAnchors()
    const reveal = vi.fn().mockResolvedValue(undefined)
    window.pywebview = { api: { reveal, open_external: vi.fn() } }

    const blob = new Blob(['x'], { type: 'text/csv' })
    expect(await saveBlob(blob, 'ddfortnite.csv', '/Users/me/Documents/QuadStick exports/ddfortnite.csv')).toEqual({
      how: 'saved',
      path: '/Users/me/Documents/QuadStick exports/ddfortnite.csv',
    })

    expect(reveal).toHaveBeenCalledWith('/Users/me/Documents/QuadStick exports/ddfortnite.csv')
    expect(anchors).toHaveLength(0)
  })

  it('still downloads in the desktop build when the server gave no path', async () => {
    const anchors = trapAnchors()
    vi.spyOn(URL, 'createObjectURL').mockReturnValue('blob:two')
    vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => {})
    window.pywebview = { api: { reveal: vi.fn(), open_external: vi.fn() } }

    expect(await saveBlob(new Blob(['x']), 'prefs.csv', null)).toEqual({ how: 'downloaded' })
    expect(anchors).toHaveLength(1)
  })

  it('lets the desktop app hand the file over, and says where it went', async () => {
    const anchors = trapAnchors()
    const save_export = vi.fn().mockResolvedValue('C:\\Users\\me\\Desktop\\ddfortnite.csv')
    window.pywebview = { api: { reveal: vi.fn(), open_external: vi.fn(), save_export } }
    const dl = { blob: new Blob(['x']), filename: 'ddfortnite.csv', exportPath: '/data/exports/ddfortnite.csv' }
    const done = await deliver(dl)
    expect(save_export).toHaveBeenCalledWith('/data/exports/ddfortnite.csv')
    expect(done.savedPath).toBe('C:\\Users\\me\\Desktop\\ddfortnite.csv')
    expect(anchors).toHaveLength(0)
  })

  it('says nothing was saved when the Save dialog is cancelled', async () => {
    const save_export = vi.fn().mockResolvedValue(null)
    window.pywebview = { api: { reveal: vi.fn(), open_external: vi.fn(), save_export } }
    expect(await saveBlob(new Blob(['x']), 'a.csv', '/data/exports/a.csv')).toEqual({ how: 'cancelled' })
    const done = await deliver({ blob: new Blob(['x']), filename: 'a.csv', exportPath: '/data/exports/a.csv' })
    expect(done.savedPath).toBeNull()
  })

  it('asks the desktop app once whether saving opens a dialog', async () => {
    resetSavesWithDialog()
    const saves_with_dialog = vi.fn().mockResolvedValue(true)
    window.pywebview = { api: { reveal: vi.fn(), open_external: vi.fn(), saves_with_dialog } }
    const a = useSavesWithDialog()
    useSavesWithDialog()
    await Promise.resolve()
    await Promise.resolve()
    expect(a.value).toBe(true)
    expect(saves_with_dialog).toHaveBeenCalledTimes(1)
    resetSavesWithDialog()
  })
})
