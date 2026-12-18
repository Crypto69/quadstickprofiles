# QuadStick profile file formats (verified against real files)

Everything below was checked byte-for-byte against `fixtures/ddfortnite.csv` and
`fixtures/cod.csv` (copied off a QuadStick flash drive) and their Google Sheet
sources `ddfortnite.xlsx` / `Call_of_Duty.xlsx`. `tests/test_roundtrip.py` proves
the parser and writer reproduce them exactly. Do not change `write_csv` without
keeping those tests green.

## The model behind both formats

```
File (one .csv on the QuadStick flash drive; the QuadStick calls it a "configuration"
│    or "profile"; selected by long hard sip on the side tube + joystick + lip press)
└── Mode 1..16   (one Google-Sheet tab each; tab order = mode number;
    │             switched instantly by whatever inputs are bound to
    │             increment_mode / decrement_mode; typically side-tube sip/puff)
    └── Row      Output  |  Output function [params]  |  Input(s)
                 what the console sees   how it behaves          what you do with your mouth/joystick
```

An input can appear on many rows (one sip → several outputs). An output can
appear on many rows (several inputs → one output). A row with a blank input is
unused and harmless.

## Google Sheet layout (.xlsx export of the template)

Mode sheet (A1 `Profile Name`; the firmware only checks that the line **starts
with** `Profile`, case-sensitive — same for `Preferences` and `Infrared` — so the
parser accepts any such A1 with an info, and export writes the canonical text). An
`Infrared` block is recognised but not supported — it is counted, reported as an
error and never parsed as a mode, because `write_csv` writes `Profile Name` for every
mode and would therefore re-export it as a profile block. Its layout is undocumented
here; verifying it needs a real device file with an IR block as a fixture:

| cell | content |
|---|---|
| A1 | `Profile Name` |
| C1 | mode label shown to the user, e.g. `Left joy`, `D-Pad`. The app writes the mode's name here on export (see below) |
| A2 | CSV filename, **first mode sheet only**, e.g. `ddfortnite.csv` |
| C2 | `Normal` |
| A3 | `Output or Function` (PlayStation names) **or** `XBox Outputs` (Xbox names) |
| B3 | `Function` |
| C3 | `usb` or `bluetooth` |
| A4.. | output name |
| B4.. | output function, optionally with numeric params: `repeat 5 2000` |
| C4..J | input(s). C is the input; D–J hold extra inputs for sequences |
| K.. | free-text comments (never reach the device; column K round-trips through `.xlsx`) |

A row with nothing in A–J ends the sheet. A row whose A cell alone is empty (a
mapping somebody switched off by clearing its output) is skipped and the rows below
it are still read — see "What ends a block".

An empty cell between two filled ones in C..J is closed up on import (the model
stores a plain ordered list), so such a row re-exports shifted left. The order is
kept and it is reported as an info; what the firmware makes of a gap is unverified.

Every string cell `write_xlsx` writes is forced to text (`convert._text`). openpyxl
types a value starting with `=` as a formula and `#N/A` as an error value, so a
comment like `=> use for jump` otherwise produced a workbook Excel calls corrupt,
and `=HYPERLINK(...)` would have run when the owner opened it.

