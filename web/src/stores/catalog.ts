// The catalog is the single source of truth for every keyword the UI may produce,
// and it comes from core/qsprofile/catalog.py via GET /api/catalog. Its keywords
// never change while the app is open; its friendly words (labels, descriptions,
// setting names) come in the page's language, so it is fetched once per language
// and fetched again when the language changes.
import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'
import { api } from '@/api/client'
import { describe } from '@/api/errors'
import { i18n } from '@/i18n'
import type { Catalog, FunctionEntry, InputEntry, OutputEntry } from '@/api/types'

/** One entry in an output picker. */
export interface OutputOption {
  /** The canonical (PlayStation) keyword — what gets stored. */
  name: string
  /** How it reads under the profile's console, e.g. `x` on PlayStation, `A` on Xbox. */
  shown: string
  /** The friendly description ("Cross"), falling back to the keyword. */
  label: string
}

/** One `<optgroup>`: the catalog group and its outputs, in catalog order. */
export interface OutputGroup {
  grp: string
  items: OutputOption[]
}

export const useCatalogStore = defineStore('catalog', () => {
  const catalog = ref<Catalog | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)
  let inflight: Promise<void> | null = null
  /** The newest request; an older one that answers late is dropped. */
  let latest = 0
  /** The language the catalog in hand speaks. */
  let loadedLang: string | null = null

  /**
   * Fetch once per language; concurrent callers share the same request. A reload in
   * another language keeps the catalog in hand on screen until the new words
   * arrive, so `loading` is only true while there is no catalog at all.
   */
  async function load(force = false) {
    const lang = i18n.global.locale.value
    if (catalog.value && !force && loadedLang === lang) return
    if (inflight && !force) return inflight
    const seq = ++latest
    if (!catalog.value) loading.value = true
    error.value = null
    const run = (async () => {
      try {
        const got = await api.catalog(lang)
        if (seq === latest) {
          catalog.value = got
          loadedLang = lang
        }
      } catch (e) {
        if (seq === latest) error.value = describe(e)
        throw e
      } finally {
        if (seq === latest) {
          loading.value = false
          inflight = null
        }
      }
    })()
    inflight = run
    return run
  }

  // A new language: the same catalog, its words said again. Nothing to do before the
  // first load, which asks in whatever language is current by then.
  watch(
    () => i18n.global.locale.value,
    () => {
      if (catalog.value || inflight) load(true).catch(() => {})
    },
  )

  const loaded = computed(() => catalog.value !== null)

  const inputsByName = computed(() => {
    const m = new Map<string, InputEntry>()
    for (const i of catalog.value?.inputs ?? []) m.set(i.name, i)
    return m
  })

  const outputsByName = computed(() => {
    const m = new Map<string, OutputEntry>()
    for (const o of catalog.value?.outputs ?? []) m.set(o.name, o)
    return m
  })

  const functionsByName = computed(() => {
    const m = new Map<string, FunctionEntry>()
    for (const f of catalog.value?.functions ?? []) m.set(f.name, f)
    return m
  })

  /** Inputs the UI should offer, i.e. everything except the older names. */
  const currentInputs = computed(() =>
    (catalog.value?.inputs ?? []).filter((i) => i.kind !== 'legacy'),
  )

  const isLegacyInput = (name: string) => name in (catalog.value?.legacy_inputs ?? {})

  /** What the user should see for an output, under the profile's naming set. */
  function outputLabel(name: string, consoleName: 'playstation' | 'xbox' = 'playstation') {
    const o = outputsByName.value.get(name)
    if (!o) return name
    if (consoleName === 'xbox' && o.xbox_name) return o.xbox_name
    return name
  }

  function outputGlyph(name: string, consoleName: 'playstation' | 'xbox' = 'playstation') {
    const o = outputsByName.value.get(name)
    if (!o) return null
    return (consoleName === 'xbox' ? o.xbox_glyph : o.ps_glyph) ?? null
  }

  /** The friendly label ("Fire", "Left stick up"), falling back to the keyword. */
  const outputDescription = (name: string) => outputsByName.value.get(name)?.label ?? name
  const inputLabel = (name: string) => inputsByName.value.get(name)?.label ?? name

  /**
   * Outputs grouped for a picker, under the profile's naming set. One shape for
   * every dropdown: `name` is the canonical keyword to store, `shown` is how it reads
   * on this console (x / A), `label` is the friendly description ("Cross"). Catalog
   * order is kept within and across groups.
   */
  function outputGroups(consoleName: 'playstation' | 'xbox' = 'playstation'): OutputGroup[] {
    const groups = new Map<string, OutputOption[]>()
    for (const o of catalog.value?.outputs ?? []) {
      const grp = o.grp ?? 'other'
      if (!groups.has(grp)) groups.set(grp, [])
      groups.get(grp)!.push({
        name: o.name,
        shown: outputLabel(o.name, consoleName),
        label: o.label ?? o.name,
      })
    }
    return [...groups.entries()].map(([grp, items]) => ({ grp, items }))
  }

  /**
   * Does this emulation mode hide the flash drive on this firmware?
   *
   * `null` means "cannot tell": the firmware is not one the catalog knows. It used
   * to borrow the default firmware's set, and the editor then said the drive "stays
   * visible … Good" about a build nobody has checked. A view must treat `null` as
   * unknown, never as safe.
   */
  function hidesFlashDrive(
    emulationMode: number | null | undefined,
    firmware: number,
  ): boolean | null {
    if (emulationMode === null || emulationMode === undefined) return false
    const fw = catalog.value?.hidden_drive_modes
    if (!fw) return false
    const modes = fw[String(firmware)]
    if (!modes) return null
    return modes.includes(emulationMode)
  }

  return {
    catalog,
    loading,
    error,
    loaded,
    load,
    inputsByName,
    outputsByName,
    functionsByName,
    currentInputs,
    isLegacyInput,
    outputLabel,
    outputGlyph,
    outputDescription,
    inputLabel,
    outputGroups,
    hidesFlashDrive,
  }
})
