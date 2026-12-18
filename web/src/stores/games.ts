// Game lists: what each controller button does in a game, per game mode. The names
// (GET /api/games) are fetched once and searched here as someone types; a game's
// whole list (GET /api/games/{game}) is fetched when it is picked, and kept. An
// upload or a removal fetches the names again.
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api } from '@/api/client'
import { describe } from '@/api/errors'
import type { Console, GameImportResult, GameList, GameMode, GameSummary } from '@/api/types'
import { searchGames } from '@/lib/gameSearch'

/** A game mode's action for one output: the mode's own, else the game's every-mode one. */
export function gameAction(game: GameList, mode: GameMode | null, output: string): string | null {
  return mode?.actions[output] ?? game.outputs[output] ?? null
}

const keyOf = (name: string) => name.trim().toLocaleLowerCase()

export const useGamesStore = defineStore('games', () => {
  const summaries = ref<GameSummary[]>([])
  /** Whole lists already fetched, by lower-case name. */
  const lists = ref<Record<string, GameList>>({})
  const loaded = ref(false)
  const error = ref<string | null>(null)
  let inflight: Promise<void> | null = null
  const opening = new Map<string, Promise<GameList | null>>()

  async function load(force = false) {
    if (loaded.value && !force) return
    if (inflight && !force) return inflight
    error.value = null
    inflight = (async () => {
      try {
        summaries.value = await api.games()
        loaded.value = true
      } catch (e) {
        error.value = describe(e)
      } finally {
        inflight = null
      }
    })()
    return inflight
  }

  /**
   * A game's name as the list spells it, however it was typed or capitalised. Lists
   * carry their console ("Fortnite (PS5)") and a profile's game may not ("Fortnite"):
   * then the list for the profile's console, else the PS5 one (api/app/bridge.py does
   * the same for the printed card).
   */
  function summary(name: string | null | undefined, console?: Console | null): GameSummary | null {
    if (!name?.trim()) return null
    const tries = [name, `${name} (${console === 'xbox' ? 'Xbox' : 'PS5'})`, `${name} (PS5)`]
    for (const n of tries) {
      const hit = summaries.value.find((g) => keyOf(g.game) === keyOf(n))
      if (hit) return hit
    }
    return null
  }

  /** The whole list for a game, once `open` has fetched it. */
  function find(name: string | null | undefined): GameList | null {
    return name ? (lists.value[keyOf(name)] ?? null) : null
  }

  /** Fetch a game's whole list, once; null when there is no such game. */
  async function open(name: string): Promise<GameList | null> {
    const key = keyOf(name)
    if (lists.value[key]) return lists.value[key]!
    if (!opening.has(key)) {
      opening.set(
        key,
        api
          .game(name)
          .then((g) => (lists.value[key] = g))
          .catch((e) => {
            error.value = describe(e)
            return null
          })
          .finally(() => opening.delete(key)),
      )
    }
    return opening.get(key)!
  }

  /** Upload a Markdown game list; throws the API's error for the page to show. */
  async function importFile(file: File): Promise<GameImportResult> {
    const result = await api.importGame(file)
    lists.value[keyOf(result.game.game)] = result.game // a replaced list, replaced here too
    await load(true)
    return result
  }

  async function remove(game: string) {
    await api.deleteGame(game)
    delete lists.value[keyOf(game)]
    await load(true)
  }

  const names = computed(() => summaries.value.map((g) => g.game))

  /** The names that match what was typed, best first. */
  function search(query: string) {
    return searchGames(names.value, query)
  }

  return { summaries, loaded, error, names, load, summary, find, open, importFile, remove, search }
})
