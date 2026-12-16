# QuadStick Profile Studio — web

Vue 3 + Vite + TypeScript + Pinia. Served by nginx in production, which also
proxies `/api` to the api container. Fully offline: the Atkinson Hyperlegible
font is bundled from npm, not fetched from a CDN.

## Run locally

```
npm install
npm run dev            # http://localhost:5173, /api proxied to localhost:8000
QS_API_URL=http://localhost:9000 npm run dev     # point at a different API
```

The API must be running (see `../api/README.md`). Everything the app calls lives
under `/api`, so the same build works behind nginx and behind the Vite proxy.

## Checks

```
npm test               # Vitest: stores, the API client, components, Library flows
npm run typecheck      # vue-tsc, strict
npm run build          # type-check then build to dist/
```

## Shape

| path | what |
|---|---|
| `src/api/types.ts` | mirrors `api/app/schemas.py`; outputs are always PlayStation names on the wire |
| `src/api/client.ts` | typed fetch wrapper; `ApiError.isValidationBlock` is the 409 that means "export refused, here are the findings" |
| `src/stores/catalog.ts` | the keyword catalog, fetched once. Also answers `hidesFlashDrive(mode, firmware)` — which modes hide the flash drive depends on the firmware, so it is never hard-coded |
| `src/stores/profiles.ts` | the Library's list and every action; a refused export lands in `blocked`, not `error`, so the UI can say *why* |
| `src/components/ExportChecklist.vue` | the manual last step: copy the file, don't touch `default.csv`, then long hard sip → joystick → lip press |
| `src/views/LibraryView.vue` | Stage 1: list, search, import, export, print, duplicate, convert, delete |
| `src/views/TesterView.vue` | the QuadStick tester: reads the device over WebHID (`src/tester/hid.ts`), decodes the raw report with the spec the API generates alongside `qstest.csv` (`src/tester/decode.ts`), and runs the guided test (`src/tester/guided.ts`, pure, clock injected) |
| `src/views/EditorView.vue` | the profile editor: firmware budget, mode rail, mapping grid, live checks |

## Languages

The app speaks English, Spanish, French, German, Portuguese (Brazil), Japanese,
Simplified Chinese and Korean (vue-i18n 11, Composition API). The language menu in
the header picks one; otherwise the desktop app follows the system, a browser
follows `navigator.languages`, and English is the fallback.

Where the words live:

| words | English source | other languages |
|---|---|---|
| the page's own text | `src/i18n/locales/en/<part>.json` | `src/i18n/locales/<lang>/<part>.json` |
| findings (validation messages) | `core/qsprofile/messages.py`, copied by `scripts/sync_finding_messages.py` into `en/finding.json` | `<lang>/finding.json` |
| API error messages | `api/app/errors.py`, copied by `scripts/sync_error_messages.py` into `en/error.json` | `<lang>/error.json` |
| catalog labels (inputs, outputs, functions, settings) and the printed card | `core/qsprofile/locales/en.json` | `core/qsprofile/locales/<lang>.json`; the API sends them translated (`/api/catalog?lang=`, `card.html?lang=`) |
| desktop app dialogs and messages | `desktop/locales/en.json` | `desktop/locales/<lang>.json`; the page tells the app its language (`set_language`) |

Each JSON file in `src/i18n/locales/<lang>/` holds the messages under the key that is
its file name (`en/library.json` is `library.*`). `en/index.ts` imports the English
files one by one so `t('…')` keys are type-checked.

**Adding or changing English text** means giving every other language its words in the
same commit: `src/i18n/i18n.spec.ts` fails when a language lacks a key English has,
keeps one English dropped, or changes a `{placeholder}`, the number of plural forms
(`one | many`) or the `**bold**` / `` `code` `` marks. When English *wording* changes
without a key change, update the translations too; no test can see that.

Rules the components follow:
- Whole sentences with `{placeholders}`, never fragments glued in code; word order
  differs between languages.
- A sentence with a link, a button or a keyword inside it uses `<i18n-t>` with named
  slots. Prose with bold or code words uses `<RichText>` (`**bold**`, `` `code` ``),
  which never reads text as HTML. No `v-html`.
- Outside components, `i18n.global.t` is called when the text is shown, never at
  module load, so a language change reaches it.
- Never translated: profile keywords (`r2`, `mouse_left`…), file names, and anything
  written to a `.csv` / `.xlsx` or sent to the device. Mode names an app creates stay
  ASCII for the same reason.
- vue-i18n reads `{ } @ $ |` as syntax: keep them out of message text.

**Adding a language:** add it to `LOCALES` in `src/i18n/index.ts`, copy
`src/i18n/locales/es/index.ts` into a new folder, give it every file `en/` has, and add
`core/qsprofile/locales/<lang>.json` and `desktop/locales/<lang>.json`. A script with no
Latin letters needs a system-font fallback in `src/styles/tokens.css` (see `:lang(ja)`)
and in the card's styles. The Mac app declares its languages in `CFBundleLocalizations`
(`desktop/quadstick.spec`).

Translations are drafted by Claude and need a native speaker's read before a release
announces the language. Each language's chosen terms are in
`docs/translation-glossaries/`; a reviewer starts there.

## Design rules these files follow

- **Single-pointer operable.** Nothing requires holding one control while using
  another — no drag-to-reorder, no hover-only menus, no modifier-clicks. Mode
  reordering (Stage 2) uses up/down buttons for this reason.
- **Large targets.** `--target: 44px` is the floor for anything clickable.
- **Keyboard navigable, with a visible focus ring** (`--focus`), and a skip link
  as the first tab stop. Dialogs take focus on open, return it on close, and
  close on Escape — including a dialog that is already open when it mounts.
- **Legibility over flourish.** Base text is 17px, the smallest allowed is 13px,
  and reduced motion is respected.
- **One palette, shared with the print card.** The sip/puff/mode colours are the
  same values `core/qsprofile/render.py` uses, so a mode looks the same on
  screen and on paper. There is deliberately no dark mode yet: it needs its own
  sip/puff pair to stay legible, and a half-working invert is worse than none.
