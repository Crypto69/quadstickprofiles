"""Workbook-level parsing rules, checked with small openpyxl workbooks rather than
the fixtures (which are all clean copies of the template)."""
import pytest
from openpyxl import Workbook
from qsprofile import load


def _mode_sheet(ws, title, label, rows):
    ws.title = title
    ws["A1"], ws["C1"] = "Profile Name", label
    ws["A2"], ws["C2"] = "small.csv", "Normal"
    ws["A3"], ws["B3"], ws["C3"] = "Output or Function", "Function", "usb"
    for r in rows:
        ws.append(r)


def _workbook(tmp_path, extra_titles=()):
    wb = Workbook()
    _mode_sheet(wb.active, "Left joy", "Left joy", [["increment_mode", "normal", "right_sip"]])
    for t in extra_titles:
        ws = wb.create_sheet(t)
        ws["A1"], ws["A2"] = "Input keyword", "mp_left_sip"      # a dropdown-list tab
    p = tmp_path / "small.xlsx"
    wb.save(p)
    return p


# ---------------------------------------------------------------- helper tabs
def test_template_helper_tabs_are_skipped_not_errors(tmp_path):
    """A fresh copy of the official template carries Inputs / Outputs / Voice tabs
    holding the dropdown lists. The add-on skips them; an A1 error here would block
    export of every profile started from the template."""
    p = _workbook(tmp_path, ["Inputs", "Outputs", "Voice"])
    cfg, problems = load(str(p))
    assert [m.name for m in cfg.modes] == ["Left joy"]
    assert not [x for x in problems if x[0] == "error"], problems


def test_any_other_unknown_tab_is_left_out_and_named(tmp_path):
    """A notes tab never reaches the device by any route, so it is not a fault in the
    profile: it is left out and the import says which tab and why."""
    p = _workbook(tmp_path, ["Inputs", "Scratch"])
    cfg, problems = load(str(p))
    assert [m.name for m in cfg.modes] == ["Left joy"]
    assert not [x for x in problems if x[0] == "error"]
    said = [x for x in problems if x[0] == "warning"]
    assert len(said) == 1 and "'Scratch' is left out" in said[0][3] and "A1" in said[0][3]


# ---------------------------------------------------------------- A1 matching
def test_a1_only_has_to_start_with_profile(tmp_path):
    """The firmware dispatches on the start of the line, so `Profile` alone is a mode
    sheet. Say so, and say that re-export writes the canonical `Profile Name`."""
    wb = Workbook()
    _mode_sheet(wb.active, "Left joy", "Left joy", [["increment_mode", "normal", "right_sip"]])
    wb.active["A1"] = "Profile"
    ws = wb.create_sheet("Prefs")
    ws["A1"] = "Preferences of mine"
    ws["A4"], ws["B4"] = "volume", "40"                  # values start at row 4
    p = tmp_path / "prefix.xlsx"
    wb.save(p)
    cfg, problems = load(str(p))
    assert [m.name for m in cfg.modes] == ["Left joy"]
    assert cfg.preferences == {"volume": "40"}
    assert not [x for x in problems if x[0] == "error"], problems
    infos = [x[3] for x in problems if x[0] == "info" and "re-export" in x[3]]
    assert len(infos) == 2
    assert any("'Profile'" in m and "'Profile Name'" in m for m in infos)


@pytest.mark.parametrize("a1", ["profile name", "PROFILE", "Preference", "Infra"])
def test_case_and_shorter_prefixes_are_not_read_as_sheets(tmp_path, a1):
    """The firmware's match is case-sensitive and needs the whole first word, so such
    a tab is left out like any other the device would not read. Here it was the only
    mode, and a profile with no mode is still an error."""
    from qsprofile import validate
    wb = Workbook()
    _mode_sheet(wb.active, "Left joy", "Left joy", [["increment_mode", "normal", "right_sip"]])
    wb.active["A1"] = a1
    p = tmp_path / "bad.xlsx"
    wb.save(p)
    cfg, problems = load(str(p))
    assert not cfg.modes
    assert [x for x in problems if x[0] == "warning" and "is left out" in x[3] and "A1" in x[3]]
    assert [x for x in validate(cfg, problems) if x[0] == "error" and "No mode sheets" in x[3]]


# ---------------------------------------------------------------- file handle
def _counting_loader(monkeypatch, closed):
    import qsprofile.parser as parser
    real = parser.load_workbook

    def fake(path, **kw):
        wb = real(path, **kw)
        orig = wb.close

        def close():
            closed.append(True)
            orig()
        wb.close = close
        return wb
    monkeypatch.setattr(parser, "load_workbook", fake)


def test_workbook_is_closed_after_parsing(tmp_path, monkeypatch):
    """read_only workbooks hold the zip open until close(); the API parses uploads
    into temp files it then deletes, so a leaked handle is a real leak."""
    closed = []
    _counting_loader(monkeypatch, closed)
    load(str(_workbook(tmp_path)))
    assert closed == [True]


