"""desktop/words.py: the desktop shell's own words follow the page's language, with
English for anything a language has no words for yet. Safe on CI's Linux job: no
window, no pywebview, no mac_native."""
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

DESKTOP = Path(__file__).resolve().parents[1] / "desktop"
sys.path.insert(0, str(DESKTOP))
import desktop_api  # noqa: E402
import update  # noqa: E402
import words  # noqa: E402
from desktop_api import DesktopApi, NotWritten  # noqa: E402

LOCALES = DESKTOP / "locales"
EN = json.loads((LOCALES / "en.json").read_text(encoding="utf-8"))
PLACEHOLDER = re.compile(r"\{(\w+)\}")


@pytest.fixture(autouse=True)
def english(monkeypatch):
    monkeypatch.setattr(words, "_language", "en")
    monkeypatch.setattr(words, "_tables", {})


def give(monkeypatch, language, table):
    """`language` has these words (and no others)."""
    words._tables[language] = table


def test_every_language_has_a_file_of_plain_strings_with_the_same_blanks():
    assert {p.stem for p in LOCALES.glob("*.json")} == set(words.LANGUAGES)
    for lang in words.LANGUAGES:
        table = json.loads((LOCALES / f"{lang}.json").read_text(encoding="utf-8"))
        assert isinstance(table, dict)
        assert set(table) <= set(EN), lang
        for key, text in table.items():
            assert isinstance(text, str), (lang, key)
            if text:
                assert sorted(PLACEHOLDER.findall(text)) == sorted(PLACEHOLDER.findall(EN[key])), (lang, key)


def test_every_key_is_used_and_every_used_key_exists():
    src = "\n".join(p.read_text(encoding="utf-8") for p in DESKTOP.glob("*.py") if p.name != "words.py")
    used = set(re.findall(r'\b(?:say|Said)\(\s*"([\w.]+)"', src))
    assert used - set(EN) == set()
    assert {k for k in EN if not k.startswith("webview.")} - used == set()


APP_NAMED = ("cocoa.menu.about", "cocoa.menu.hide", "cocoa.menu.quit")


def test_pywebviews_own_english_is_kept():
    """Word for word pywebview's English, except that the three macOS menu items name
    the app through an {app} blank (launcher._name_in_menu_words), where pywebview
    appends the name: the same English, and other languages can put it first."""
    localization = pytest.importorskip("webview.localization")
    original = dict(localization.original_localization)
    for key in APP_NAMED:
        original[key] += " {app}"
    assert words.webview_words() == original


@pytest.mark.parametrize("lang", ["es", "fr", "de", "pt-BR", "ja", "zh-CN", "ko"])
def test_every_language_names_the_app_in_its_menu(lang):
    words.set_language(lang)
    try:
        said = words.webview_words()
        assert all("{app}" in said[key] for key in APP_NAMED), lang
    finally:
        words.set_language("en")


@pytest.mark.parametrize("tag, code", [("es-MX", "es"), ("pt-PT", "pt-BR"), ("zh-CN", "zh-CN"),
                                       ("zh-SG", "zh-CN"), ("zh-TW", "en"), ("zh-Hant", "en"),
                                       ("fr", "fr"), ("ko-KR", "ko"), ("xx", "en"), ("", "en")])
def test_the_language_is_matched_as_the_page_matches_it(tag, code):
    assert words.set_language(tag) == code == words.language()


def test_a_language_without_words_for_a_key_says_it_in_english(monkeypatch):
    give(monkeypatch, "es", {"drive.notPluggedIn": "El QuadStick no está conectado. No se cambió nada."})
    words.set_language("es")
    assert words.say("drive.notPluggedIn") == "El QuadStick no está conectado. No se cambió nada."
    assert words.say("drive.noRoom") == EN["drive.noRoom"]


def test_words_that_do_not_fit_the_blanks_fall_back_to_english(monkeypatch):
    give(monkeypatch, "de", {"drive.sameName": "Zwei Profile heißen {nom}."})
    words.set_language("de")
    assert words.say("drive.sameName", name="a.csv") == "Two profiles are called a.csv. Leave one of them out."


