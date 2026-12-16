"""Copy the API's error messages (api/app/errors.py) into the page's English file,
web/src/i18n/locales/en/error.json. Run it after adding or changing an error;
api/tests/test_error_messages.py fails until you do. Then give each other language
its words (web/src/i18n/i18n.spec.ts fails until you do).

    python scripts/sync_error_messages.py
"""
import json
from pathlib import Path

from app.errors import ERRORS

EN = Path(__file__).resolve().parents[1] / "web/src/i18n/locales/en"

(EN / "error.json").write_text(json.dumps(ERRORS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"{len(ERRORS)} messages written to {EN}/error.json")
