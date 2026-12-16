"""The core's words in other languages (qsprofile/i18n.py, labels.py, locales/*.json):
the English file says exactly what catalog.py says, every word the sheets print comes
from the files, and English output does not change."""
import json
import re
from pathlib import Path

import pytest

from qsprofile import catalog as C, i18n, labels as L, load, validate
from qsprofile import render, render_summary, render_controls
from qsprofile.preferences import CATEGORY_IDS, PREFERENCES

ROOT = Path(__file__).resolve().parents[1]
LOCALES = ROOT / "core/qsprofile/locales"
FX = ROOT / "fixtures"
ACTIONS = json.loads((ROOT / "actions/actions_fortnite.json").read_text(encoding="utf-8"))
EN_TREE = json.loads((LOCALES / "en.json").read_text(encoding="utf-8"))
EN = i18n.flatten(EN_TREE)
PLACEHOLDER = re.compile(r"\{(\w+)\}")


@pytest.fixture
def fake_language(monkeypatch):
    """Install `messages` as language `lang` for one test."""
    def install(lang, messages):
        real = i18n.messages
        monkeypatch.setattr(i18n, "messages", lambda code: messages if code == lang else real(code))
        i18n.translator.cache_clear()
    yield install
    i18n.translator.cache_clear()


# ---------------------------------------------------------------- the files
def test_english_catalog_words_are_catalog_py():
    """locales/en.json's catalog part is generated; this fails until it is regenerated."""
    assert EN_TREE["catalog"] == L.catalog_messages(), "run scripts/sync_core_locales.py"


