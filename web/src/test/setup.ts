// Vitest runs in jsdom. Nothing here should reach the network: every test that
// touches the API stubs fetch.
import { beforeEach, vi } from 'vitest'
import { config } from '@vue/test-utils'
import { i18n } from '@/i18n'

// Every mounted component gets the translations, in English: the specs read the
// English words, which locales/en/ holds.
config.global.plugins.push(i18n)

beforeEach(() => {
  vi.restoreAllMocks()
  i18n.global.locale.value = 'en'
})

// jsdom has no URL.createObjectURL, which the export path uses.
if (!('createObjectURL' in URL)) {
  Object.defineProperty(URL, 'createObjectURL', { value: vi.fn(() => 'blob:test'), writable: true })
  Object.defineProperty(URL, 'revokeObjectURL', { value: vi.fn(), writable: true })
}
