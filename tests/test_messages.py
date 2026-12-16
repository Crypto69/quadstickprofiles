"""core/qsprofile/messages.py: every finding has a code, and the page's English copy
(web/src/i18n/locales/en/finding.json) is the same as core's."""
import copy
import json
import re
from pathlib import Path

import pytest

from qsprofile.messages import JOINS, MESSAGES, Joined, Msg, params_json

ROOT = Path(__file__).resolve().parents[1]
EN = {name: json.loads((ROOT / f"web/src/i18n/locales/en/{name}.json").read_text(encoding="utf-8"))
      for name in ("finding", "findingJoin")}
PLACEHOLDER = re.compile(r"\{(\w+)\}")
# codes built from parts or picked in an expression, so the scan below cannot see them
COMPOSED = {"name_unsafe", "url_unsafe", "name_comma", "url_comma", "emulation_hides_drive",
            "emulation_hides_drive_row", "emulation_hides_drive_reserved",
            "emulation_hides_drive_row_reserved", "parked_first_one", "parked_first_many", "no_output"}


def test_the_page_has_the_same_english():
    assert EN["finding"] == MESSAGES, "run scripts/sync_finding_messages.py"
    assert EN["findingJoin"] == JOINS


@pytest.mark.parametrize("code", sorted(MESSAGES))
def test_a_template_is_plain_enough_for_the_page(code):
    t = MESSAGES[code]
    # vue-i18n reads these as syntax: a literal one would vanish or break the message
    assert not set(t) & set("|@$%"), code
    assert PLACEHOLDER.sub("", t).count("{") == 0 and PLACEHOLDER.sub("", t).count("}") == 0, code
    # it renders with every blank filled
    Msg(code, **{name: f"<{name}>" for name in PLACEHOLDER.findall(t)})


def test_every_code_is_used_and_every_used_code_exists():
    src = "\n".join(p.read_text(encoding="utf-8") for p in
                    [*(ROOT / "core/qsprofile").glob("*.py"), ROOT / "api/app/routers/profiles.py"]
                    if p.name != "messages.py")
    used = set(re.findall(r'Msg\(\s*"(\w+)"', src))
    used |= set(re.findall(r'\b(?:err|warn|info)\((?:[^()"]*?,\s*)?"(\w+)"', src))
    assert used - set(MESSAGES) == set()
    assert set(MESSAGES) - used - COMPOSED == set()


def test_a_message_is_its_english_text_with_the_code_beside_it():
    m = Msg("row_prefix", row=4, message=Msg("function_repeat_zero"))
    assert m == "Row 4: 'repeat 0' divides by zero in the firmware; the rate must be 1 or more"
    assert m.code == "row_prefix"
    assert params_json(m) == {"row": 4, "message": {"code": "function_repeat_zero", "params": {}}}
    assert params_json("plain text") is None


def test_a_list_param_keeps_its_items_and_how_they_join():
    m = Msg("sequence", row=3, inputs=Joined(["lip", "mp_left_sip"], "then"), output="cross")
    assert m == "Row 3 is a sequence: lip then mp_left_sip (performed in that order) → cross"
    assert params_json(m)["inputs"] == {"join": "then", "items": ["lip", "mp_left_sip"]}


def test_copies_keep_the_code():
    m = Msg("mode_no_exit", mode="Driving")
    for c in (copy.copy(m), copy.deepcopy(m)):
        assert c == m and c.code == "mode_no_exit" and c.params == {"mode": "Driving"}


def test_the_page_has_the_tester_modes_english():
    """The tester page says each test mode's name and help in its own language, keyed
    by mode number; its English copy must stay core's (core/qsprofile/tester.py)."""
    from qsprofile.tester import MODES
    page = json.loads((ROOT / "web/src/i18n/locales/en/tester.json").read_text(encoding="utf-8"))
    assert page["testMode"] == {str(m["n"]): {"name": m["name"], "help": m["help"]} for m in MODES}
