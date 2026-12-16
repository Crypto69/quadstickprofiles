// Handing bytes to the user as a file. Every export path ends here, so the one
// anchor trick lives in one place.
//
// In the desktop build the API has already written the file into the exports
// folder (the X-Export-Path header says where), and an <a download> on a blob:
// URL is unreliable inside a WebView, so there the desktop app hands it over: it
// shows the file where it is, or, in the Mac App Store build, asks where to save it
// in a standard Save dialog (App Review refuses pre-set locations, 2.4.5(i)).
import { ref } from 'vue'
import type { Download } from '@/api/client'
import { desktopApi } from '@/desktop'

/** How long the blob: URL is kept alive after the click; see `saveBlob`. */
const REVOKE_DELAY_MS = 1000

/**
 * What happened to the file: the browser downloaded it, the desktop app put it at
 * `path` (and showed it), or the person cancelled the desktop app's Save dialog.
 */
export type SaveResult =
  | { how: 'downloaded' }
  | { how: 'saved'; path: string }
  | { how: 'cancelled' }

/**
 * Save a blob under `filename` through a transient download link, or, in the
 * desktop build with a known `exportPath`, let the desktop app hand over the file
 * the server wrote.
 */
export async function saveBlob(
  blob: Blob,
  filename: string,
  exportPath?: string | null,
): Promise<SaveResult> {
  const desktop = desktopApi()
  if (desktop && exportPath) {
    if (desktop.save_export) {
      const path = await desktop.save_export(exportPath)
      return path ? { how: 'saved', path } : { how: 'cancelled' }
    }
    void desktop.reveal(exportPath) // a build from before save_export
    return { how: 'saved', path: exportPath }
  }
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  // Revoking straight after click() blanks or aborts the download in Safari and in
  // some Firefox versions: the browser has not finished reading the blob yet. A
  // second is far longer than any browser needs and costs only the blob's memory.
  setTimeout(() => URL.revokeObjectURL(url), REVOKE_DELAY_MS)
  return { how: 'downloaded' }
}

/** The download, with where the desktop app put it (see `Download.savedPath`). */
export function withSaved(dl: Download, result: SaveResult): Download {
  if (result.how === 'downloaded') return dl
  return { ...dl, savedPath: result.how === 'saved' ? result.path : null }
}

/** Hand over a download and answer it with `savedPath` filled in. */
export async function deliver(dl: Download): Promise<Download> {
  return withSaved(dl, await saveBlob(dl.blob, dl.filename, dl.exportPath))
}

const asksWhere = ref(false)
let asked = false

/**
 * True in the Mac App Store build, where every save opens a Save dialog: the
 * buttons then say "Save the file…" rather than "Show in folder". Asked once.
 */
export function useSavesWithDialog() {
  if (!asked) {
    asked = true
    const desktop = desktopApi()
    void desktop?.saves_with_dialog?.().then((v) => (asksWhere.value = !!v), () => {})
  }
  return asksWhere
}

/** For tests: forget the answer, as a fresh page load would. */
export function resetSavesWithDialog() {
  asked = false
  asksWhere.value = false
}
