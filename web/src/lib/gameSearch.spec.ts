import { describe, expect, it } from 'vitest'
import { matchScore, searchGames, searchKeys } from './gameSearch'

const NAMES = [
  'Grand Theft Auto VI',
  'Grand Theft Auto VI (Xbox)',
  'Call of Duty',
  'Fortnite',
  'Forza Horizon 5',
  'Pokémon Legends',
]

describe('searching game lists', () => {
  it('finds a game by the ways people say it', () => {
    for (const q of ['gta', 'GTA 6', 'gta vi', 'gta6', 'grand theft', 'theft auto', 'Grand Theft Auto VI']) {
      expect(searchGames(NAMES, q)[0], q).toBe('Grand Theft Auto VI')
    }
    expect(searchGames(NAMES, 'cod')).toEqual(['Call of Duty'])
    expect(searchGames(NAMES, 'call duty')).toEqual(['Call of Duty'])
    expect(searchGames(NAMES, 'forza 5')).toEqual(['Forza Horizon 5'])
    expect(searchGames(NAMES, 'forza v')).toEqual(['Forza Horizon 5'])
    expect(searchGames(NAMES, 'pokemon')).toEqual(['Pokémon Legends']) // accents ignored
  })

  it('lists every match, the closest first', () => {
    expect(searchGames(NAMES, 'gta')).toEqual(['Grand Theft Auto VI', 'Grand Theft Auto VI (Xbox)'])
    expect(searchGames(NAMES, 'gta xbox')).toEqual(['Grand Theft Auto VI (Xbox)'])
    expect(searchGames(NAMES, 'for')).toEqual(['Fortnite', 'Forza Horizon 5'])
  })

  it('matches nothing when one typed word fits no part of the name', () => {
    expect(searchGames(NAMES, 'gta 7')).toEqual([])
    expect(matchScore('Fortnite', 'zelda')).toBe(0)
  })

  it('lists them all, A to Z, before anything is typed', () => {
    expect(searchGames(NAMES, '  ')).toEqual([...NAMES].sort((a, b) => a.localeCompare(b)))
  })

  it('builds initials and numbers as keys', () => {
    const keys = searchKeys('Grand Theft Auto VI')
    for (const k of ['grand', 'gta', 'gtav', 'gtavi', 'gta6', 'vi', '6', 'tav']) expect(keys, k).toContain(k)
  })
})
