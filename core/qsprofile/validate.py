"""Validation rules derived from the manual's format constraints, from real
mistakes found in ddfortnite.xlsx, and from the firmware limits observed in
QuadStick Config Manager and the code review. Each finding is
(severity, mode_number|None, row|None, message). Errors block export.

Every message is a messages.Msg: the English text, plus a code and params so the app
can say it in another language. The err/warn/info helpers take the code, so a finding
cannot be added without one."""
import re
from collections import defaultdict
from .catalog import (classify_input, output_label, MODE_CHANGE_OUTPUTS,
                     FUNCTIONS, all_mouthpiece_inputs, LEGACY_INPUTS, PREFERENCES,
                     MAX_MODES, MAX_ROWS_PER_MODE, MAX_KEYWORD_CHARS, MAX_LINE_BYTES,
                     DEFAULT_FIRMWARE, EMULATION_MODES, hidden_drive_modes, firmware_phrase,
                     function_errors, check_csv_filename,
                     unsafe_text, MODE_OVERRIDABLE, looks_like_comment, misplaced_comment)
from .preferences import THRESHOLD_ORDER
from .messages import Msg, Joined

RESERVED = {"default.csv", "prefs.csv"}
CHANNELS = ("usb", "bluetooth", "both", "none")   # what C3 may say (firmware 2373)
CABLE_ONLY = ("kb_", "mouse_")                    # outputs that only exist on the USB cable
COLS = "CDEFGHIJ"
PREF_SCOPES = ("global", "profile", "mode")


