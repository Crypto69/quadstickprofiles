"""api/app/errors.py: every error the page can show has a code and params beside its
English `detail`, and the page's English copy (web/src/i18n/locales/en/error.json) is
the same as the API's."""
import json
import pathlib
import re

import pytest

from app.csrf import HEADER, REQUESTED_WITH
from app.errors import ERRORS, Err, firmware_problem
from app.settings import settings
from qsprofile import catalog as C
from qsprofile.messages import MESSAGES, Msg

REPO = pathlib.Path(__file__).resolve().parents[2]
EN = json.loads((REPO / "web/src/i18n/locales/en/error.json").read_text(encoding="utf-8"))
PLACEHOLDER = re.compile(r"\{(\w+)\}")
# said by the page itself (web/src/api/client.ts) when a response has no JSON body
PAGE_ONLY = {"request_failed", "request_rejected"}


def test_the_page_has_the_same_english():
    assert EN == ERRORS, "run scripts/sync_error_messages.py"


def test_an_error_code_is_never_a_finding_code():
    # the page looks a nested part up by its code alone, in "error" or "finding"
    assert set(ERRORS) & set(MESSAGES) == set()


@pytest.mark.parametrize("code", sorted(ERRORS))
def test_a_template_is_plain_enough_for_the_page(code):
    t = ERRORS[code]
    assert not set(t) & set("|@$%"), code
    assert PLACEHOLDER.sub("", t).count("{") == 0 and PLACEHOLDER.sub("", t).count("}") == 0, code
    Err(code, **{name: f"<{name}>" for name in PLACEHOLDER.findall(t)})


def test_every_code_is_used_and_every_used_code_exists():
    src = "\n".join(p.read_text(encoding="utf-8") for p in (REPO / "api/app").rglob("*.py")
                    if p.name != "errors.py")
    used = set(re.findall(r'\b(?:fail|refuse_with)\(\s*\d+,\s*"(\w+)"', src))
    used |= set(re.findall(r'\bErr\(\s*"(\w+)"', src))
    used |= set(re.findall(r'stored_or_422\([^)]*"(\w+)"\)', src))
    used |= {"firmware_unknown", "request_invalid_fields", "request_invalid"}    # in errors.py itself
    client_ts = (REPO / "web/src/api/client.ts").read_text(encoding="utf-8")
    assert all(f"'{code}'" in client_ts for code in PAGE_ONLY)
    assert used - set(ERRORS) == set()
    assert set(ERRORS) - used - PAGE_ONLY == set()


def test_the_firmware_error_is_cores_sentence():
    assert firmware_problem(C.DEFAULT_FIRMWARE) is None
    assert firmware_problem(999) == C.check_firmware(999)
    assert firmware_problem(999).params["firmware"] == 999


# ------------------------------------------------------------------ on the wire
def test_a_plain_error_keeps_its_detail_and_adds_the_code(client):
    r = client.get("/profiles/4242")
    assert r.status_code == 404
    assert r.json() == {"detail": "Profile 4242 not found", "code": "profile_not_found",
                        "params": {"id": 4242}}


def test_a_finding_inside_an_error_travels_with_its_own_code(client, tmp_path):
    p = tmp_path / "x.csv"
    p.write_bytes(b"QuadStick Configuration,Version 1.4,,T\r\nProfile Name,,M,\r\nx.csv,,Normal,\r\n"
                  b"Output or Function,Function,usb,\r\ncross,normal,lip,\r\n\r\n")
    with open(p, "rb") as f:
        pid = client.post("/profiles/import", files={"file": ("x.csv", f)}).json()["profile"]["id"]
    r = client.post(f"/profiles/{pid}/duplicate", params={"csv_filename": "has space.csv"})
    assert r.status_code == 422
    body = r.json()
    assert body["detail"] == f"csv_filename: {Msg('filename_whitespace', name='has space.csv')}"
    assert body["code"] == "csv_filename_refused"
    assert body["params"] == {"problem": {"code": "filename_whitespace", "params": {"name": "has space.csv"}}}


def test_a_refusal_with_findings_keeps_its_object_detail(client, tmp_path):
    p = tmp_path / "bad.csv"
    p.write_bytes(b"QuadStick Configuration,Version 1.4,,T\r\nProfile Name,,M,\r\nbad.csv,,Normal,\r\n"
                  b"Output or Function,Function,usb,\r\ncross,repeat 0,lip,\r\n\r\n")
    with open(p, "rb") as f:
        r = client.post("/profiles/import", files={"file": ("bad.csv", f)})
    assert r.status_code == 201, r.text
    r = client.get(f"/profiles/{r.json()['profile']['id']}/export.csv")
    assert r.status_code == 409
    body = r.json()
    assert body["detail"]["message"] == "Export refused: fix the validation errors first"
    assert body["detail"]["validation"]["errors"] >= 1
    assert body["code"] == "export_refused" and body["params"] == {}


def test_an_import_refusal_lists_its_reasons_as_parts(client, tmp_path):
    p = tmp_path / "ir.csv"
    p.write_bytes(b"QuadStick Configuration,Version 1.4,,IR test\r\nProfile Name,,Left joy,\r\n"
                  b"ir.csv,,Normal,\r\nOutput or Function,Function,usb,\r\ncross,normal,lip,\r\n\r\n"
                  b"Infrared,,TV power,\r\nir_code,,0x20DF10EF,\r\n\r\n")
    with open(p, "rb") as f:
        r = client.post("/profiles/import", files={"file": ("ir.csv", f)})
    assert r.status_code == 422
    body = r.json()
    assert body["detail"]["message"].startswith("Import refused: the file contains 1 Infrared block(s)")
    assert body["code"] == "import_refused"
    assert body["params"] == {"why": {"join": "semicolon", "items": [
        {"code": "import_infrared", "params": {"count": 1}}]}}


def test_the_schemas_422_gets_a_generic_code_and_keeps_pydantics_list(client):
    r = client.post("/profiles", json={"name": "x"})
    assert r.status_code == 422
    body = r.json()
    assert isinstance(body["detail"], list) and body["detail"][0]["msg"]
    assert body["code"] == "request_invalid_fields"
    assert "csv_filename" in body["params"]["fields"].split(", ")


def test_an_upload_too_big_is_coded(client, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_bytes", 1024)
    r = client.post("/profiles/import", files={"file": ("big.csv", b"x" * 4096)})
    assert r.status_code == 413
    assert r.json()["code"] == "upload_too_big"
    assert r.json()["params"] == {"name": "big.csv", "kb": 1}


def test_a_firmware_error_is_coded(client):
    r = client.get("/prefs", params={"firmware": 999})
    assert r.status_code == 422
    assert r.json()["detail"] == C.check_firmware(999)
    assert r.json()["code"] == "firmware_unknown"


def test_the_csrf_refusal_is_coded(client):
    r = client.post("/profiles", json={}, headers={HEADER: "nope"})
    assert r.status_code == 403
    assert r.json() == {"detail": f"Missing {HEADER}: {REQUESTED_WITH}", "code": "csrf_missing_header",
                        "params": {"header": HEADER, "value": REQUESTED_WITH}}
