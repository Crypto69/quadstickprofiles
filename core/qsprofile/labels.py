"""The catalog's friendly words in a language.

catalog.py and preferences.py hold the English and stay the source. `catalog_messages()`
lays that English out under the keys the language files use (scripts/sync_core_locales.py
writes it into locales/en.json), and the functions below say a label in any language
through a Translator (i18n.py), English for whatever a language has not translated.

Keys (all under `catalog.`):
  tube.<id>               TUBES, plus tube.side (SIDE_TUBE)
  direction.<keyword>     the joystick direction words as written: up, NE...
  input.<template|name>   INPUT_LABELS and SPECIAL_INPUTS
  legacy.<name>           LEGACY_INPUTS
  jack.<id>               JACKS
  output.<keyword>        every output except the kb_* and ir_* lists, which follow
  outputPattern.keyboard  "Key {key}" and "IR {code}"; a language may still name one
  outputPattern.ir        key of its own under output.<keyword>
  function.<name>         FUNCTIONS' descriptions
  emulation.<n>           EMULATION_MODES
  pref.<key>.label|description|options.<value>
  prefCategory.<id>       preferences.CATEGORY_IDS
"""
from . import catalog as C
from .preferences import CATEGORY_IDS, PREFERENCES
from .i18n import translator


def _english(t):
    return t or translator("en")


def _keyword_part(name, prefix):
    return name[len(prefix):].replace("_", " ")


def catalog_messages():
    """The English source of every `catalog.*` key, nested as the language file holds it."""
    pattern = {"keyboard": "Key {key}", "ir": "IR {code}"}
    # the patterns must say exactly what catalog.py says for every listed key
    assert all(v == pattern["keyboard"].format(key=_keyword_part(n, "kb_")) for n, v in C.KEYBOARD.items())
    assert all(v == pattern["ir"].format(code=_keyword_part(n, "ir_")) for n, v in C.INFRARED.items())
    prefs = {}
    for key, p in PREFERENCES.items():
        entry = {"label": p["label"], "description": p["description"]}
        if p.get("optionLabels"):
            entry["options"] = dict(p["optionLabels"])
        prefs[key] = entry
    return {
        "tube": {**C.TUBES, "side": C.SIDE_TUBE},
        "direction": {d: d for d in C.JOY_DIRS + C.JOY_ZONES},
        "input": {**C.INPUT_LABELS, **C.SPECIAL_INPUTS},
        "legacy": dict(C.LEGACY_INPUTS),
        "jack": dict(C.JACKS),
        "output": {n: v for n, v in C.OUTPUTS.items() if n not in C.KEYBOARD and n not in C.INFRARED},
        "outputPattern": pattern,
        "function": {n: d for n, (_, d) in C.FUNCTIONS.items()},
        "emulation": {str(n): v for n, v in C.EMULATION_MODES.items()},
        "pref": prefs,
        "prefCategory": {CATEGORY_IDS[c]: c for c in C.PREFERENCE_CATEGORIES},
    }


def tube(tube_id, t=None):
    t = _english(t)
    return t(f"catalog.tube.{tube_id}")


def direction(d, t=None):
    """A joystick direction keyword in words; anything else ('center') as written."""
    t = _english(t)
    key = f"catalog.direction.{d}"
    return t(key) if t.has(key) else d


def jack(jack_id, t=None):
    return _english(t)(f"catalog.jack.{jack_id}")


def digital_jack(n, t=None):
    """The jack switch input `n` (1-8) is plugged into."""
    return jack(C.DIGITAL_JACK_IDS[n], t)


def input_label(name, t=None):
    """The friendly label of an input in t's language, or None when it is not one.
    English is exactly classify_input()'s label."""
    t = _english(t)
    c = C.classify_input(name)
    if c is None:
        return None
    kind = c["kind"]
    if kind == "legacy":
        return t(f"catalog.legacy.{name}")
    if kind in ("mouthpiece", "side"):
        key = C.tube_action_key(c["action"], c["strength"] == "soft")
        return t(f"catalog.input.{key}", tube=tube(c["tube"], t))
    if kind == "lip":
        return t(f"catalog.input.{name}")
    if kind == "joystick":
        if name in ("center", "any_direction"):
            return t(f"catalog.input.{name}")
        key = "joystickInner" if c["ring"] == "inner" else "joystick"
        return t(f"catalog.input.{key}", direction=direction(c["dir"], t))
    if kind == "digital":
        return t("catalog.input.switchInput", n=c["number"])
    if kind in C.SPECIAL_INPUTS:
        return t(f"catalog.input.{kind}")
    return c["label"]            # usb_*: the keyword itself, spaced out


def output_label(name, t=None):
    """The friendly label of an output in t's language, or None when the firmware has
    no such output. English is exactly catalog.output_label()."""
    t = _english(t)
    if name not in C.OUTPUTS:
        return None
    key = f"catalog.output.{name}"
    if t.has(key):
        return t(key)
    if name in C.KEYBOARD:
        return t("catalog.outputPattern.keyboard", key=_keyword_part(name, "kb_"))
    return t("catalog.outputPattern.ir", code=_keyword_part(name, "ir_"))


def function_description(name, t=None):
    t = _english(t)
    key = f"catalog.function.{name}"
    return t(key) if t.has(key) else None


def emulation_mode(n, t=None):
    return _english(t)(f"catalog.emulation.{n}")


def legacy_input(name, t=None):
    return _english(t)(f"catalog.legacy.{name}")


def preference_category(name, t=None):
    """A category's name, given its English name as preferences.py spells it."""
    return _english(t)(f"catalog.prefCategory.{CATEGORY_IDS[name]}")


def preference(key, t=None):
    """A copy of PREFERENCES[key] with its words in t's language and its category's
    stable id added as `category_id`. Every other field is as preferences.py has it."""
    t = _english(t)
    p = dict(PREFERENCES[key])
    p["category_id"] = CATEGORY_IDS[p["category"]]
    p["label"] = t(f"catalog.pref.{key}.label")
    p["description"] = t(f"catalog.pref.{key}.description")
    p["category"] = preference_category(p["category"], t)
    if p.get("optionLabels"):
        p["optionLabels"] = {v: t(f"catalog.pref.{key}.options.{v}") for v in p["optionLabels"]}
    return p
