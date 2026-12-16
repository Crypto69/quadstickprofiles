"""The page keeps its own copy of the three consequence lines (FindingsList,
ValidationBadge) so it can show them in another language. Its English must stay the
API's, or an English page and a translated one would say different things."""
import json
from pathlib import Path

from app.schemas import CONSEQUENCE

EN = Path(__file__).resolve().parents[2] / "web/src/i18n/locales/en.json"


def test_the_page_has_the_apis_english_consequences():
    assert json.loads(EN.read_text(encoding="utf-8"))["findings"]["consequence"] == CONSEQUENCE
