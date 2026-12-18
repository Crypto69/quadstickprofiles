import { describe, expect, it } from 'vitest'
import { consoleForGame, profileFromGame } from './gameProfile'
import type { GameList } from '@/api/types'

const GAME: GameList = {
  game: 'Racer (Xbox)',
  outputs: { start: 'Pause' },
  modes: [
    { name: 'Drive', actions: { right_2: 'Gas' } },
    { name: 'Walk', actions: { x: 'Jump' } },
    { name: 'Swim', actions: { x: 'Surface' } },
  ],
}

describe('a profile made from a game list', () => {
  it('has a mode per game mode, with its labels, the side tube and nothing else', () => {
    const p = profileFromGame(GAME, 16)
    expect(p.modes.map((m) => m.name)).toEqual(['Drive', 'Walk', 'Swim'])
    for (const m of p.modes) {
      expect(m.mappings).toEqual([
        { output: 'increment_mode', inputs: ['right_sip'] },
        { output: 'decrement_mode', inputs: ['right_puff'] },
      ])
    }
    expect(p.game_actions).toContainEqual({ output: 'start', action: 'Pause', mode_name: null })
    expect(p.game_actions).toContainEqual({ output: 'x', action: 'Surface', mode_name: 'Swim' })
    expect(p.console).toBe('xbox')
    expect(p.left).toEqual([])
  })

  it('stops at the mode limit and says what it left out', () => {
    const p = profileFromGame(GAME, 2)
    expect(p.modes.map((m) => m.name)).toEqual(['Drive', 'Walk'])
    expect(p.left).toEqual(['Swim'])
    expect(p.game_actions.some((g) => g.mode_name === 'Swim')).toBe(false)
  })

  it('reads the console off the name', () => {
    expect(consoleForGame('Grand Theft Auto VI')).toBe('playstation')
    expect(consoleForGame('Grand Theft Auto VI (Xbox)')).toBe('xbox')
  })
})
