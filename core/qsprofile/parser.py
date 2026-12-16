"""Read a QuadStick profile workbook (.xlsx exported from the Google Sheet)
or a device .csv into the model. Layout, from the manual and ddfortnite.xlsx:

  A1 'Profile Name' | C1 mode label      A2 filename (first sheet)  C2 'Normal'
  A3 header row                          C3 usb|bluetooth
  A4.. output | B function | C..J inputs | K.. comments
  A row with nothing in A..J ends the sheet; a row with only its output cell empty
  is skipped (see parse_mode_rows).
"""
import csv
import io
from openpyxl import load_workbook
from .model import Config, Mode, Mapping
from .messages import Msg
from .catalog import (parse_function, canonical_output, output_label, XBOX_TO_PS, PREFERENCES,
                      KEYWORD_COLUMNS, looks_like_comment, misplaced_comment)

SHEET_TYPES = {"Profile Name", "Preferences", "Infrared"}
HELPER_SHEETS = {"inputs", "outputs", "voice"}   # dropdown-list tabs in the official template;
                                                 # the add-on skips them, so does this parser
KEYWORD_COLS = 10          # A..J are read by the device; K onward are comments

# W6: the firmware dispatches on the block header, and `write_csv` writes `Profile Name`
# for every mode. So parsing an Infrared block as a mode would silently rewrite it into a
# profile block. Refuse instead: the IR layout is undocumented and no fixture covers it,
# and this project adds a fixture before it adds format behaviour.


def sheet_type(a1):
    """Which block a header starts, or None. The firmware dispatches on the *start* of
    the line, case-sensitive: 'Profile', 'Preferences' or 'Infrared'. Returns the
    canonical header text ('Profile Name', ...); callers report a non-canonical one."""
    for t in SHEET_TYPES:
        if a1.startswith(t.split()[0]):
            return t
    return None


def _noncanonical(where, a1, kind):
    return ("info", None, None, Msg("noncanonical_header", where=where, found=a1, kind=kind,
                                    word=kind.split()[0]))


def _cell(v):
    return "" if v is None else str(v).strip()


def _raw(v):
    return "" if v is None else str(v)


def _rows_from_sheet(ws):
    return [[_raw(c) for c in row] for row in ws.iter_rows(values_only=True)]


def hygiene(raw_rows, mode_number, problems):
    """Report what the device would choke on but we repair by stripping: trailing or
    leading whitespace in A..J (the device keeps trailing spaces inside the keyword),
    and newlines inside a cell (the device sees extra lines, and a blank one ends the
    mode early). Returns the stripped rows."""
    clean = []
    for i, row in enumerate(raw_rows):
        for c, v in enumerate(row[:KEYWORD_COLS]):
            if i >= 3 and v and v != v.strip():
                problems.append(("info", mode_number, i + 1,
                                 Msg("whitespace_removed", row=i + 1, col="ABCDEFGHIJ"[c], text=v.strip())))
            if "\n" in v or "\r" in v:
                problems.append(("warning", mode_number, i + 1,
                                 Msg("line_break_in_cell", row=i + 1, col="ABCDEFGHIJ"[c])))
        clean.append([" ".join(v.split()) if ("\n" in v or "\r" in v) else v.strip() for v in row])
    return clean


def detect_console(rows):
    """A3 says 'XBox Outputs' on Xbox sheets; fall back to sniffing the names."""
    a3 = rows[2][0].lower() if len(rows) > 2 and rows[2] else ""
    if "xbox" in a3:
        return "xbox"
    names = {r[0] for r in rows[3:] if r and r[0]}
    return "xbox" if names & (set(XBOX_TO_PS) - {"start"}) else "playstation"


