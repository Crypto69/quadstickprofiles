/**
 * Which controller the editor's controller tab draws: PS5 or Xbox. It is the
 * owner's own choice, not the profile's — a PlayStation-named profile can be read
 * off an Xbox drawing just as well, since the buttons are the same outputs — so it
 * is remembered in this browser (or the desktop app's own storage) and holds for
 * every profile until changed. PS5 until then.
 */
import { ref } from 'vue'
import type { PadKind } from '@/device/pad'

const KEY = 'qs.controller'

function read(): PadKind {
  try {
    return localStorage.getItem(KEY) === 'xbox' ? 'xbox' : 'ps5'
  } catch {
    return 'ps5' // storage refused (a locked-down browser): the default still works
  }
}

const choice = ref<PadKind>(read())

export function useControllerChoice() {
  function choose(kind: PadKind) {
    choice.value = kind
    try {
      localStorage.setItem(KEY, kind)
    } catch {
      /* not remembered, but still used for this visit */
    }
  }
  return { controller: choice, choose }
}

/** For tests: read the stored choice again, as a fresh page load would. */
export function reloadControllerChoice() {
  choice.value = read()
}
