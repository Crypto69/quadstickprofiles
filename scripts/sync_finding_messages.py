"""Copy core's finding messages (core/qsprofile/messages.py) into the page's English
file, web/src/i18n/locales/en.json, under "finding" and "findingJoin". Run it after
adding or changing a message; tests/test_messages.py fails until you do. Then give
each other language its words (web/src/i18n/i18n.spec.ts fails until you do).

    python scripts/sync_finding_messages.py
"""
import json
from pathlib import Path

from qsprofile.messages import JOINS, MESSAGES

EN = Path(__file__).resolve().parents[1] / "web/src/i18n/locales/en.json"

data = json.loads(EN.read_text(encoding="utf-8"))
data["finding"] = dict(MESSAGES)
data["findingJoin"] = dict(JOINS)
EN.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"{len(MESSAGES)} messages written to {EN}")
