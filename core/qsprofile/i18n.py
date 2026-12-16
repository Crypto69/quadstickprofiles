"""The core's words in other languages: catalog labels and the printed sheets' text.

`locales/en.json` is the English source. Its `catalog` part is generated from
catalog.py and preferences.py (`scripts/sync_core_locales.py`; tests/test_core_i18n.py
fails when it drifts); its `card` part is written by hand and is what render.py
prints. Every other language is `locales/<lang>.json` with the same keys, nested the
same way; a key it does not have yet is said in English.

    t = translator("fr")
    t("catalog.tube.left")                     # "Left" until French has its word
    t("card.dots.mode", n=3)                   # {name} blanks, filled with str(value)

Finding messages are not here: they live in messages.py and the page's own files.
"""
import json
import re
from functools import lru_cache
from importlib.resources import files

# Every language the app speaks, English first. The same list as web/src/i18n/index.ts.
LANGS = ("en", "es", "fr", "de", "pt-BR", "ja", "zh-CN", "ko")
DEFAULT_LANG = "en"
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def normalize(lang):
    """A supported language code for `lang`, or English. Case does not matter, and a
    regional tag falls back to its language: "fr-CA" -> "fr", "pt" -> "pt-BR"."""
    if not lang:
        return DEFAULT_LANG
    want = str(lang).strip().replace("_", "-").lower()
    for code in LANGS:
        if code.lower() == want:
            return code
    base = want.split("-")[0]
    for code in LANGS:
        if code.split("-")[0].lower() == base:
            return code
    return DEFAULT_LANG


def flatten(tree, prefix=""):
    """{"a": {"b": "x"}} -> {"a.b": "x"}."""
    out = {}
    for k, v in tree.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(flatten(v, key + "."))
        else:
            out[key] = v
    return out


@lru_cache(maxsize=None)
def messages(lang):
    """The flat {key: text} a language file holds (no English fallback). Package data,
    read through importlib.resources so an installed, editable or PyInstaller-frozen
    package all find it."""
    path = files("qsprofile").joinpath("locales", f"{lang}.json")
    return flatten(json.loads(path.read_text(encoding="utf-8")))


def fill(text, params):
    """Put each {name}'s value in its blank; a blank with no value stays as written."""
    if not params:
        return text
    return PLACEHOLDER.sub(lambda m: str(params[m.group(1)]) if m.group(1) in params else m.group(0), text)


class Translator:
    """t(key, **params) in one language, English for any key the language lacks.
    A key missing from English too is a bug and raises KeyError."""

    def __init__(self, lang):
        self.lang = normalize(lang)
        self._en = messages(DEFAULT_LANG)
        self._own = messages(self.lang) if self.lang != DEFAULT_LANG else {}

    def has(self, key):
        return key in self._own or key in self._en

    def raw(self, key):
        """The template as written, blanks unfilled."""
        if key in self._own:
            return self._own[key]
        return self._en[key]

    def __call__(self, key, /, **params):
        return fill(self.raw(key), params)

    def html(self, key, /, **params):
        """The message as HTML text: the template is escaped (quote=False: this is for
        element content, never an attribute) and each param goes in as it is, so a
        caller passes values that are already HTML (escaped text or markup)."""
        import html
        return fill(html.escape(self.raw(key), quote=False), params)

    def join(self, items):
        """A list as the language writes one: "a, b, c"."""
        return self("card.listSeparator").join(items)


@lru_cache(maxsize=None)
def translator(lang=DEFAULT_LANG):
    """The Translator for `lang` (normalized, so an unknown code is English)."""
    return Translator(normalize(lang))