def parse_mode_rows(rows, number, name, problems, console="playstation", source="xlsx"):
    """rows: list of lists of strings (already stripped). Returns Mode.

    `source` decides what a blank output cell means. In a device `.csv` the firmware
    skips a row with an empty first field and only ends the mode at an empty *line*
    (which `parse_csv` has already used to cut the block), so the row is dropped and
    reported.

    An `.xlsx` is read the way the firmware reads the file it becomes (decided
    2026-11-23). A row whose output cell is empty but whose other cells are not is a
    parked row: people empty the output to switch a mapping off. The firmware skips
    such a row and reads on, so this does too. The add-on and QMP converters stop at
    it and drop every row below, so the first one per mode says that this app keeps
    them. A row with nothing in A..J is the empty line that ends a mode on the device
    and in both converters; rows under it are left out, reported once per mode.
    """
    def get(r, c):
        return rows[r][c] if r < len(rows) and c < len(rows[r]) else ""

    def dropped_cells(i, first, consequence, other=None):
        # Cells this parse does not keep. validate() reports notes in the cells the
        # model keeps (A, B, the inputs, a preference value) and goes on reporting them
        # in the editor; these are lost here, so only the import can say so.
        for c in range(first, KEYWORD_COLS):
            v = get(i, c)
            if v and looks_like_comment(v):
                problems.append(("warning", number, i + 1,
                                 misplaced_comment(i + 1, KEYWORD_COLUMNS[c], v, consequence)))
            elif v and other:
                problems.append(("warning", number, i + 1, other(KEYWORD_COLUMNS[c], v)))

    mode = Mode(number=number, name=name, label=get(0, 2), channel=get(2, 2).lower())
    if get(0, 10) and get(2, 10).lower() == "usb":
        problems.append(("info", number, 1, Msg("legacy_alternate")))
    ended_at = None                      # xlsx: the first row with nothing in A..J
    parked = []                          # xlsx: rows above it with an empty output cell
    left_out = []                        # xlsx: rows below it that hold anything
    for i in range(3, len(rows)):
        out = get(i, 0)
        filled = any(get(i, c) for c in range(1, KEYWORD_COLS))
        if ended_at is not None:
            if out or filled:
                left_out.append(i + 1)
            continue
        if not out:
            if source == "csv":
                problems.append(("warning" if filled else "info", number, i + 1,
                                 Msg("no_output_lost" if filled else "no_output", row=i + 1)))
            elif filled:
                parked.append(i + 1)
            else:
                ended_at = i + 1
            if filled:
                dropped_cells(i, 1, Msg("consequence_no_output"))
            continue
        comment = " ".join(get(i, c) for c in range(10, len(rows[i])) if get(i, c))
        output = canonical_output(out, console)
        if output_label(output) is None and out in PREFERENCES:
            # per-mode preference override. The firmware matches column A against its
            # output keywords first, then against its preference names (so digital_out_1..4,
            # which are both, are outputs here, never overrides); on a preference row it
            # ignores column B and reads the value from C. B is kept
            # verbatim in `function` so the file round-trips; validate() warns if it is filled.
            mode.mappings.append(Mapping(row=i + 1, output=out, function=get(i, 1), params=[], inputs=[],
                                         comment=comment, kind="preference", value=get(i, 2)))
            dropped_cells(i, 3, Msg("consequence_pref_only_c"),
                          lambda col, v: Msg("pref_row_extra_cell", row=i + 1, col=col, text=v[:30]))
            continue
        cell = get(i, 1)
        # an empty B cell is kept empty: the device treats it as normal, and the
        # bytes must round-trip. validate() reports it as an info.
        fname, params = parse_function(cell)[:2] if cell else ("", [])
        # An empty cell between two filled ones is closed up: the model stores a plain
        # list, and keeping the hole would break sequence handling and re-export. Order
        # is kept, but the exported row is not the row that was read, so say so.
        cells = [get(i, c) for c in range(2, 10)]
        filled = [c for c, v in enumerate(cells) if v]
        if filled and any(not cells[c] for c in range(filled[-1])):
            problems.append(("info", number, i + 1, Msg("input_gap", row=i + 1, col="CDEFGHIJ"[filled[-1]])))
        inputs = [v for v in cells if v]
        m = Mapping(row=i + 1, output=output, function=fname, params=params, inputs=inputs, comment=comment)
        mode.mappings.append(m)          # a bad function cell is kept as-is; validate() reports it
    for n, row in enumerate(parked):
        kept = sum(1 for m in mode.mappings if m.row > row)
        if n == 0 and kept:
            msg = Msg("parked_first_one" if kept == 1 else "parked_first_many", row=row, kept=kept)
        else:
            msg = Msg("no_output_lost", row=row)
        problems.append(("warning", number, row, msg))
    if left_out:
        if len(left_out) == 1:
            msg = Msg("left_out_one", row=left_out[0], ended=ended_at)
        else:
            msg = Msg("left_out_many", first=left_out[0], last=left_out[-1], count=len(left_out), ended=ended_at)
        problems.append(("warning", number, left_out[0], msg))
    return mode


def parse_xlsx(path):
    """Returns (Config, problems) where problems are (severity, mode, row, text)."""
    wb = load_workbook(path, read_only=True)
    try:
        cfg = Config(name=path.rsplit("/", 1)[-1].rsplit(".", 1)[0].replace("_", " "), filename="")
        problems = []
        mode_no = 0
        for ws in wb.worksheets:
            raw = _rows_from_sheet(ws)
            rows = [[_cell(c) for c in r] for r in raw]
            a1 = rows[0][0] if rows and rows[0] else ""
            if ws.title == "Reference Card":
                cfg.reference_card = rows
                continue
            if ws.title.strip().lower() in HELPER_SHEETS:
                continue
            kind = sheet_type(a1)
            if kind is None:
                # Left out, not a fault in the profile: the firmware only loads a block
                # whose first line starts with one of the three words, so a notes tab
                # never reaches the device by any route.
                problems.append(("warning", None, 1, Msg("sheet_left_out", sheet=ws.title, a1=a1,
                                                         types=", ".join(sorted(SHEET_TYPES)))))
                continue
            if a1 != kind:
                problems.append(_noncanonical(Msg("where_sheet_a1", sheet=ws.title), a1, kind))
            if kind == "Preferences":
                for r in rows[3:]:
                    if r and r[0]:
                        cfg.preferences[r[0]] = r[1] if len(r) > 1 else ""
                continue
            if kind == "Infrared":
                cfg.infrared_blocks += 1
                problems.append(("error", None, 1, Msg("infrared", where=Msg("where_sheet", sheet=ws.title))))
                continue
            mode_no += 1
            rows = hygiene(raw, mode_no, problems)
            if mode_no == 1:
                cfg.filename = rows[1][0] if len(rows) > 1 and rows[1] else ""
                cfg.console = detect_console(rows)
            cfg.modes.append(parse_mode_rows(rows, mode_no, ws.title, problems, cfg.console))
        return cfg, problems
    finally:
        wb.close()                       # read_only keeps the zip open until told