def test_workbook_is_closed_even_when_parsing_fails(tmp_path, monkeypatch):
    import qsprofile.parser as parser
    closed = []
    _counting_loader(monkeypatch, closed)
    monkeypatch.setattr(parser, "hygiene", lambda *a: (_ for _ in ()).throw(RuntimeError("boom")))
    with pytest.raises(RuntimeError):
        load(str(_workbook(tmp_path)))
    assert closed == [True]


def test_gap_between_input_cells_is_closed_up_and_reported(tmp_path):
    """N9, the workbook mirror of the CSV case: a hole between two filled input
    cells is closed up on import, and reported because the row will re-export
    shifted left."""
    wb = Workbook()
    _mode_sheet(wb.active, "Left joy", "Left joy",
                [["increment_mode", "normal", "right_sip"],
                 ["cross", "normal", "lip", None, "right_sip"]])
    p = tmp_path / "gap.xlsx"
    wb.save(p)
    cfg, problems = load(str(p))
    assert cfg.modes[0].mappings[1].inputs == ["lip", "right_sip"]
    gaps = [x for x in problems if "empty input cell" in x[3]]
    assert len(gaps) == 1, problems
    assert gaps[0][0] == "info" and (gaps[0][1], gaps[0][2]) == (1, 5)
    assert "column E" in gaps[0][3]


# ------------------------------------------------------------------- W6: Infrared
def test_an_infrared_sheet_is_refused_not_parsed_as_a_mode(tmp_path):
    """Same rule as the CSV path: an IR sheet would be re-exported as `Profile Name`,
    the header the firmware dispatches on, so refuse the file instead of storing it."""
    wb = Workbook()
    _mode_sheet(wb.active, "Left joy", "Left joy", [["increment_mode", "normal", "right_sip"]])
    ws = wb.create_sheet("TV")
    ws["A1"], ws["C1"] = "Infrared", "TV power"
    ws["A4"] = "ir_code"
    p = tmp_path / "ir.xlsx"
    wb.save(p)

    cfg, problems = load(str(p))
    assert cfg.infrared_blocks == 1
    assert len(cfg.modes) == 1
    ir = [x for x in problems if "Infrared" in x[3]]
    assert len(ir) == 1 and ir[0][0] == "error", problems
    assert "TV" in ir[0][3]


def test_a_workbook_with_no_infrared_sheet_counts_none(tmp_path):
    cfg, problems = load(str(_workbook(tmp_path)))
    assert cfg.infrared_blocks == 0
    assert not [x for x in problems if "Infrared" in x[3]], problems


# ------------------------------------------------------- notes in A..J
def _one_mode(tmp_path, rows):
    wb = Workbook()
    _mode_sheet(wb.active, "Mode", "Mode", [["increment_mode", "normal", "right_sip"], *rows])
    p = tmp_path / "notes.xlsx"
    wb.save(p)
    return load(str(p))


def test_a_note_in_a_row_with_no_output_is_called_a_comment_on_import(tmp_path):
    """Columns A to J are the QuadStick's, K onward are comments. A row with no output
    is skipped by the device and not kept, so only the import can name the note."""
    cfg, problems = _one_mode(tmp_path, [["", "", "", "jump with this one"],              # row 5
                                         ["x", "normal", "lip", "", "", "", "", "", "", "", "fine here"]])
    said = [(x[2], x[3]) for x in problems if x[0] == "warning"]
    assert (5, "Row 5: column D looks like a comment ('jump with this one'); this row has no output, so "
               "the QuadStick skips it and the note is lost. Columns A to J are read by the QuadStick; "
               "move comments to column K or later") in said
    assert cfg.modes[0].mappings[-1].comment == "fine here"
    assert not [m for r, m in said if r == 6], said                    # column K is the right place


def test_cells_after_c_on_a_preference_row_are_reported_not_dropped_silently(tmp_path):
    """A preference row is key, (B), value in C. D to J are not kept, so say so;
    a note there gets the comment wording."""
    cfg, problems = _one_mode(tmp_path, [["mouse_speed", "", "40", "faster aim", "", "x"]])
    said = [x[3] for x in problems if x[0] == "warning" and x[2] == 5]
    assert any(m.startswith("Row 5: column D looks like a comment ('faster aim'); a preference row "
                            "only reads column C") for m in said), said
    assert ("Row 5: column F holds 'x', but a preference row only reads column C; "
            "the cell is left out on import") in said
    assert cfg.modes[0].mappings[-1].value == "40"


def test_a_note_among_the_inputs_is_said_once_on_import(tmp_path):
    """Notes in cells the profile keeps are validate()'s to report (they stay in the
    editor until fixed); the parser does not say them a second time."""
    from qsprofile import validate
    cfg, problems = _one_mode(tmp_path, [["x", "normal", "lip", "my jump button"]])
    assert not [x for x in problems if "looks like a comment" in x[3]]
    said = [x[3] for x in validate(cfg, problems) if "looks like a comment" in x[3]]
    assert len(said) == 1 and said[0].startswith("Row 5: column D looks like a comment ('my jump button')")
