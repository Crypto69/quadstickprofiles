import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import { useGamesStore } from './games'

describe('finding a game list by name', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('finds "Fortnite (PS5)" for a profile whose game says only "Fortnite"', () => {
    const games = useGamesStore()
    games.summaries = [
      { game: 'Fortnite (PS5)', modes: ['A'] },
      { game: 'Fortnite (Xbox)', modes: ['A'] },
    ]
    expect(games.summary('fortnite (xbox)')?.game).toBe('Fortnite (Xbox)')
    expect(games.summary('Fortnite')?.game).toBe('Fortnite (PS5)')
    expect(games.summary('Fortnite', 'xbox')?.game).toBe('Fortnite (Xbox)')
    expect(games.summary('Tetris')).toBeNull()
  })
})