def test_every_language_has_a_file():
    assert sorted(p.stem for p in LOCALES.glob("*.json")) == sorted(i18n.LANGS)
    for lang in i18n.LANGS:
        json.loads((LOCALES / f"{lang}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("key", sorted(EN))
def test_an_english_message_is_plain_text_with_named_blanks(key):
    text = EN[key]
    assert isinstance(text, str) and text, key
    # the same rules as the page's files, so a tool that reads both reads these too
    assert not set(text) & set("|@$%"), key
    rest = PLACEHOLDER.sub("", text)
    assert "{" not in rest and "}" not in rest, key


def _overrides_allowed(key):
    """A language may name one keyboard or IR key in its own words, beyond the pattern."""
    m = re.fullmatch(r"catalog\.output\.(\w+)", key)
    return bool(m) and m.group(1) in C.OUTPUTS


@pytest.mark.parametrize("lang", [x for x in i18n.LANGS if x != "en"])
def test_translation_parity(lang):
    """Every English key in every language, with the same blanks, and nothing unknown."""
    own = i18n.flatten(json.loads((LOCALES / f"{lang}.json").read_text(encoding="utf-8")))
    missing = sorted(set(EN) - set(own))
    unknown = sorted(k for k in set(own) - set(EN) if not _overrides_allowed(k))
    blanks = sorted(k for k in set(EN) & set(own)
                    if set(PLACEHOLDER.findall(EN[k])) != set(PLACEHOLDER.findall(own[k])))
    blanks += sorted(k for k in set(own) - set(EN) if _overrides_allowed(k)
                     and set(PLACEHOLDER.findall(own[k])))
    assert not (missing or unknown or blanks), (
        f"{lang}: {len(missing)} missing (first: {missing[:5]}), unknown {unknown[:5]}, "
        f"blanks differ {blanks[:5]}")


# ---------------------------------------------------------------- the loader
def test_normalize_finds_a_supported_language():
    assert i18n.normalize(None) == "en"
    assert i18n.normalize("") == "en"
    assert i18n.normalize("FR") == "fr"
    assert i18n.normalize("fr-CA") == "fr"
    assert i18n.normalize("pt") == "pt-BR"
    assert i18n.normalize("pt_br") == "pt-BR"
    assert i18n.normalize("zh-cn") == "zh-CN"
    assert i18n.normalize("xx") == "en"


def test_a_missing_word_falls_back_to_english_one_key_at_a_time(fake_language):
    fake_language("fr", {"catalog.tube.left": "Gauche"})
    t = i18n.translator("fr")
    assert t.lang == "fr"
    assert t("catalog.tube.left") == "Gauche"
    assert t("catalog.tube.right") == "Right"
    assert i18n.translator("xx").lang == "en"


def test_blanks_are_filled_by_name(fake_language):
    fake_language("de", {"card.dots.mode": "Modus {n}"})
    assert i18n.translator("de")("card.dots.mode", n=3) == "Modus 3"
    assert i18n.translator("en")("card.controls.captionMany", first=1, last=4, total=7) == "Modes 1 to 4 of 7"
    # a blank with no value stays as written rather than raising
    assert i18n.translator("en")("card.dots.mode") == "Mode {n}"


def test_html_escapes_the_words_but_not_the_markup_passed_in(fake_language):
    fake_language("fr", {"card.chip.after": "après <{inputs}> & co"})
    t = i18n.translator("fr")
    assert t.html("card.chip.after", inputs="<b>x</b>") == "après &lt;<b>x</b>&gt; &amp; co"


def test_a_key_missing_everywhere_is_a_bug():
    with pytest.raises(KeyError):
        i18n.translator("fr")("card.noSuchKey")


# ---------------------------------------------------------------- catalog words
def _seeded_inputs():
    from itertools import chain
    tubes = list(C.TUBES)
    return list(chain(
        (f"mp_{t}_{a}{s}" for t in tubes for a in ("sip", "puff") for s in ("", "_soft")),
        (f"right_{a}{s}" for a in ("sip", "puff") for s in ("", "_soft")),
        ["lip", "lip_soft", "center", "any_direction", "usb_1_up", "usb_2_button_16_inner"],
        (f"{d}{r}" for d in C.JOY_DIRS + C.JOY_ZONES for r in ("", "_inner")),
        (f"digital_in_{n}" for n in range(1, 9)), C.SPECIAL_INPUTS, C.LEGACY_INPUTS))


def test_every_catalog_word_has_its_english_from_catalog_py():
    """The English said through the files is word for word what catalog.py says, so
    an English page sees no change and every keyword has a word."""
    for name in _seeded_inputs():
        assert L.input_label(name) == C.classify_input(name)["label"], name
    for name, label in C.OUTPUTS.items():
        assert L.output_label(name) == label, name
    for name, (_, desc) in C.FUNCTIONS.items():
        assert L.function_description(name) == desc
    for n, jack in C.DIGITAL_JACKS.items():
        assert L.digital_jack(n) == jack
    for n, name in C.EMULATION_MODES.items():
        assert L.emulation_mode(n) == name
    for name, label in C.LEGACY_INPUTS.items():
        assert L.legacy_input(name) == label
    for key, p in PREFERENCES.items():
        q = L.preference(key)
        assert {k: v for k, v in q.items() if k != "category_id"} == p, key
        assert q["category_id"] == CATEGORY_IDS[p["category"]]
    assert set(CATEGORY_IDS) == set(C.PREFERENCE_CATEGORIES)
    assert len(set(CATEGORY_IDS.values())) == len(CATEGORY_IDS)


def test_a_language_reorders_a_composed_input_label(fake_language):
    fake_language("fr", {"catalog.input.tubeSoftSip": "aspiration douce {tube}",
                         "catalog.tube.left_center": "gauche + centre",
                         "catalog.input.joystickInner": "joystick {direction} (intérieur)",
                         "catalog.direction.NE": "NE-fr",
                         "catalog.outputPattern.keyboard": "Touche {key}",
                         "catalog.output.kb_enter": "Touche Entrée"})
    t = i18n.translator("fr")
    assert L.input_label("mp_left_center_sip_soft", t) == "aspiration douce gauche + centre"
    assert L.input_label("NE_inner", t) == "joystick NE-fr (intérieur)"
    assert L.output_label("kb_a", t) == "Touche a"
    assert L.output_label("kb_enter", t) == "Touche Entrée"      # a key named on its own
    assert L.output_label("not_an_output", t) is None
    assert L.input_label("usb_1_up", t) == "usb 1 up"            # a keyword, as written


# ---------------------------------------------------------------- the printed sheets
def _sheets(lang):
    cfg, problems = load(str(FX / "ddfortnite.csv"))
    findings = validate(cfg, problems)
    acts = dict(ACTIONS, inputs={"digital_in_7": "Foot"})
    return {"card": render(cfg, acts, findings, lang=lang),
            "summary": render_summary(cfg, acts, lang=lang),
            "controls": render_controls(cfg, acts, lang=lang)}


@pytest.mark.parametrize("fixture", sorted(p.name for p in FX.iterdir() if p.suffix in (".csv", ".xlsx")))
def test_english_is_the_default_and_a_language_with_no_words_yet_prints_english(fixture, fake_language):
    """lang="en" is what the sheets printed before they took a language (checked byte
    for byte over every fixture when the language files came in); a language with
    nothing translated prints the same English, only the document's lang differs."""
    fake_language("fr", {})
    cfg, problems = load(str(FX / fixture))
    findings = validate(cfg, problems)
    for fn, args in ((render, (cfg, ACTIONS, findings)), (render_summary, (cfg, ACTIONS)),
                     (render_controls, (cfg, ACTIONS))):
        en = fn(*args)
        assert fn(*args, lang="en") == en
        assert en.startswith('<!doctype html><html lang="en">')
        fr = fn(*args, lang="fr")
        assert fr == en.replace('<html lang="en">', '<html lang="fr">', 1)


def test_every_word_on_the_sheets_comes_from_the_language_files(fake_language):
    """A pseudo-language with a marker for every message: no card text may still be English."""
    marked = {k: "§" + " ".join("{%s}" % p for p in PLACEHOLDER.findall(v)) + "§" for k, v in EN.items()}
    fake_language("fr", marked)
    for name, html in _sheets("fr").items():
        body = re.sub(r"<style>.*?</style>", "", html, flags=re.S)
        for key, english in EN.items():
            if not key.startswith("card.") or PLACEHOLDER.search(english) or len(english) < 6:
                continue
            assert f">{english}<" not in body, (name, key)
        for phrase in ("Print this", "Sip = draw", "Mode column", "Joystick does", "Switch input",
                       "Left stick", "Lip button", "Side tube", "no LEDs", "Modes in this",
                       "what the profile builder", "every command", "every control"):
            assert phrase not in body, (name, phrase)


def test_a_cjk_sheet_names_its_language_and_its_fonts():
    for lang, font in (("ja", "Hiragino Sans"), ("zh-CN", "PingFang SC"), ("ko", "Apple SD Gothic Neo")):
        for html in _sheets(lang).values():
            assert html.startswith(f'<!doctype html><html lang="{lang}">')
            assert font in html
    for html in _sheets("en").values():
        assert "Hiragino" not in html and "word-break:keep-all" not in html
    assert "word-break:keep-all" in _sheets("ko")["card"]


def test_the_card_words_and_the_code_lists_agree():
    """render.py keeps FN_WORDS and GLYPH as the lists of what has a word; the words
    themselves are in en.json, and the two must name the same things."""
    from qsprofile.render import FN_WORDS, GLYPH
    assert EN_TREE["card"]["fnWord"] == FN_WORDS
    assert {k: v for k, v in GLYPH.items() if k not in C.PS_BUTTONS} == EN_TREE["card"]["glyph"]


def test_the_cli_card_takes_a_language(tmp_path):
    from qsprofile.cli import main
    out = tmp_path / "card.html"
    assert main(["card", str(FX / "ddfortnite.csv"), str(ROOT / "actions/actions_fortnite.json"),
                 str(out), "--lang", "ja"]) == 0
    assert out.read_text(encoding="utf-8").startswith('<!doctype html><html lang="ja">')
