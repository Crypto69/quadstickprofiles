"""Every sentence an API error can say, by code, so the page can show it in its own language.

The same pattern as a finding's message (core/qsprofile/messages.py): an `Err` is a
`str` holding the English sentence exactly as before, so every client, test and log
that reads `detail` keeps working, and it carries a `code` and the `params` that fill
its blanks. `install_error_handlers` sends both beside `detail`:

    {"detail": "Profile 7 not found", "code": "profile_not_found", "params": {"id": 7}}

A refusal that carries findings keeps its object `detail` ({message, validation}, what
web/src/api/client.ts reads); `code` and `params` then describe `detail.message`.
FastAPI's own 422 (a body or query that fails the schema) keeps pydantic's list as
`detail` and adds `request_invalid_fields` with the field paths: pydantic's sentences
are not translated, the page says a generic sentence in other languages.

`ERRORS` is the one English source. The page holds a copy in
web/src/i18n/locales/en/error.json (`scripts/sync_error_messages.py` writes it), and
tests/test_error_messages.py fails when the two differ.

Template rules are messages.py's: blanks are `{name}` filled with str(value); no `|`,
`@`, `$`, `%` or literal braces. A param may be a finding `Msg` (check_csv_filename,
unsafe_text), an `Err`, or a `Joined` list: each travels as {code, params} or
{join, items}, and the page finds a part's words under "error" or "finding". The two
tables never share a code, so a code says which one it is from. Exception text from a
library (openpyxl, the database) and anything typed stays a plain string.
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from qsprofile import catalog as C
from qsprofile.messages import Msg, params_json

ERRORS = {
    # ---- any request
    "request_invalid_fields": "These fields were not accepted: {fields}",
    "request_invalid": "The request was not accepted",
    # written by the page itself when a response has no JSON body (a proxy, a crash)
    "request_failed": "Request failed ({status})",
    "request_rejected": "Request rejected ({status})",
    "not_found": "Not found",
    "csrf_cross_origin": "Cross-origin request refused",
    "csrf_missing_header": "Missing {header}: {value}",
    "firmware_unknown": "Unknown firmware {firmware}; known: {known}",
    "file_unreadable": "Could not read {file}: {reason}",
    "upload_too_big": "{name} is larger than {kb} KB; a device .csv is a few KB and a Google Sheet "
                      "download a few MB at most",
    "upload_too_big_unnamed": "the upload is larger than {kb} KB; a device .csv is a few KB and a Google "
                              "Sheet download a few MB at most",

    # ---- profiles
    "profile_not_found": "Profile {id} not found",
    "not_a_template": "Profile {id} is not a starter profile",
    "output_not_stored": "Unknown output '{word}'; pick one from the list",
    "function_not_stored": "Unknown output function '{word}'; pick one from the list",
    "input_not_stored": "Unknown input '{word}'; pick one from the list",
    "preference_unknown": "Unknown preference '{key}'",
    "import_wrong_type": "Upload a .xlsx (Google Sheet download) or a device .csv",

    # ---- game lists
    "game_list_wrong_type": "Choose a game list: a Markdown file ending in .md",
    "game_list_invalid": "{file} is not a game list: {problem}",
    "game_not_found": "No game list called '{game}'",
    "game_sample_not_found": "No sample game list called {file}",
    "import_name_unsafe": "name: '{name}' {problem}",
    "csv_filename_refused": "csv_filename: {problem}",
    "import_refused": "Import refused: {why}",
    "import_infrared": "the file contains {count} Infrared block(s), which this tool cannot store; "
                       "importing it would re-export them as profile modes",
    "import_db_rejected": "the database rejected the profile ({reason})",
    "export_refused": "Export refused: fix the validation errors first",
    "convert_refused": "Convert refused: fix the validation errors first",
    "export_filename_path": "filename must be a bare file name, not a path: '{filename}'",
    "export_filename_refused": "filename: {problem}",
    "export_outside": "'{name}' does not resolve to a file inside the exports directory",

    # ---- device settings (prefs.csv)
    "prefs_out_of_range": "Some settings are outside what the QuadStick accepts",
    "prefs_wrong_type": "Upload the prefs.csv from the QuadStick's flash drive",
    "prefs_import_is_profile": "Import refused: that file is a profile, not the device's prefs.csv; "
                               "the stored settings are unchanged",
    "prefs_import_empty": "Import refused: no settings were found in {file}; the stored settings are "
                          "unchanged",
    "prefs_nothing_to_export": "There are no device settings to export yet",
    "prefs_export_refused": "Export refused: fix the settings first",

    # ---- drive backups
    "backup_not_found": "There is no backup {id}",
    "backup_path_outside": "'{path}' is not a path inside the drive",
    "backup_paths_missing": "Each file needs its path on the drive",
    "backup_too_many_files": "That folder has {count} files; a QuadStick drive has far fewer. Pick the "
                             "QuadStick drive itself",
    "backup_path_twice": "'{path}' is in the upload twice",
    "backup_too_big": "Those files add up to more than {mb} MB; a QuadStick drive holds far less. Pick "
                      "the QuadStick drive itself",
    "backup_not_a_drive": "That folder has no .csv profiles at its top level, so it is not the QuadStick "
                          "drive. Nothing was saved",
    "backup_zip_name": "The filename must be letters, digits, '.', '-' or '_' and end in .zip",
}


class Err(Msg):
    """The English sentence for an error `code`, with the code and params beside it."""

    def __new__(cls, code, **params):
        text = ERRORS[code].format(**{k: str(v) for k, v in params.items()})
        self = str.__new__(cls, text)
        self.code, self.params = code, params
        return self

    def __reduce__(self):
        return (_rebuild, (self.code, self.params))


def _rebuild(code, params):
    return Err(code, **params)


def fail(status: int, code: str, **params) -> HTTPException:
    """An HTTPException whose detail is `Err(code, **params)`: `raise fail(404, ...)`."""
    return HTTPException(status, Err(code, **params))


def refuse_with(status: int, code: str, validation, **params) -> HTTPException:
    """A refusal that carries findings: detail is {message, validation}."""
    return HTTPException(status, detail={"message": Err(code, **params), "validation": validation})


def firmware_problem(firmware) -> Err | None:
    """core's check_firmware as a coded error (the same English)."""
    if C.check_firmware(firmware) is None:
        return None
    return Err("firmware_unknown", firmware=firmware, known=", ".join(map(str, C.FIRMWARE_VERSIONS)))


def coded(message) -> dict:
    """{code, params} for a coded sentence, else {}: what goes beside `detail`."""
    if isinstance(message, Msg):
        return {"code": message.code, "params": params_json(message)}
    return {}


def _said(detail) -> dict:
    if isinstance(detail, dict):
        return coded(detail.get("message"))
    return coded(detail)


async def _http_error(request: Request, exc: StarletteHTTPException):
    extra = _said(exc.detail)
    if not extra:
        return await http_exception_handler(request, exc)
    return JSONResponse({"detail": exc.detail, **extra}, status_code=exc.status_code,
                        headers=getattr(exc, "headers", None))


def _field(loc) -> str:
    """Where a pydantic error is, as the page has always shown it: `modes.0.name`."""
    return ".".join(str(x) for x in loc if x != "body")


async def _invalid_request(request: Request, exc: RequestValidationError):
    errors = jsonable_encoder(exc.errors())
    fields = list(dict.fromkeys(f for e in errors if (f := _field(e.get("loc", ())))))
    said = Err("request_invalid_fields", fields=", ".join(fields)) if fields else Err("request_invalid")
    return JSONResponse({"detail": errors, **coded(said)}, status_code=422)


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _invalid_request)