def _read_csv_text(path, problems):
    """Decode a device CSV. The add-on writes ASCII, so UTF-8 (with or without a BOM)
    is what we expect; a file re-saved from Excel or Notepad as "ANSI" is Windows-1252
    and used to raise UnicodeDecodeError before anything could be reported. Read it as
    cp1252 instead and report where, so the owner can fix the cell here — `write_csv`
    is strict ASCII, so the byte could never reach the device anyway."""
    with open(path, "rb") as f:
        data = f.read()
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        line = data.count(b"\n", 0, e.start) + 1
        problems.append(("warning", None, line, Msg("not_utf8", line=line, byte=f"{data[e.start]:02x}")))
        return data.removeprefix(b"\xef\xbb\xbf").decode("cp1252", errors="replace")


def parse_csv(path):
    """Device CSV as written by the QuadStick add-on (verified against files
    copied off the flash drive):

      line 1   QuadStick Configuration,Version 1.4,<sheet url>,<sheet name>
      block    Profile Name,,<label>,   /  <filename or blank>,,Normal,  /
               Output or Function,Function,usb,  /  output,function,input,...
      blocks are separated by one blank line; a Preferences block comes last;
      every data line ends with a trailing comma; CRLF line endings; comments
      and the Reference Card sheet are not exported.
    """
    problems = []
    text = _read_csv_text(path, problems)
    allrows = [[_raw(c) for c in r] for r in csv.reader(io.StringIO(text, newline=""))]
    cfg = Config(name=path.rsplit("/", 1)[-1], filename="")
    first_line = 1                       # file line number of allrows[0], for messages
    if allrows and allrows[0] and allrows[0][0].strip() == "QuadStick Configuration":
        hdr = allrows[0]
        cfg.name = hdr[3].strip() if len(hdr) > 3 else cfg.name
        cfg.source_url = hdr[2].strip() if len(hdr) > 2 else ""
        cfg.format_version = hdr[1].strip() if len(hdr) > 1 else ""
        allrows = allrows[1:]
        first_line = 2
    # Firmware rules: a block starts at a header line; only an *empty line* (csv.reader
    # gives []) ends it. A comma-only row (',,,,' -> ['', '', ...]) is a row like any
    # other, and lines between the empty line and the next header are never read.
    blocks, cur, ended, modes_seen = [], None, None, 0
    for lineno, r in enumerate(allrows, start=first_line):
        if r == []:
            if cur is not None:
                ended = (Msg("ended_prefs") if cur[0][0].strip().startswith("Preferences")
                         else Msg("ended_mode", n=modes_seen))
            cur = None
            continue
        kind = sheet_type(r[0].strip())
        if kind is not None:
            cur = [r]; blocks.append(cur); ended = None
            if kind == "Profile Name":
                modes_seen += 1
            if r[0].strip() != kind:
                problems.append(_noncanonical(Msg("where_line", line=lineno), r[0].strip(), kind))
        elif cur is not None:
            cur.append(r)
        elif ended is not None and any(c.strip() for c in r):
            problems.append(("error", None, None, Msg("after_end", line=lineno, ended=ended)))
    n = 0
    for raw in blocks:
        kind = sheet_type(raw[0][0].strip())
        if kind == "Preferences":
            for r in raw[2:]:
                r = [_cell(c) for c in r]
                if r and r[0] and r[0] != "Preference":
                    cfg.preferences[r[0]] = r[1] if len(r) > 1 else ""
            continue
        if kind == "Infrared":
            cfg.infrared_blocks += 1
            problems.append(("error", None, None,
                             Msg("infrared", where=Msg("where_block", text=raw[0][0].strip()))))
            continue
        n += 1
        b = hygiene(raw, n, problems)
        if n == 1:
            cfg.filename = b[1][0] if len(b) > 1 and b[1] else ""
            cfg.console = detect_console(b)
        label = b[0][2] if len(b[0]) > 2 else ""
        cfg.modes.append(parse_mode_rows(b, n, label or f"Mode {n}", problems, cfg.console, source="csv"))
    return cfg, problems


def load(path):
    return parse_xlsx(path) if path.lower().endswith(".xlsx") else parse_csv(path)
