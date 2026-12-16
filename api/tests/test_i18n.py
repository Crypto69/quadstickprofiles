"""GET /catalog?lang= and the printed sheets' ?lang=: the words change, nothing else does."""
import pytest
from qsprofile import i18n
from qsprofile.preferences import CATEGORY_IDS

from conftest import FIXTURES, upload


@pytest.fixture
def french(monkeypatch):
    """A few French words, installed as the fr language file for one test."""
    words = {
        "catalog.output.x": "Croix",
        "catalog.outputPattern.keyboard": "Touche {key}",
        "catalog.input.tubeSip": "aspiration {tube}",
        "catalog.tube.left": "gauche",
        "catalog.jack.top_in": "prise du haut",
        "catalog.function.toggle": "bascule",
        "catalog.emulation.4": "DualShock 4 (via adaptateur)",
        "catalog.legacy.push": "Pousser (ancien nom)",
        "catalog.pref.volume.label": "Volume du haut-parleur",
        "catalog.pref.mouse_response_curve.options.0": "Linéaire",
        "catalog.prefCategory.sipAndPuff": "Aspirer et souffler",
        "card.reference.print": "Imprimer cette fiche",
        "card.summary.print": "Imprimer ce résumé",
        "card.controls.print": "Imprimer ce tableau",
    }
    real = i18n.messages
    monkeypatch.setattr(i18n, "messages", lambda code: words if code == "fr" else real(code))
    i18n.translator.cache_clear()
    yield words
    i18n.translator.cache_clear()


def _names(body):
    """Everything about a catalog that is not a word: what must be the same in every language."""
    return {
        "inputs": [(i["name"], i["kind"], i["tube"], i["action"], i["strength"]) for i in body["inputs"]],
        "outputs": [(o["name"], o["grp"], o["ps_glyph"], o["xbox_name"], o["xbox_glyph"])
                    for o in body["outputs"]],
        "functions": [(f["name"], f["max_params"]) for f in body["functions"]],
        "prefs": {k: {f: v for f, v in p.items() if f not in ("label", "description", "category", "optionLabels")}
                  for k, p in body["preferences"].items()},
        **{k: body[k] for k in ("tube_order", "joystick_directions", "joystick_zones", "xbox_to_ps",
                                "no_xbox_equivalent", "mode_change_outputs", "output_families",
                                "preference_category_ids", "mode_overridable", "hidden_drive_modes",
                                "firmware_versions", "default_firmware", "limits")},
        **{k: sorted(body[k]) for k in ("tubes", "digital_jacks", "emulation_modes", "legacy_inputs")},
    }


def test_english_is_the_default_and_an_unknown_language_is_english(client, db, monkeypatch):
    from app.bridge import ensure_output
    ensure_output(db, "kb_numpad_7")          # a kb_* word outside core's list, as an import adds it
    db.commit()
    en = client.get("/catalog").json()
    assert client.get("/catalog?lang=en").json() == en
    assert client.get("/catalog?lang=xx").json() == en
    assert client.get("/catalog?lang=").json() == en
    # a language with nothing translated yet says everything in English
    real = i18n.messages
    monkeypatch.setattr(i18n, "messages", lambda code: {} if code == "ko" else real(code))
    i18n.translator.cache_clear()
    try:
        assert client.get("/catalog?lang=ko").json() == en
    finally:
        i18n.translator.cache_clear()


def test_categories_come_with_a_stable_id(client):
    body = client.get("/catalog").json()
    assert body["preference_category_ids"] == [CATEGORY_IDS[c] for c in body["preference_categories"]]
    for p in body["preferences"].values():
        assert p["category_id"] == CATEGORY_IDS[p["category"]]


def test_a_language_changes_the_words_and_nothing_else(client, french):
    en = client.get("/catalog").json()
    fr = client.get("/catalog?lang=fr").json()
    assert _names(fr) == _names(en)
    out = {o["name"]: o for o in fr["outputs"]}
    assert out["x"]["label"] == "Croix"
    assert out["kb_a"]["label"] == "Touche a"
    assert out["circle"]["label"] == "○"                       # not translated yet: English
    ins = {i["name"]: i for i in fr["inputs"]}
    assert ins["mp_left_sip"]["label"] == "aspiration gauche"
    assert ins["mp_center_sip"]["label"] == "aspiration Center"
    assert ins["digital_in_7"]["jack"] == "prise du haut"
    assert ins["digital_in_1"]["jack"] == "bottom 'In' jack"
    assert ins["push"]["label"] == "Pousser (ancien nom)"
    assert {f["name"]: f["description"] for f in fr["functions"]}["toggle"] == "bascule"
    assert fr["tubes"]["left"] == "gauche"
    assert fr["digital_jacks"]["8"] == "prise du haut"
    assert fr["emulation_modes"]["4"] == "DualShock 4 (via adaptateur)"
    assert fr["legacy_inputs"]["push"] == "Pousser (ancien nom)"
    assert fr["preferences"]["volume"]["label"] == "Volume du haut-parleur"
    assert fr["preferences"]["mouse_response_curve"]["optionLabels"]["0"] == "Linéaire"
    assert fr["preferences"]["sip_puff_threshold"]["category"] == "Aspirer et souffler"
    assert fr["preferences"]["sip_puff_threshold"]["category_id"] == "sipAndPuff"
    i = en["preference_categories"].index("Sip and puff")
    assert fr["preference_categories"][i] == "Aspirer et souffler"


def test_the_printed_sheets_take_a_language(client, french):
    pid = upload(client, FIXTURES / "ddfortnite.csv")["profile"]["id"]
    for sheet, word in (("card", "Imprimer cette fiche"), ("summary", "Imprimer ce résumé"),
                        ("controls", "Imprimer ce tableau")):
        en = client.get(f"/profiles/{pid}/{sheet}.html")
        assert en.status_code == 200
        assert en.text.startswith('<!doctype html><html lang="en">')
        assert client.get(f"/profiles/{pid}/{sheet}.html?lang=xx").text == en.text
        fr = client.get(f"/profiles/{pid}/{sheet}.html?lang=fr")
        assert fr.status_code == 200
        assert fr.text.startswith('<!doctype html><html lang="fr">')
        assert word in fr.text and word not in en.text
    ja = client.get(f"/profiles/{pid}/card.html?lang=ja").text
    assert ja.startswith('<!doctype html><html lang="ja">') and "Hiragino Sans" in ja