def validate(cfg, problems=None, firmware=None):
    """All findings for a Config. `firmware` picks the drive-hiding emulation set
    (catalog.hidden_drive_modes); None means DEFAULT_FIRMWARE."""
    out = list(problems or [])
    err = lambda _mode, _row, _code, /, **p: out.append(("error", _mode, _row, Msg(_code, **p)))
    warn = lambda _mode, _row, _code, /, **p: out.append(("warning", _mode, _row, Msg(_code, **p)))
    info = lambda _mode, _row, _code, /, **p: out.append(("info", _mode, _row, Msg(_code, **p)))
    # positional-only above, so a message may have its own `row` and `mode` params.
    # A message already built (misplaced_comment) goes in as it is.
    warn_msg = lambda mode, row, msg: out.append(("warning", mode, row, msg))
    fw = firmware or DEFAULT_FIRMWARE

    # ---- file level
    bad_name = check_csv_filename(cfg.filename)
    if bad_name:
        err(None, 2, "filename_bad", problem=bad_name)
    else:
        if cfg.filename != cfg.filename.lower():
            info(None, 2, "filename_lowercased", name=cfg.filename.lower())
        if cfg.filename.lower() in RESERVED:
            warn(None, 2, "filename_reserved", filename=cfg.filename)
        # Deliberately nothing here about the name matching the filename. The firmware
        # loads by filename and never reads the name on line 1, so the name is free text
        # for the owner's benefit: "Fortnite - Dad's build" beside ddfortnite.csv is a
        # good label, not a fault. A warning was tried on 2026-09-15 and removed the same
        # day — it fired on four of the six fixtures, which is how you know it was wrong.
    if not cfg.modes:
        err(None, None, "no_modes")
    if len(cfg.modes) > MAX_MODES:
        err(None, None, "too_many_modes", count=len(cfg.modes), max=MAX_MODES)
    # nothing that reaches write_csv may carry a comma, a line break or non-ASCII (D4).
    # Line 1 is special: the firmware only reads its first word, so a comma in the
    # name or URL cannot shift a block, it only truncates the name on re-import.
    for what, value in (("name", cfg.name), ("url", cfg.source_url)):
        text = "" if value is None else str(value)
        problem = unsafe_text(text.replace(",", ""))
        if problem:
            err(None, 1, f"{what}_unsafe", text=text[:30], problem=problem)
        if "," in text:
            warn(None, 1, f"{what}_comma", text=text[:30])

    # ---- the profile's own preference rows (the device applies these, not any app column)
    for f in validate_preferences(cfg.preferences, fw, "profile"):
        out.append(f)

    # ---- emulation mode: the file's own value (Preferences block and per-mode
    # override rows) is what the device applies; there is no other source of truth.
    reserved = (cfg.filename or "").lower() in RESERVED
    hidden = hidden_drive_modes(fw)

    def check_emulation(value, mode, row):
        try:
            n = int(str(value).strip())
        except ValueError:
            return                   # validate_preferences reports the bad value
        if n in hidden:
            code = "emulation_hides_drive" + ("_row" if row is not None else "")
            p = dict(value=n, label=EMULATION_MODES.get(n, ""), firmware=firmware_phrase(fw))
            if row is not None:
                p["row"] = row
            if reserved:
                err(mode, row, code + "_reserved", filename=cfg.filename, **p)
            else:
                warn(mode, row, code, **p)

    if "enable_DS3_emulation" in cfg.preferences:
        check_emulation(cfg.preferences["enable_DS3_emulation"], None, None)
    for mode in cfg.modes:
        for m in mode.mappings:
            if m.kind == "preference" and m.output == "enable_DS3_emulation":
                check_emulation(m.value, mode.number, m.row)

    for mode in cfg.modes:
        n = mode.number
        # C3 is exported verbatim, so it gets the D4 text check like every other cell;
        # a word the firmware does not know is an error, an empty cell exports as usb.
        channel = mode.channel or ""
        problem = unsafe_text(channel)
        if problem:
            err(n, 3, "channel_unsafe", text=channel[:30], problem=problem)
        elif not channel:
            warn(n, 3, "channel_empty", channels=", ".join(CHANNELS))
        elif channel not in CHANNELS:
            err(n, 3, "channel_unknown", channel=channel, channels=", ".join(CHANNELS))
        elif channel in ("bluetooth", "none"):
            cabled = [m for m in mode.mappings if m.kind == "mapping" and m.output.startswith(CABLE_ONLY)]
            if cabled:
                warn(n, cabled[0].row, "channel_no_cable", channel=mode.channel,
                     rows=", ".join(str(m.row) for m in cabled))
        problem = unsafe_text(mode.label)
        if problem:
            err(n, 1, "label_unsafe", text=mode.label[:30], problem=problem)
        # Only a row the firmware accepts takes one of its 128 slots: its loop skips a
        # row whose output matches neither an output nor a preference name before it
        # counts, so a misspelled output costs nothing.
        slots = sum(1 for m in mode.mappings if m.kind == "preference" or output_label(m.output) is not None)
        if slots > MAX_ROWS_PER_MODE:
            err(n, None, "mode_too_many_rows", mode=mode.name, count=slots, max=MAX_ROWS_PER_MODE)
        by_input = defaultdict(list)       # input -> [(output, row)]
        seen_pairs = defaultdict(list)     # (input, output) -> rows that press (not force_off)
        overrides = {}                     # per-mode preference rows: key -> (value, row)
        exits = False
        for m in mode.mappings:
            # firmware limits apply to every keyword and to the exported line
            for kw in [m.output, m.function, *m.inputs]:
                if len(kw) > MAX_KEYWORD_CHARS:
                    err(n, m.row, "keyword_too_long", text=kw[:20], length=len(kw), max=MAX_KEYWORD_CHARS)
            cells = [m.output, m.function, *map(str, m.params), *m.inputs, m.value]
            for cell in cells:
                problem = unsafe_text(cell)
                if problem:
                    err(n, m.row, "cell_unsafe", row=m.row, text=cell[:30], problem=problem)
            line = ",".join([m.output, m.function + " " + " ".join(map(str, m.params)), *m.inputs, m.value]) + ","
            if len(line.encode("ascii", "replace")) > MAX_LINE_BYTES:
                err(n, m.row, "line_too_long", row=m.row, length=len(line), max=MAX_LINE_BYTES)
            if m.kind == "preference":
                pref = PREFERENCES.get(m.output)
                # Information, not a warning: a per-mode preference row is a
                # documented, deliberate feature, and profiles in the wild use it.
                # The "not verified" note is about this app's knowledge, not about
                # the file — flagging it as a problem blamed the owner for ours.
                if looks_like_comment(m.value):
                    warn_msg(n, m.row, misplaced_comment(m.row, "C", m.value,
                                                         Msg("consequence_pref_value", output=m.output)))
                if pref:
                    info(n, m.row, "pref_override_described", row=m.row, key=m.output, value=m.value,
                         description=pref["description"])
                else:
                    info(n, m.row, "pref_override", row=m.row, key=m.output, value=m.value)
                if m.function:
                    info(n, m.row, "pref_row_function_ignored", row=m.row, function=m.function, value=m.value)
                for sev, _, _, msg in validate_preferences({m.output: m.value}, fw, "mode"):
                    out.append((sev, n, m.row, Msg("row_prefix", row=m.row, message=msg)))
                overrides[m.output] = (m.value, m.row)
                continue
            # A word the firmware does not know is skipped by it, not misread, so these
            # three are warnings (decided 2026-11-23): the file still loads and the row
            # just does less than it says. Errors stay for what the device misreads.
            if output_label(m.output) is None:
                if looks_like_comment(m.output):
                    warn_msg(n, m.row, misplaced_comment(m.row, "A", m.output, Msg("consequence_output")))
                else:
                    warn(n, m.row, "output_unknown", row=m.row, output=m.output)
            fcell = " ".join([m.function, *map(str, m.params)])
            if not m.function:
                info(n, m.row, "function_missing", row=m.row)
            elif m.function not in FUNCTIONS and looks_like_comment(fcell):
                warn_msg(n, m.row, misplaced_comment(m.row, "B", fcell, Msg("consequence_function")))
            elif m.function not in FUNCTIONS:
                warn(n, m.row, "function_unknown_row", row=m.row, function=m.function)
            else:
                for e in function_errors(m.function, m.params):
                    err(n, m.row, "row_prefix", row=m.row, message=e)
            # the firmware drops an input cell it does not know and closes the row up,
            # so say what is left of the row, not only which cell is wrong
            left = [i for i in m.inputs if classify_input(i) is not None]
            so = (Msg("so_fires_on", output=m.output, inputs=Joined(left, "then")) if left
                  else Msg("so_never_fires", output=m.output))
            for ix, inp in enumerate(m.inputs):
                c = classify_input(inp)
                if c is None:
                    col = COLS[ix] if ix < len(COLS) else "?"
                    if looks_like_comment(inp):
                        warn_msg(n, m.row, misplaced_comment(m.row, col, inp, Msg("consequence_input", so=so)))
                    else:
                        first = inp.split()[0]
                        if first in FUNCTIONS:
                            warn(n, m.row, "input_unknown_is_function", row=m.row, input=inp, col=col, so=so,
                                 word=first)
                        else:
                            warn(n, m.row, "input_unknown", row=m.row, input=inp, col=col, so=so)
                elif c["kind"] == "legacy":
                    warn(n, m.row, "input_legacy", input=inp, label=LEGACY_INPUTS[inp])
            if m.is_sequence():
                info(n, m.row, "sequence", row=m.row, inputs=Joined(m.inputs, "then"), output=m.output)
            if m.inputs:
                by_input[m.inputs[0]].append((m.output, m.row))
                # A force_off row on a pair that also presses is the press-and-cancel
                # idiom (puff walks while held and releases the sip's auto-walk latch):
                # 1,908 of 2,312 "duplicates" in the community corpus were this. Only
                # rows that press can clash, so only they count towards rule 16.
                if m.function != "force_off":
                    seen_pairs[(m.inputs[0], m.output)].append(m.row)
                if m.output in MODE_CHANGE_OUTPUTS:
                    exits = True
        # override rows that only make sense together (threshold ordering)
        for key, msg in threshold_findings({k: v for k, (v, _) in overrides.items()}):
            err(n, overrides[key][1], "row_prefix", row=overrides[key][1], message=msg)
        # firmware behaviours worth a word (QCM warns on the same three)
        def effective(key, default):
            v = overrides[key][0] if key in overrides else cfg.preferences.get(key, default)
            v = _as_int(v)
            return default if v is None else v
        emulation = effective("enable_DS3_emulation", 0)
        dead_zone_shape = effective("joystick_dead_zone_shape", 1)
        for m in mode.active():
            if m.output == "reset_quadstick" and "push" in m.inputs:
                warn(n, m.row, "reset_on_push", row=m.row)
            if "any_direction" in m.inputs and dead_zone_shape == 0:
                warn(n, m.row, "any_direction_square", row=m.row)
            if m.output in ("left_2", "right_2") and emulation in (2, 3):
                warn(n, m.row, "xbox_trigger_axis", row=m.row, output=m.output, mode=emulation,
                     label=EMULATION_MODES.get(emulation, ""))
        # duplicates and conflicts
        for (inp, o), rows in seen_pairs.items():
            if len(rows) > 1:
                warn(n, rows[1], "mapped_twice", input=inp, output=o, rows=", ".join(map(str, rows)))
        for inp, lst in by_input.items():
            outs = [o for o, _ in lst]
            mode_changes = [o for o in outs if o in MODE_CHANGE_OUTPUTS]
            actions = [o for o in outs if o not in MODE_CHANGE_OUTPUTS]
            if mode_changes and actions:
                r = [row for o, row in lst if o in MODE_CHANGE_OUTPUTS][0]
                # Information, not a warning. One input that does something *and*
                # changes mode is a normal, deliberate design — the owner's own
                # profile uses a chin press to fire an action and hop to the mode
                # that presses it again to come back. The file is worth describing
                # so nobody is surprised by it, but there is nothing here to fix.
                info(n, r, "action_and_mode_change", input=inp, actions=", ".join(actions),
                     mode_changes=", ".join(mode_changes))
        if not exits:
            warn(n, None, "mode_no_exit", mode=mode.name)
        # toggles that never get released elsewhere
        toggled = {m.output for m in mode.active() if m.function == "toggle"}
        forced = {m.output for m in mode.active() if m.function == "force_off"}
        for o in toggled - forced:
            info(n, None, "toggle_no_force_off", output=o)
        # movement coverage
        sticks = [m for m in mode.active() if m.output.startswith(("left_joy", "right_joy", "dpad"))]
        if not sticks:
            info(n, None, "mode_no_stick", mode=mode.name)
        # empty duplicate rows
        blank_dupes = defaultdict(int)
        for m in mode.mappings:
            if not m.inputs and m.kind == "mapping":
                blank_dupes[m.output] += 1
        for o, c in blank_dupes.items():
            if c > 1:
                info(n, None, "blank_duplicates", output=o, count=c)

    # reference card staleness
    if cfg.reference_card:
        text = " ".join(" ".join(r) for r in cfg.reference_card)
        m = re.search(r"\(([\w\-]+\.csv)\)", text)
        if m and m.group(1).lower() != (cfg.filename or "").lower():
            warn(None, None, "card_other_file", described=m.group(1), filename=cfg.filename)
        listed = [c for c in cfg.reference_card[-1] if c and c != "Mode:"] if cfg.reference_card else []
        missing = [md.name for md in cfg.modes if md.name not in listed]
        if listed and missing:
            warn(None, None, "card_missing_modes", listed=listed, missing=missing)

    # collapse repeats of the same informational note across modes
    seen, deduped = set(), []
    for p in out:
        key = (p[0], re_key(p[3]))
        if p[0] == "info" and key in seen:
            continue
        seen.add(key); deduped.append(p)
    out = deduped
    order = {"error": 0, "warning": 1, "info": 2}
    out.sort(key=lambda p: (order[p[0]], p[1] or 0, p[2] or 0))
    return out


