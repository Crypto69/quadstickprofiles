/**
 * Finding a game list by what someone types: "gta 6", "GTA VI", "grand theft" and
 * "gta6" all find "Grand Theft Auto VI"; "cod" finds "Call of Duty". Every word typed
 * must start one of the game's search keys:
 *
 * - each word of its name ("grand", "theft", "auto", "vi"), accents and case ignored;
 * - a Roman numeral as a number too, and the other way round ("vi" and "6");
 * - the initials of any run of two or more words ("gta", "cod", "tav");
 * - initials followed by the number after them ("gta6", "gtavi").
 *
 * Better matches come first: the whole name, then a name that starts with what was
 * typed, then more words matched whole. Ties keep alphabetical order.
 */

const ROMAN = ['i', 'ii', 'iii', 'iv', 'v', 'vi', 'vii', 'viii', 'ix', 'x', 'xi', 'xii', 'xiii', 'xiv', 'xv']

/** Lower case, no accents, split on anything that is not a letter or a digit. */
export function words(text: string): string[] {
  return text
    .toLocaleLowerCase()
    .normalize('NFKD')
    .replace(/\p{M}/gu, '')
    .split(/[^\p{L}\p{N}]+/u)
    .filter(Boolean)
}

/** The other way to write a number word: "vi" -> "6", "6" -> "vi". */
function numeral(word: string): string | null {
  const r = ROMAN.indexOf(word)
  if (r >= 0) return String(r + 1)
  const n = Number(word)
  return Number.isInteger(n) && n >= 1 && n <= ROMAN.length ? ROMAN[n - 1]! : null
}

/** Everything a typed word may be the start of, for one game's name. */
export function searchKeys(name: string): Set<string> {
  const w = words(name)
  const keys = new Set(w)
  for (const word of w) {
    const other = numeral(word)
    if (other) keys.add(other)
  }
  for (let i = 0; i < w.length; i++) {
    let initials = w[i]![0]!
    for (let j = i + 1; j < w.length; j++) {
      const next = w[j]!
      const num = numeral(next)
      if (num !== null) {
        keys.add(initials + next)
        keys.add(initials + num)
      }
      initials += next[0]!
      keys.add(initials)
    }
  }
  return keys
}

/** How well a name matches the typed text: 0 for not at all, higher for better. */
export function matchScore(name: string, query: string): number {
  const typed = words(query)
  if (!typed.length) return 1
  const keys = [...searchKeys(name)]
  let whole = 0
  for (const t of typed) {
    if (!keys.some((k) => k.startsWith(t))) return 0
    if (keys.includes(t)) whole++
  }
  const n = words(name).join(' ')
  const q = typed.join(' ')
  if (n === q) return 1000
  if (n.startsWith(q)) return 500 + whole
  return 10 + whole
}

/** The names that match, best first. An empty query matches every name, A to Z. */
export function searchGames(names: string[], query: string): string[] {
  return names
    .map((name) => ({ name, score: matchScore(name, query) }))
    .filter((m) => m.score > 0)
    .sort((a, b) => b.score - a.score || a.name.localeCompare(b.name))
    .map((m) => m.name)
}
