# Translation glossaries

One file per language: the words each translation settled on for the QuadStick's
parts and the app's ideas (sip, puff, soft and hard, the Lip Button, the side tube,
mode, profile, row, output / function / input, the LEDs, the flash drive…), the
register (formal or informal "you"), and the punctuation rules.

| file | language |
|---|---|
| [es.md](es.md) | Español |
| [fr.md](fr.md) | Français |
| [de.md](de.md) | Deutsch |
| [pt-BR.md](pt-BR.md) | Português (Brasil) |
| [ja.md](ja.md) | 日本語 |
| [zh-CN.md](zh-CN.md) | 简体中文 |
| [ko.md](ko.md) | 한국어 |

The translations were drafted by Claude and have not yet been read by a native
speaker. **If you review a language, start here**: a term changed in the glossary
has to change in every file that uses it. Where a file has a "final review" section,
it overrides the earlier entries.

The words themselves live in:

- `web/src/i18n/locales/<lang>/` — the app's screens, warnings and errors
- `core/qsprofile/locales/<lang>.json` — catalog labels and the printed sheets
- `desktop/locales/<lang>.json` — the desktop app's own dialogs and menus

How to add text or a language: `web/README.md`, "Languages".
