"""Every sentence a finding can say, by code, so the app can show it in another language.

A finding's message is a `Msg`: a `str` holding the English sentence exactly as before
(every caller, test and dedupe that reads the text keeps working), which also carries
a stable `code` and the `params` that fill its blanks. The API sends both; the page
looks the code up in its own language file and falls back to the English text.

`MESSAGES` is the one English source. `web/src/i18n/locales/en.json` holds a copy
under "finding" for the page (`scripts/sync_finding_messages.py` writes it), and
`tests/test_messages.py` fails when the two differ.

Rules for a template:
- Blanks are `{name}`, filled with str(value). No format specs: the page fills them too.
- No `|`, `@`, `$` or literal braces in the English: vue-i18n reads them as syntax.
  Put such text in a param instead (`filename_forbidden`'s `{forbidden}`).
- A param may itself be a `Msg` (a sentence part with its own words, translated in
  turn) or a `Joined` list ("a then b"). Keywords, file names, numbers and the text a
  person typed stay plain strings: those are never translated.
- English singular and plural forms are separate codes (`left_out_one`/`_many`).
"""

MESSAGES = {
    # ---- file names (catalog.check_csv_filename)
    "filename_empty": "the filename is empty; it must end in .csv",
    "filename_non_ascii": "'{name}' has non-ASCII characters; the QuadStick reads plain ASCII names",
    "filename_whitespace": "'{name}' contains whitespace; use _ or - between words",
    "filename_forbidden": "'{name}' contains {chars}; a filename may not contain {forbidden} or a comma",
    "filename_dot": "'{name}' starts with a dot; the QuadStick deletes dot-files when it boots",
    "filename_too_long": "'{name}' is {length} characters; the QuadStick stores at most {max} including "
                         ".csv, and a longer name never loads",
    "filename_not_csv": "'{name}' must end in .csv",
    "filename_bad_chars": "'{name}' has characters the QuadStick cannot use; use letters, digits, _ - and .",

    # ---- sentence parts other messages are built from
    "firmware_known": " on firmware {firmware}",
    "firmware_assumed": ", assuming firmware {default} ({firmware} is not a firmware version this app knows)",
    "text_comma": "contains a comma, which the QuadStick reads as the next cell",
    "text_line_break": "contains a line break, which the QuadStick reads as a new line",
    "text_non_ascii": "contains non-ASCII characters; the device file is plain ASCII",
    "row_prefix": "Row {row}: {message}",
    "so_fires_on": "so {output} fires on {inputs} alone",
    "so_never_fires": "so {output} never fires",
    "consequence_pref_value": "a preference row reads its value from column C, so {output} is set to this text",
    "consequence_output": "column A is the output, so the QuadStick skips the whole row",
    "consequence_function": "column B is the output function, so the QuadStick reads the row as normal",
    "consequence_input": "columns C to J are inputs, so the QuadStick skips the cell, {so}",
    "consequence_no_output": "this row has no output, so the QuadStick skips it and the note is lost",
    "consequence_pref_only_c": "a preference row only reads column C, so the note is lost",
    "where_sheet": "Sheet '{sheet}'",
    "where_sheet_a1": "Sheet '{sheet}' cell A1",
    "where_line": "Line {line}",
    "where_block": "The block starting '{text}'",
    "ended_prefs": "the Preferences block",
    "ended_mode": "mode {n}",
    "label_renamed": "'{label}' becomes '{name}'",

    # ---- output functions (catalog.function_errors, parse_function)
    "function_empty": "Function cell is empty",
    "function_unknown": "Unknown output function '{name}'",
    "function_too_many_params": "'{name}' takes at most {max} parameter(s), got {count}",
    "function_params_not_plain": "Parameters for '{name}' must be whole numbers written plainly (no +, no "
                                 "leading zero), got '{shown}' (the firmware reads them with atoi)",
    "function_param_range": "'{name} {shown}': parameter {value} is outside 0–{max} (14-bit field)",
    "function_repeat_zero": "'repeat 0' divides by zero in the firmware; the rate must be 1 or more",
    "function_packed_zero": "'{name} 0 {second}': the firmware reads a packed 0 as no parameters, so the "
                            "second one is lost",

    # ---- a note in a keyword column (catalog.misplaced_comment)
    "comment_in_keyword_column": "Row {row}: column {col} looks like a comment ('{text}'); {consequence}. "
                                 "Columns A to J are read by the QuadStick; move comments to column "
                                 "{comment_col} or later",

    # ---- the profile (validate.validate)
    "filename_bad": "A2 on the first sheet must be a filename ending in .csv: {problem}",
    "filename_lowercased": "The QuadStick lowercases filenames, so the device will call this {name}",
    "filename_reserved": "'{filename}' is reserved by the QuadStick; a broken default.csv can hide the flash drive",
    "no_modes": "No mode sheets found (sheets whose A1 is 'Profile Name')",
    "too_many_modes": "{count} modes; the QuadStick allows at most {max}",
    "name_unsafe": "The profile name '{text}' {problem}",
    "url_unsafe": "The sheet URL '{text}' {problem}",
    "name_comma": "The profile name '{text}' contains a comma; the QuadStick ignores line 1 after its first "
                  "word, but this app will read the name back cut short",
    "url_comma": "The sheet URL '{text}' contains a comma; the QuadStick ignores line 1 after its first "
                 "word, but this app will read the name back cut short",
    "emulation_hides_drive": "enable_DS3_emulation = {value} ({label}) hides the flash drive{firmware}; a "
                             "mistake in this profile needs a hardware reset",
    "emulation_hides_drive_row": "enable_DS3_emulation = {value} ({label}) (row {row}, this mode only) hides "
                                 "the flash drive{firmware}; a mistake in this profile needs a hardware "
                                 "reset",
    "emulation_hides_drive_reserved": "enable_DS3_emulation = {value} ({label}) hides the flash "
                                      "drive{firmware}; a mistake in this profile needs a hardware "
                                      "reset. In {filename} that applies at every boot, so it must be "
                                      "changed before export",
    "emulation_hides_drive_row_reserved": "enable_DS3_emulation = {value} ({label}) (row {row}, this mode only) "
                                          "hides the flash drive{firmware}; a mistake in this profile needs a "
                                          "hardware reset. In {filename} that applies at every "
                                          "boot, so it must be changed before export",
    "channel_unsafe": "C3 '{text}' {problem}",
    "channel_empty": "C3 is empty; expected one of {channels}. Export writes usb",
    "channel_unknown": "C3 is '{channel}'; the QuadStick expects one of {channels}",
    "channel_no_cable": "Not connected by USB (C3 is {channel}), so kb_/mouse_ outputs will not reach the "
                        "cable: rows {rows}",
    "label_unsafe": "The mode label (C1) '{text}' {problem}",
    "mode_too_many_rows": "This mode ({mode}) has {count} rows; the firmware reads at most {max} per mode",
    "keyword_too_long": "'{text}…' is {length} characters; the firmware reads at most {max}",
    "cell_unsafe": "Row {row}: '{text}' {problem}",
    "line_too_long": "Row {row} exports as {length} bytes; the firmware reads at most {max} per line",
    "pref_override": "Row {row} sets {key} = {value} for this mode only. Per-mode preference overrides are "
                     "documented but not yet verified on a device",
    "pref_override_described": "Row {row} sets {key} = {value} for this mode only ({description}). Per-mode "
                               "preference overrides are documented but not yet verified on a device",
    "pref_row_function_ignored": "Row {row}: column B '{function}' does nothing on a preference row; the "
                                 "QuadStick ignores it and reads the value from column C ('{value}')",
    "output_unknown": "Row {row}: unknown output '{output}'; the QuadStick skips the whole row",
    "function_missing": "Row {row} has no function; the QuadStick treats it as normal",
    "function_unknown_row": "Row {row}: unknown output function '{function}'; the QuadStick reads the cell "
                            "as normal",
    "input_unknown": "Row {row}: unknown input '{input}' in column {col}; the QuadStick skips the cell, {so}",
    "input_unknown_is_function": "Row {row}: unknown input '{input}' in column {col}; the QuadStick skips the "
                                 "cell, {so}. '{word}' is an output function: it belongs in column B",
    "input_legacy": "'{input}' is an older input name ({label}); firmware 2373 still accepts it",
    "sequence": "Row {row} is a sequence: {inputs} (performed in that order) → {output}",
    "reset_on_push": "Row {row} binds reset_quadstick to push: the firmware waits 300 ms and, if the push "
                     "switch is still held, drops into the serial bootloader until power-cycled",
    "any_direction_square": "Row {row} uses any_direction while joystick_dead_zone_shape is 0 (square); the "
                            "firmware then reports the stick as always moved, so this row is stuck on",
    "xbox_trigger_axis": "Row {row} presses {output} in emulation mode {mode} ({label}): Xbox triggers are an "
                         "axis there and arrive as 1 of 255, which most games ignore",
    "mapped_twice": "'{input}' → {output} is mapped twice (rows {rows})",
    "action_and_mode_change": "'{input}' triggers {actions} AND {mode_changes}: the game action fires at the "
                              "same moment the mode switches",
    "mode_no_exit": "This mode ({mode}) has no increment_mode / decrement_mode / load_file — you can't leave it",
    "toggle_no_force_off": "{output} is a toggle with no force_off; it only releases when you toggle again or "
                           "change mode",
    "mode_no_stick": "This mode ({mode}) drives no stick or D-pad; the joystick does nothing here",
    "blank_duplicates": "{output} appears {count} times with no input (harmless, but clutter)",
    "card_other_file": "The 'Reference Card' sheet describes {described}, not {filename}; it is "
                       "hand-maintained and out of date",
    "card_missing_modes": "Reference Card lists modes {listed} but the file also has {missing}",

    # ---- preferences (validate.validate_preferences, threshold_findings)
    "threshold_order": "{hi_label} ({hi_key}) is {hi} but must be at least {gap} above {lo_label} ({lo_key}), "
                       "which is {lo}; the QuadStick needs that gap to tell them apart",
    "pref_name_unsafe": "The setting name '{key}' {problem}",
    "pref_unknown": "'{key}' is not a setting this app knows; it is stored and exported as it is",
    "pref_unknown_unsafe": "{key} = '{value}' {problem}",
    "pref_value_unsafe": "{label} ({key}) = '{value}' {problem}",
    "pref_not_per_mode": "{label} ({key}) cannot be set per mode; the device ignores this here",
    "pref_mode_not_integer": "{label} ({key}) must be a whole number in a per-mode row; the device reads it "
                             "with atoi, so '{value}' would become 0",
    "pref_not_integer": "{label} ({key}) must be a whole number, got '{value}'",
    "pref_toggle_range": "{label} ({key}) is {value}; it is either 0 or 1. The QuadStick uses the number as "
                         "written, so check it does what you want",
    "pref_out_of_range": "{label} ({key}) is {value}; the usual range is {min} to {max}. The QuadStick uses "
                         "the number as written, so check it does what you want",
    "pref_choice": "{label} ({key}) is '{value}'; it must be one of {options}",
    "prefs_emulation_hides_drive": "enable_DS3_emulation = {value} ({label}) hides the flash drive{firmware}. "
                                   "Set device-wide in prefs.csv, that applies to every profile at every boot, "
                                   "so a mistake needs a hardware reset; change it before export",

    # ---- reading a file (parser)
    "noncanonical_header": "{where} starts with '{found}' rather than '{kind}'; the QuadStick accepts anything "
                           "starting with '{word}', so it is read as a {kind} block. Export writes the "
                           "canonical '{kind}', so the file changes on re-export",
    "whitespace_removed": "Row {row} column {col} had surrounding whitespace in '{text}'; removed on import "
                          "(the QuadStick would not have matched it)",
    "line_break_in_cell": "Row {row} column {col} contains a line break; the QuadStick reads it as extra "
                          "lines and may stop reading this mode early. Joined into one line on import",
    "legacy_alternate": "Legacy 'Alternate' block in columns K–R is ignored (the QuadStick reads columns K "
                        "onward as comments)",
    "no_output": "Row {row} has no output; the QuadStick skips it",
    "no_output_lost": "Row {row} has no output; the QuadStick skips it (its other cells are lost)",
    "parked_first_one": "Row {row} has no output; the QuadStick skips it (its other cells are lost). The "
                        "official add-on stops reading the sheet at this row; this app keeps the {kept} row "
                        "below it, as the QuadStick itself reads them",
    "parked_first_many": "Row {row} has no output; the QuadStick skips it (its other cells are lost). The "
                         "official add-on stops reading the sheet at this row; this app keeps the {kept} rows "
                         "below it, as the QuadStick itself reads them",
    "pref_row_extra_cell": "Row {row}: column {col} holds '{text}', but a preference row only reads column C; "
                           "the cell is left out on import",
    "input_gap": "Row {row} has an empty input cell before column {col}; the inputs are closed up on import "
                 "(order kept), so the exported row differs from the file",
    "left_out_one": "Row {row} under the empty row {ended} is left out; the QuadStick and the add-on both stop "
                    "reading a mode at an empty row",
    "left_out_many": "Rows {first} to {last} ({count} rows) under the empty row {ended} are left out; the "
                     "QuadStick and the add-on both stop reading a mode at an empty row",
    "sheet_left_out": "Sheet '{sheet}' is left out: cell A1 is '{a1}', and the QuadStick only reads a sheet "
                      "whose A1 is one of {types}",
    "infrared": "{where} is an Infrared block; this tool does not support IR blocks yet, so it cannot store "
                "or export this file without damaging it",
    "not_utf8": "Line {line} is not UTF-8 (byte 0x{byte}); read as Windows-1252. The QuadStick reads ASCII "
                "only, so fix that cell before export",
    "after_end": "Line {line} comes after the empty line that ended {ended}; the QuadStick ignores it",

    # ---- converting, prefs.csv (convert)
    "no_xbox_equivalent": "'{output}' has no Xbox equivalent; row kept but the input will do nothing on Xbox",
    "prefs_file_has_modes": "{count} profile mode(s) found in a preferences file; they are ignored. Is this a "
                            "profile .csv rather than prefs.csv?",
    "prefs_unknown_key": "'{key}' is not a preference this app knows; it is kept as it is",

    # ---- importing (api/app/routers/profiles.py)
    "import_filename_fixed": "A2 is '{was}': {problem}. Saved here as {filename}; change it in the editor if "
                             "you want another name",
    "import_filename_missing": "A2 holds no filename. Saved here as {filename}; change it in the editor if you "
                               "want another name",
    "import_labels_differ": "Each mode is named after its sheet tab, and the export writes that name to the "
                            "QuadStick. The label in cell C1 differed and is not used: {renamed}",

    # ---- game lists (games.parse_game_list)
    "game_no_name": "The file has no game name. Start it with the game's name as a heading, "
                    "like '# Grand Theft Auto VI'",
    "game_no_platform": "Say whose button names the file uses: add a line 'Platform: PlayStation' or "
                        "'Platform: Xbox' under the game's name. It says '{given}'",
    "game_no_modes": "No game modes found. Each one needs a '## ' heading with its name, and under it a "
                     "table with Button, Input and Action columns",
    "game_mode_name_unsafe": "The game mode '{mode}' {problem}. It becomes a QuadStick mode name, so change "
                             "it in the file",
    "game_unknown_button": "Line {line}: '{button}' is not a {platform} button, so that row was left out",
}

