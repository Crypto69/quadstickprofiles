/**
 * One language: every JSON file in this folder, each under its file name. The
 * app loads this file on first use, so each language is one chunk of the app
 * (offline: nothing is fetched from a server).
 */
const files = import.meta.glob<Record<string, unknown>>('./*.json', { eager: true, import: 'default' })

export default Object.fromEntries(
  Object.entries(files).map(([path, messages]) => [path.slice(2, -'.json'.length), messages]),
)
