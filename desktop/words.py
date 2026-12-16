"""The desktop app's own words, in the language the page shows.

Most of the app's words are the web page's (web/src/i18n). These are the few the
desktop shell says itself: a message box before any window exists, the refusals the
drive calls raise to the page, the update button's sentences, and pywebview's own
words (the Save dialog's title, the macOS app menu).

They live in `desktop/locales/<language>.json`, one flat table per language keyed
like "drive.notPluggedIn"; English (`en.json`) is the source, and a language that has
no words for a key yet says it in English. Blanks are `{name}`, filled with
str(value) by `str.format`. The window title is the app's name and is never one of
these.

The page says which language it shows (`DesktopApi.set_language`, at start-up and on
every change); the launcher starts in the one it said last, or the system's.

Refusals raised to the page are said here, in that language, rather than sent as a
code for the page to look up: pywebview hands the page only the exception's text, and
the message boxes and dialogs have to be said here anyway, so every desktop sentence
is in one place.
"""
import json
import logging
import re
import threading
from pathlib import Path

from bundle_paths import resource_path

log = logging.getLogger("desktop.words")

#: Every language the page offers (web/src/i18n/index.ts LOCALES), English first.
LANGUAGES = ("en", "es", "fr", "de", "pt-BR", "ja", "zh-CN", "ko")

_TRADITIONAL_CHINESE = re.compile(r"^zh[-_](hant|tw|hk|mo)\b", re.I)
_lock = threading.Lock()
_tables: dict[str, dict[str, str]] = {}
_language = "en"


def _table(language: str) -> dict[str, str]:
    with _lock:
        if language not in _tables:
            path = Path(resource_path("desktop_locales")) / f"{language}.json"
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                if language == "en":
                    raise
                log.warning("no desktop words for %s: %s", language, e)
                data = {}
            _tables[language] = {k: v for k, v in data.items()
                                 if isinstance(k, str) and isinstance(v, str) and v}
        return _tables[language]


def match(tags) -> str | None:
    """The first supported language in `tags` (BCP 47, most wanted first), as the
    page's matchLocale picks it: an exact match, then the same language elsewhere
    ("es-MX" -> "es", "pt-PT" -> "pt-BR"). Traditional Chinese is not offered
    Simplified. None when nothing matches."""
    for tag in tags or ():
        if not isinstance(tag, str) or not tag or _TRADITIONAL_CHINESE.match(tag):
            continue
        for code in LANGUAGES:
            if code.lower() == tag.lower():
                return code
        base = re.split(r"[-_]", tag.lower())[0]
        for code in LANGUAGES:
            if code.lower().split("-")[0] == base:
                return code
    return None


def set_language(code) -> str:
    """Say everything from now on in `code`; English when it is not one of ours.
    Answers the language now in use."""
    global _language
    _language = match([code]) or "en"
    return _language


def language() -> str:
    return _language


def say(key: str, **params) -> str:
    """The sentence `key` in the current language, blanks filled. English when the
    language has no words for it, or its words do not fit the blanks."""
    values = {k: str(v) for k, v in params.items()}
    english = _table("en")[key]
    if _language != "en":
        own = _table(_language).get(key)
        if own:
            try:
                return own.format(**values)
            except (KeyError, IndexError, ValueError):
                log.warning("the %s words for %s do not fit; saying it in English", _language, key)
    return english.format(**values)


class Said:
    """A sentence said when it is read, so it follows a change of language (the update
    button's message, kept between polls). A blank may hold another Said."""
    __slots__ = ("key", "params")

    def __init__(self, key: str, **params):
        _table("en")[key]                        # a typo fails here, not when shown
        self.key, self.params = key, params

    def __str__(self):
        return say(self.key, **self.params)

    def __repr__(self):
        return f"Said({self.key!r}, {self.params!r})"


def webview_words() -> dict[str, str]:
    """pywebview's own words (its localization keys) in the current language. The
    macOS app menu's About/Hide/Quit keep an `{app}` blank for the app's name, which
    launcher.py places (English puts it last, German, Japanese and Korean first)."""
    return {k[len("webview."):]: say(k, app="{app}") for k in _table("en") if k.startswith("webview.")}


# ------------------------------------------------------------------ remembered
FILE = "language.json"


def remember(data_dir, code: str) -> None:
    """Keep the page's language for the next launch's first words (a message box
    before the page is up)."""
    if not data_dir:
        return
    path = Path(data_dir) / FILE
    try:
        if path.is_file() and json.loads(path.read_text("utf-8")).get("language") == code:
            return
        path.write_text(json.dumps({"language": code}), "utf-8")
    except (OSError, ValueError, AttributeError) as e:
        log.warning("could not remember the language: %s", e)


def recall(data_dir) -> str | None:
    """The language the page last said, or None."""
    try:
        data = json.loads((Path(data_dir) / FILE).read_text("utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    code = data.get("language") if isinstance(data, dict) else None
    return match([code]) if isinstance(code, str) else None
