"""Write the catalog's English (core/qsprofile/catalog.py, preferences.py) into
core/qsprofile/locales/en.json under "catalog", keeping the hand-written "card" part.
Run it after changing a label, a description or a preference; tests/test_core_i18n.py
fails until you do. Then give each other language its words: the parity test there
lists what they lack.

    python scripts/sync_core_locales.py
"""
import json
from pathlib import Path

from qsprofile.labels import catalog_messages

EN = Path(__file__).resolve().parents[1] / "core/qsprofile/locales/en.json"

current = json.loads(EN.read_text(encoding="utf-8")) if EN.exists() else {}
current["catalog"] = catalog_messages()
ordered = {"catalog": current.pop("catalog"), **current}
EN.write_text(json.dumps(ordered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"catalog messages written to {EN}")
