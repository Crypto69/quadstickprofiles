/**
 * A new profile made from a game list: one QuadStick mode per game mode, named like
 * it, with that game mode's labels and nothing on the mouthpiece yet. Each mode keeps
 * the two side-tube rows every new mode gets (document.addMode): sip for the next
 * mode, puff for the one before, so the modes can be stepped through from the start.
 */
import type { Console, GameActionIn, GameList, ModeIn } from '@/api/types'

/** An Xbox list is always called "<game> (Xbox)" (core/qsprofile/games.py). */
export function consoleForGame(name: string): Console {
  return /\bxbox\b/i.test(name) ? 'xbox' : 'playstation'
}

export function profileFromGame(game: GameList, maxModes: number) {
  const fits = game.modes.slice(0, maxModes)
  const modes: ModeIn[] = fits.map((m) => ({
    name: m.name,
    label: m.name,
    mappings: [
      { output: 'increment_mode', inputs: ['right_sip'] },
      { output: 'decrement_mode', inputs: ['right_puff'] },
    ],
  }))
  const game_actions: GameActionIn[] = Object.entries(game.outputs).map(([output, action]) => ({
    output,
    action,
    mode_name: null,
  }))
  for (const m of fits) {
    for (const [output, action] of Object.entries(m.actions)) {
      game_actions.push({ output, action, mode_name: m.name })
    }
  }
  return {
    game: game.game,
    console: consoleForGame(game.game),
    modes,
    game_actions,
    /** Game modes past the device's limit, left out. */
    left: game.modes.slice(maxModes).map((m) => m.name),
  }
}