# How a Joined list is said in English. The page has its own words for each.
JOINS = {"then": " then ", "semicolon": "; "}


class Joined:
    """A list said as one phrase: 'sip then puff'. Items are strings or Msgs."""
    __slots__ = ("items", "how")

    def __init__(self, items, how):
        if how not in JOINS:
            raise ValueError(f"unknown join {how!r}")
        self.items, self.how = list(items), how

    def __str__(self):
        return JOINS[self.how].join(str(i) for i in self.items)

    def to_json(self):
        return {"join": self.how, "items": [_json(i) for i in self.items]}


class Msg(str):
    """The English sentence for `code`, with the code and params kept beside it."""
    code: str
    params: dict

    def __new__(cls, code, **params):
        text = MESSAGES[code].format(**{k: str(v) for k, v in params.items()})
        self = super().__new__(cls, text)
        self.code, self.params = code, params
        return self

    def __reduce__(self):             # copy/deepcopy/pickle keep the code
        return (_rebuild, (self.code, self.params))

    def to_json(self):
        return {"code": self.code, "params": {k: _json(v) for k, v in self.params.items()}}


def _rebuild(code, params):
    return Msg(code, **params)


def _json(v):
    if isinstance(v, (Msg, Joined)):
        return v.to_json()
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v
    return str(v)


def params_json(message):
    """The params of a finding's message for the API, or None for a plain string."""
    return message.to_json()["params"] if isinstance(message, Msg) else None