def test_a_said_sentence_follows_a_change_of_language(monkeypatch):
    give(monkeypatch, "fr", {"update.checkFailed": "Vérification impossible : {why}.",
                             "update.whyTimeout": "délai dépassé"})
    s = words.Said("update.checkFailed", why=words.Said("update.whyTimeout"))
    assert str(s) == "Could not check for a new version: the connection timed out."
    words.set_language("fr")
    assert str(s) == "Vérification impossible : délai dépassé."


def test_the_update_message_is_said_when_it_is_read(tmp_path, monkeypatch):
    give(monkeypatch, "es", {"update.mismatch": "La descarga no coincide."})
    u = update.Updater("1.0", tmp_path)
    u._set("error", words.Said("update.mismatch"))
    assert u.state()["message"].startswith("The download does not match")
    words.set_language("es")
    assert u.state()["message"] == "La descarga no coincide."


def test_a_refusal_raised_to_the_page_is_in_the_pages_language(tmp_path, monkeypatch):
    give(monkeypatch, "es", {"drive.notPluggedIn": "El QuadStick no está conectado."})
    monkeypatch.setattr(desktop_api, "mounted_volumes", lambda: [])
    api = DesktopApi(tmp_path / "exports", "http://127.0.0.1:1", tmp_path)
    assert api.set_language("es-ES") == "es"
    with pytest.raises(NotWritten, match="^El QuadStick no está conectado.$"):
        api.write_quadstick_drive([{"name": "a.csv", "data": "UQ=="}])


def test_the_english_refusal_is_unchanged(tmp_path, monkeypatch):
    monkeypatch.setattr(desktop_api, "mounted_volumes", lambda: [])
    api = DesktopApi(tmp_path / "exports", "http://127.0.0.1:1", tmp_path)
    with pytest.raises(NotWritten) as e:
        api.write_quadstick_drive([{"name": "a.csv", "data": "UQ=="}])
    assert str(e.value) == "The QuadStick is not plugged in. Nothing was changed."
    with pytest.raises(NotWritten) as e:
        desktop_api.check_profiles({f"p{i}.csv": b"QuadStick" for i in range(33)})
    assert str(e.value) == "That is 33 profiles; the QuadStick can pick only 32. Leave some out."


def test_set_language_remembers_it_for_the_next_launch(tmp_path):
    api = DesktopApi(tmp_path / "exports", "http://127.0.0.1:1", tmp_path)
    assert words.recall(tmp_path) is None
    api.set_language("ja")
    assert words.recall(tmp_path) == "ja"
    api.set_language("klingon")
    assert words.recall(tmp_path) == "en"


def test_set_language_retitles_the_save_dialog(tmp_path, monkeypatch):
    give(monkeypatch, "de", {"webview.global.saveFile": "Datei sichern"})
    window = SimpleNamespace(localization={"global.saveFile": "Save file", "global.ok": "OK"})
    monkeypatch.setitem(sys.modules, "webview", SimpleNamespace(windows=[window]))
    DesktopApi(tmp_path / "exports", "http://127.0.0.1:1", tmp_path).set_language("de")
    assert window.localization["global.saveFile"] == "Datei sichern"
    assert window.localization["global.ok"] == "OK"


def test_a_broken_language_file_is_english_not_a_crash(tmp_path, monkeypatch):
    (tmp_path / "en.json").write_text((LOCALES / "en.json").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "ko.json").write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(words, "resource_path", lambda name: tmp_path)
    words.set_language("ko")
    assert words.say("drive.noRoom") == EN["drive.noRoom"]


@pytest.mark.parametrize("lang", ["es", "fr", "de", "pt-BR", "ja", "zh-CN", "ko"])
def test_every_language_has_every_desktop_word_with_the_same_blanks(lang):
    """A shipped language has no English holes in the desktop app's own words either."""
    own = json.loads((LOCALES / f"{lang}.json").read_text(encoding="utf-8"))
    blanks = lambda s: sorted(set(re.findall(r"\{(\w+)\}", s)))  # noqa: E731
    assert sorted(set(EN) - set(own)) == [], "missing"
    assert sorted(set(own) - set(EN)) == [], "not in English"
    assert {k: blanks(v) for k, v in own.items()} == {k: blanks(v) for k, v in EN.items()}