Sheet (tab) names are Excel's business, not the device's: `write_xlsx` replaces
`[ ] : * ? / \` with `-`, cuts at 31 characters and appends ` 2`, ` 3`, … to a
duplicate (case-insensitive, and `Preferences` is reserved), so a mode called
`A/B?` still exports. The C1 label, which is what the device shows, is untouched.

**One name per mode (decided 2026-11-19).** A workbook holds two names for a mode: the
tab and the C1 cell. The official add-on writes C1 to the device and ignores the tab,
so a tab copied and renamed (`Right Stick`) keeps exporting the old cell (`Mouse
Mode`). The app shows one name, the tab's, and writes that one to C1 in both the
`.csv` and the `.xlsx` export. An import whose C1 cells differ says so once, as a note.
So a Google-Sheet `.xlsx` whose C1 differs from its tab exports a `.csv` that differs
from the add-on's in the `Profile Name` lines and nowhere else. A blank C1
(`Profile Name,,,`) stays blank. `core/qsprofile` itself still reads and writes C1 as
the file holds it (the `qsprofile` CLI behaves like the add-on); the rule is the API's,
in `api/app/bridge.py` (`device_label`).
Older Xbox templates carry an "Alternate" block in K–R (K1 label, K2 `Alternate`,
K3 `usb`); the device treats it as comments. The parser ignores it and says so.

Other sheets: `Preferences` (A1 `Preferences`, header row 3 `Preference | Value |
Units | Description`, values from row 4; value is in **column B**), and an
optional `Reference Card` sheet (human-only, hand-maintained, never exported —
and in `ddfortnite.xlsx` it is stale, still describing Destiny). The official
template also carries `Inputs`, `Outputs` and `Voice` tabs (the dropdown lists);
the add-on skips them and so does the parser (name match, case-insensitive). Any
other sheet whose A1 is not a known header is an error.

### Per-mode preference override rows

Inside a mode block, a row whose **A** cell is a preference key (one of the 61 in
`core/qsprofile/preferences.py`) is not a mapping. The device reads it as "set this
preference while this mode is active", taking the value from **column C**:

```
sip_puff_threshold,,55,       <- in a mode block: threshold 55 for this mode only
mouse_speed,,120,
```

How the firmware decides what a row is (and the order the parser follows):

1. Column A is matched against the **output keywords** first. A name that is both an
   output and a preference is an output row, never an override; on the device that is
   `digital_out_1..4`. The app's catalog lists them as outputs (`catalog.DIGITAL_OUT`,
   the same name on both consoles), so the parser reads `digital_out_1,,1,` in a mode
   as a mapping whose input `1` is unknown, exactly what the device does with it.
2. Otherwise, if column A is a **preference name**, the row is an override. **Column B
   is ignored** by the firmware on such a row; the value is always column C, read with
   `atoi`, so a word there becomes 0. `mouse_speed,normal,120,` is therefore a valid
   override of 120 on the device. The parser keeps whatever B held (in
   `Mapping.function`) so the file round-trips byte for byte, and the validator warns
   that it does nothing.
3. Anything else is a mapping row (an unknown name is an error).

Precedence is `prefs.csv` (global) < the profile's `Preferences` sheet < a per-mode
override row. The form comes from QCM's `docs/FORMAT.md` and the firmware source; it is
**not yet verified on one of the owner's devices**, so the parser keeps such a row
(`Mapping.kind == "preference"`, value in `Mapping.value`), `write_csv` / `write_xlsx`
emit it back unchanged, the validator warns on every one, and the editor shows them
read-only. `fixtures/synthetic_pref_override.csv` is the hand-built example.

## Device CSV (what the add-on's "Save as CSV" / QMP writes)

ASCII, **CRLF** line endings, every data line ends with a **trailing comma**.
`write_csv` encodes strict ASCII and refuses anything else. On import a UTF-8 BOM is
accepted and stripped; a file re-saved as "ANSI" is read as Windows-1252 with a
warning naming the line and the byte, rather than raising before anything can be said.

```
QuadStick Configuration,Version 1.4,<google sheet url or blank>,<sheet title>
Profile Name,,Left joy,
ddfortnite.csv,,Normal,            <- filename only in the first block; later blocks: ,,Normal,
Output or Function,Function,usb,
increment_mode,normal,right_sip,
dpad_N,normal,                     <- unused row: output,function, and nothing else
...
                                   <- one empty line between blocks
Profile Name,,Left joy,
,,Normal,
...
Preferences,
,,,,
Preference,Value,Units,Description,
digital_out_1,1,on/off,Initial output state for relay 1,
digital_out_2,1,on/off,Initial output state for relay 2,
                                   <- file ends with an empty line
```

Not exported: comments (K+), the Reference Card sheet, blank padding rows.

### What ends a block (firmware rule, differs from the sheet)

The firmware ends a mode only at an **empty line** (first byte CR or LF). A
comma-only line (`,,,,`) or a data line with an empty first field is **skipped**,
not a terminator, and any line between the empty line and the next `Profile` /
`Preferences` / `Infrared` header is never read. `parse_csv` follows that: a
skipped row is dropped with an info (a warning if its other cells were filled,
since they are lost), and a line after the empty line is an **error** ("Line N
comes after the empty line that ended mode M; the QuadStick ignores it"). 

An `.xlsx` is read the way the firmware would read the file it becomes (decided
2026-11-23; it kept the add-on's rule until then). The add-on and QMP both `break` at
the first row with an empty output cell and drop every row under it. The firmware is
softer: it skips a row with an empty first field and stops only at an empty line. So:

- a row with an empty A but something in B–J is a **parked row**. It is skipped with
  a warning, and the rows under it are kept. The first such warning in a mode says
  that the official add-on would have stopped there;
- a row with nothing in A–J is the empty line. It ends the mode, and rows under it
  are left out with one warning naming them.

This is the one place an imported Google Sheet can export more rows than the add-on
would have. `fixtures/synthetic_parked_rows.xlsx` pins both cases. The three real
workbooks have neither, so their bytes are unchanged.
Reserved filenames: `default.csv` (always file #1; a broken one can hide the
flash drive until a hardware reset) and `prefs.csv` (global preferences).

## `prefs.csv` (global preferences, what QMP writes)

The firmware's `Load_Preferences_File` reads the file only when **line 1 starts with
`QuadStick`**; it then skips the next three lines and reads `name,value` rows until
the end. A file that starts with a bare `Preferences,` block (the form a profile
carries, and what `write_prefs_csv` used to write) is ignored and the device boots
its built-in defaults. `write_prefs_csv` writes exactly the QMP layout:

```
QuadStick Configuration,Version 1.1     <- no trailing comma on this line
Preferences,,,,
prefs.csv,,,,
Preference,Value,Units,Description,
volume,40,,,
sip_puff_threshold,55,,,
                                        <- file ends with an empty line
