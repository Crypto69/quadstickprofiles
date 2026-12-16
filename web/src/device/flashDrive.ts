import { i18n } from '@/i18n'

// The one sentence for "the catalog does not know this firmware". The library card
// and the editor's settings pane both need it, and they must say the same thing:
// not "hides the drive", not "safe", but that nobody can tell.

/**
 * What to show when `catalog.hidesFlashDrive()` answers `null`. Names the firmware
 * and the emulation mode, because the reader may be looking at a card that shows
 * neither elsewhere.
 */
export function unknownFirmwareWarning(firmware: number, emulationMode: string | number): string {
  return i18n.global.t('device.unknownFirmware', { firmware, mode: emulationMode })
}