def re_key(msg):
    return re.sub(r"^(Mode|Row) \d+[^:]*: ?", "", msg)


# ---------------------------------------------------------------- preferences
def _as_int(value):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def threshold_findings(prefs):
    """[(key_to_blame, message)] for pairs in THRESHOLD_ORDER that are out of order.
    Only pairs present in the same dict are compared; the blamed key is the higher one."""
    out = []
    for lo_key, gap, hi_key, zero_unset in THRESHOLD_ORDER:
        if lo_key not in prefs or hi_key not in prefs:
            continue
        lo, hi = _as_int(prefs[lo_key]), _as_int(prefs[hi_key])
        if lo is None or hi is None:
            continue                      # the type rule reports those
        if zero_unset and (lo == 0 or hi == 0):
            continue
        if lo + gap > hi:
            lo_label, hi_label = PREFERENCES[lo_key]["label"], PREFERENCES[hi_key]["label"]
            out.append((hi_key, Msg("threshold_order", hi_label=hi_label, hi_key=hi_key, hi=hi, gap=gap,
                                    lo_label=lo_label, lo_key=lo_key, lo=lo)))
    return out


def validate_preferences(prefs, firmware=None, scope="profile"):
    """Findings for a {key: value} preference set, stated in device terms.

    scope: "global" (prefs.csv, applies at every boot), "profile" (the Preferences
    block) or "mode" (a per-mode override row, which the firmware reads with atoi).
    Findings carry mode=None, row=None; the caller re-tags them for override rows."""
    if scope not in PREF_SCOPES:
        raise ValueError(f"scope must be one of {PREF_SCOPES}")
    fw = firmware or DEFAULT_FIRMWARE
    out = []
    err = lambda _code, /, **p: out.append(("error", None, None, Msg(_code, **p)))
    warn = lambda _code, /, **p: out.append(("warning", None, None, Msg(_code, **p)))
    info = lambda _code, /, **p: out.append(("info", None, None, Msg(_code, **p)))
    for key, value in prefs.items():
        value = "" if value is None else str(value)
        problem = unsafe_text(key)
        if problem:
            err("pref_name_unsafe", key=key[:30], problem=problem)
            continue
        meta = PREFERENCES.get(key)
        if meta is None:
            info("pref_unknown", key=key)
            problem = unsafe_text(value)
            if problem:
                err("pref_unknown_unsafe", key=key, value=value[:30], problem=problem)
            continue
        label, editor = meta["label"], meta.get("editor")
        problem = unsafe_text(value)
        if problem:
            err("pref_value_unsafe", label=label, key=key, value=value[:30], problem=problem)
            continue
        if scope == "mode":
            if key not in MODE_OVERRIDABLE:
                warn("pref_not_per_mode", label=label, key=key)
            if _as_int(value) is None:
                err("pref_mode_not_integer", label=label, key=key, value=value)
                continue
        if editor in ("integer", "toggle"):
            n = _as_int(value)
            if n is None:
                err("pref_not_integer", label=label, key=key, value=value)
                continue
            # The ranges are the ones QuadStick's own tools offer (QMP's sliders), not a
            # limit the firmware enforces: it reads the number with atoi and uses it.
            # Profiles in the wild carry values outside them (mouse_speed 550), so this
            # is a warning (decided 2026-11-23). The pairs the firmware divides by are
            # THRESHOLD_ORDER below, and those stay errors.
            lo, hi = meta.get("minimum"), meta.get("maximum")
            if editor == "toggle":
                lo, hi = 0, 1
            if (lo is not None and n < lo) or (hi is not None and n > hi):
                if editor == "toggle":
                    warn("pref_toggle_range", label=label, key=key, value=n)
                else:
                    warn("pref_out_of_range", label=label, key=key, value=n, min=lo, max=hi)
        elif editor == "choice":
            options = meta.get("options") or []
            numeric = all(o.lstrip("-").isdigit() for o in options)
            if options and value not in options and (scope != "mode" or numeric):
                err("pref_choice", label=label, key=key, value=value, options=", ".join(options))
    for _, msg in threshold_findings(prefs):
        out.append(("error", None, None, msg))
    if scope == "global":
        n = _as_int(prefs.get("enable_DS3_emulation"))
        if n is not None and n in hidden_drive_modes(fw):
            err("prefs_emulation_hides_drive", value=n, label=EMULATION_MODES.get(n, ""),
                firmware=firmware_phrase(fw))
    return out


def unused_inputs(mode):
    used = {i for m in mode.active() for i in m.inputs}
    pool = list(all_mouthpiece_inputs()) + ["right_sip", "right_puff", "right_sip_soft",
                                            "right_puff_soft", "lip", "lip_soft", "digital_in_1", "digital_in_2"]
    return [i for i in pool if i not in used]


def budget(cfg, firmware=None):
    """Firmware capacity used by this profile, for the editor's budget counters."""
    from .catalog import MAX_PREFERENCE_ROWS, DEFAULT_FIRMWARE
    fw = firmware or DEFAULT_FIRMWARE
    return {
        "modes_used": len(cfg.modes), "modes_max": MAX_MODES,
        "rows_max": MAX_ROWS_PER_MODE,
        "modes": [{"number": m.number, "name": m.name, "rows_used": len(m.mappings),
                   "rows_free": max(0, MAX_ROWS_PER_MODE - len(m.mappings)),
                   "rows_active": len(m.active()), "unused_inputs": unused_inputs(m)} for m in cfg.modes],
        "preference_rows": len(cfg.preferences),
        "preference_rows_max": MAX_PREFERENCE_ROWS.get(fw, MAX_PREFERENCE_ROWS[DEFAULT_FIRMWARE]),
    }