```

`read_prefs_csv` accepts both layouts (it is `parse_csv` plus a check that no mode
blocks are present). **Not yet verified against a `prefs.csv` copied off a real
device.**

## Naming sets

PlayStation and Xbox names are two labels for the same 13 gamepad functions; the
device just reads a different header. `catalog.XBOX_TO_PS` is the complete table.
Internally everything is stored under the PlayStation name (canonical). The PS
`touch` (touchpad) output has no Xbox equivalent. A "PC" profile is just a
gamepad-named profile run in emulation mode 0/2/3; true keyboard/mouse profiles
use `kb_*` / `mouse_*` outputs and cannot be auto-converted from buttons without
a per-game keybinding table (a later feature).

## Game lists (`.md`, what each button does in a game)

Not a device format: nothing here is written to the QuadStick. A game list says what
each controller button does in one game, per game mode ("On foot", "Vehicle"…). The
controller tab writes it beside each button, and can make one QuadStick mode per game
mode. Read by `core/qsprofile/games.py` (`parse_game_list`); bundled ones live in
`games/` (one file per game and console, `games/README.md` for contributors) and are
seeded at start; people upload their own from the controller
tab (`POST /api/games/import`). Uploading a list for a game that already has one
replaces it.

    # Grand Theft Auto VI
    Platform: PlayStation

    ## On foot
    | Button     | Input        | Action         |
    |------------|--------------|----------------|
    | Left Stick | Move         | Move           |
    | L1         | Press        | Holster weapon |
    | L1         | Hold         | Weapon wheel   |
    | L3         | Double press | Sprint         |

- The first `#` heading is the game's name. Nothing else is needed at the top; any
  other text (a source, notes) is passed over.
- `Platform:` says whose button names the tables use: anything with PlayStation, PS,
  PS5, DualSense, or Xbox. It matters because Xbox X is PlayStation Square. Without
  that line, a title ending in the console says it: `# Valorant: PlayStation 5
  Controller Commands` is Valorant on PlayStation.
- Every list is named with its console: "<game> (PS5)" or "<game> (Xbox)" ("(PS4)" when
  the platform says PS4), so the two consoles' lists of one game sit side by side and an
  upload replaces only its own. A profile whose game field says only "Fortnite" finds
  "Fortnite (PS5)" (or the Xbox one, for an Xbox profile). Lists stored under the bare
  name before 2026-12-18 are moved to the new name at start-up, unless they were uploaded.
- Each `##` heading is a game mode. A leading number and a trailing "controls" are
  dropped ("1. On-foot controls" → "On-foot"). The name becomes a QuadStick mode name
  (C1), so it must be plain ASCII with no comma (`catalog.unsafe_text`).
- Under it, a table with `Button` and `Action` columns (`Input` optional). These
  header words, and `Platform:`, stay in English in every language.
- Button names: PlayStation (Cross / X, Circle, Square, Triangle, L1–R3, Touchpad,
  Options, Create, PS) or Xbox (A, B, X, Y, LB, RB, LT, RT, View, Menu, Share, Xbox),
  plus on both: D-Pad Up/Down/Left/Right, Left/Right Stick, "Left Stick Up" for one
  direction. Brackets are ignored ("Cross (X)"). A stick row whose Input says
  press / click / tap / hold / double is the stick click (L3 / R3, LS / RS); any other
  stick row is the stick moved, all four directions. A name not known is left out and
  reported with its line number; the rest of the file still imports.
- A Button cell may say more than the button: `L1 / R1` and `L1 or R1` put the action on
  both; `Hold L1` and `R2 while aiming` add "hold" / "while aiming" to the label;
  `A Button`, `↑ ← ↓ →` (the D-pad) and brackets in brackets are read. Combos
  (`L1 + R1`) and sentences are left out and reported. Curly quotes and dashes in a
  mode name become plain ones, and AI citation marks (`【35†#】`) are dropped.
- Rows for the same button fold into one label: Input "Press", "Move", "Tap" or blank
  is the plain action; any other Input is added in brackets, e.g.
  `Holster weapon (hold: Weapon wheel)`, `Run (double press: Sprint)`, `Pedal (hold)`.
- Stored as shared `game_actions` rows (no profile) under canonical PlayStation
  outputs, `mode_name` = the game mode. The older `actions_*.json` files are listed
  beside them; their `outputs` hold in every mode.
- The controller tab finds a list by name as it is typed (`web/src/lib/gameSearch.ts`):
  "gta 6", "GTA VI" and "gta6" all find Grand Theft Auto VI, "cod" finds Call of Duty.
  So name a game in full, the way its box says it; the console is added in brackets,
  e.g. "Grand Theft Auto VI (PS5)" and "Grand Theft Auto VI (Xbox)".
- Every bundled list can be downloaded as it is, as a sample to start from: the New
  profile window's help (`GET /api/games/samples`, then `/api/games/samples/<file>`).
