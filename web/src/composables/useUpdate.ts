// "Update available": the desktop app looks for a newer release on GitHub
// (desktop/update.py) and this follows what it finds. One shared state for the
// header button, the dialog and About's "Check for updates". In a browser, in the
// store builds and in older desktop builds there is nothing to follow and the
// button never appears.
import { computed, ref } from 'vue'
import { desktopApi, type UpdateState } from '@/desktop'

const BUSY = ['checking', 'downloading', 'verifying']
const FAST_MS = 400 // while something is happening
const FIRST_MS = 2000 // until the first check after start-up has answered
const FIRST_TRIES = 15 // ~30 s; offline it stays idle, so then the slow pace
const SLOW_MS = 60_000 // otherwise: the background check is every 12 hours
const WAIT_FOR_BRIDGE_MS = 1000 // pywebview adds its API a moment after the page loads
const BRIDGE_TRIES = 30

const state = ref<UpdateState>({ enabled: false, status: 'idle' })
const dialogOpen = ref(false)
let timer: ReturnType<typeof setTimeout> | undefined
let started = false
let tries = 0
let idlePolls = 0

function api() {
  const d = desktopApi()
  return d?.update_state ? d : null
}

function schedule(ms: number) {
  clearTimeout(timer)
  timer = setTimeout(poll, ms)
}

function take(next: UpdateState) {
  state.value = next
  if (!next.enabled) return
  if (BUSY.includes(next.status)) schedule(FAST_MS)
  else schedule(next.status === 'idle' && ++idlePolls < FIRST_TRIES ? FIRST_MS : SLOW_MS)
}

async function poll() {
  const d = api()
  if (!d) {
    if (++tries < BRIDGE_TRIES) schedule(WAIT_FOR_BRIDGE_MS)
    return
  }
  try {
    take(await d.update_state!())
  } catch {
    schedule(SLOW_MS)
  }
}

async function call(fn: 'update_check' | 'update_download' | 'update_cancel') {
  const f = api()?.[fn]
  if (!f) return
  try {
    take(await f())
  } catch {
    /* the next poll shows where it stands */
  }
  schedule(FAST_MS)
}

/** Start following the desktop app's update state. Safe to call more than once. */
export function startUpdatePolling() {
  if (started) return
  started = true
  window.addEventListener('pywebviewready', () => void poll())
  void poll()
}

export function useUpdate() {
  const s = state
  /** The header button shows from "available" on, until the app is updated. */
  const offered = computed(
    () => s.value.enabled && !!s.value.latest && !['idle', 'current', 'checking'].includes(s.value.status),
  )
  const percent = computed(() => {
    const { size = 0, received = 0 } = s.value
    return size ? Math.min(100, Math.floor((received / size) * 100)) : 0
  })
  return {
    state: s,
    offered,
    percent,
    dialogOpen,
    open() {
      dialogOpen.value = true
    },
    close() {
      dialogOpen.value = false
    },
    /** The header button: open the dialog and start the download at once. */
    openAndDownload() {
      dialogOpen.value = true
      if (s.value.status === 'available') void call('update_download')
    },
    check() {
      dialogOpen.value = true
      void call('update_check')
    },
    download: () => call('update_download'),
    cancel: () => call('update_cancel'),
  }
}

/** For tests: forget everything. */
export function resetUpdateForTests() {
  clearTimeout(timer)
  state.value = { enabled: false, status: 'idle' }
  dialogOpen.value = false
  started = false
  tries = 0
  idlePolls = 0
}
