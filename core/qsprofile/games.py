"""A game's button list, written as Markdown, read into game actions per game mode.

People write these by hand or copy them from a controls guide, so the format is the
plain one such guides already use (docs/file-format.md, "Game lists"):

    # Grand Theft Auto VI
    Platform: PlayStation

    ## On foot
    | Button     | Input        | Action          |
    |------------|--------------|-----------------|
    | Left Stick | Move         | Move            |
    | L1         | Press        | Holster weapon  |
    | L1         | Hold         | Weapon wheel    |
    | L3         | Double press | Sprint          |

The `#` heading is the game. `Platform:` says whose button names the tables use,
PlayStation or Xbox, because Xbox X is PlayStation Square. Without that line, a title
that ends in the console, as guides write them ("# Valorant: PlayStation 5 Controller
Commands"), says it instead. A list is always called "<game> (PS5)" or "<game> (Xbox)"
("(PS4)" when the platform says PS4), so the two consoles' lists of one game sit side
by side rather than one replacing the other on upload. Each `##` heading is a game
mode: its name becomes a QuadStick mode name when the editor makes one per game mode,
so it must be text the device can store (catalog.unsafe_text). Anything else in the
file (notes, sources, a summary table without a Button column) is passed over.

Each button is stored under its canonical PlayStation output (CLAUDE.md: outputs are
never stored under Xbox names). A button with several rows in one mode becomes one
label: plain rows ("Press", "Move") are joined with " / ", the others are added as
"(hold: Weapon wheel; double press: Sprint)". These labels are what the printed card
and the controller drawing show; nothing here is written to the device.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .catalog import unsafe_text
from .messages import Msg

PLATFORMS = {"playstation": "PlayStation", "xbox": "Xbox"}

_STICK = {
    "left": ("left_joy_up", "left_joy_down", "left_joy_left", "left_joy_right"),
    "right": ("right_joy_up", "right_joy_down", "right_joy_left", "right_joy_right"),
}
_CLICK = {"left": "left_3", "right": "right_3"}

# Names said the same way on both controllers (after _norm: lower case, no "-",
# no brackets, single spaces).
_COMMON = {
    "dpad up": ("dpad_N",), "dpad down": ("dpad_S",), "dpad left": ("dpad_W",), "dpad right": ("dpad_E",),
    "dpad up left": ("dpad_NW",), "dpad up right": ("dpad_NE",),
    "dpad down left": ("dpad_SW",), "dpad down right": ("dpad_SE",),
    "up": ("dpad_N",), "down": ("dpad_S",), "left": ("dpad_W",), "right": ("dpad_E",),
    "↑": ("dpad_N",), "↓": ("dpad_S",), "←": ("dpad_W",), "→": ("dpad_E",),
    "left bumper": ("left_1",), "right bumper": ("right_1",),
    "left trigger": ("left_2",), "right trigger": ("right_2",),
    "start": ("start",), "select": ("select",),
}
for _side in ("left", "right"):
    for _d, _o in zip(("up", "down", "left", "right"), _STICK[_side]):
        _COMMON[f"{_side} stick {_d}"] = (_o,)
    for _w in ("click", "press", "button"):
        _COMMON[f"{_side} stick {_w}"] = (_CLICK[_side],)

_PLAYSTATION = {
    **_COMMON,
    "cross": ("x",), "x": ("x",), "circle": ("circle",), "o": ("circle",),
    "square": ("square",), "triangle": ("triangle",),
    "l1": ("left_1",), "r1": ("right_1",), "l2": ("left_2",), "r2": ("right_2",),
    "l3": ("left_3",), "r3": ("right_3",),
    "touchpad": ("touch",), "touch pad": ("touch",), "touchpad button": ("touch",),
    "touchpad press": ("touch",),
    "touchpad swipe up": ("touch_up",), "touchpad swipe down": ("touch_down",),
    "touchpad swipe left": ("touch_left",), "touchpad swipe right": ("touch_right",),
    "options": ("start",), "create": ("select",), "share": ("select",),
    "ps": ("ps3",), "ps button": ("ps3",), "playstation button": ("ps3",), "home": ("ps3",),
}
_XBOX = {
    **_COMMON,
    "a": ("x",), "b": ("circle",), "x": ("square",), "y": ("triangle",),
    "lb": ("left_1",), "rb": ("right_1",), "lt": ("left_2",), "rt": ("right_2",),
    "view": ("select",), "back": ("select",), "menu": ("start",),
    "share": ("touch",), "share button": ("touch",),
    "xbox": ("ps3",), "xbox button": ("ps3",), "guide": ("ps3",), "home": ("ps3",),
}
_NAMES = {"playstation": _PLAYSTATION, "xbox": _XBOX}

# A stick is moved or clicked: which one the row means is in its Input column.
_STICKS = {"left stick": "left", "right stick": "right", "l stick": "left", "r stick": "right",
           "ls": "left", "rs": "right", "left analog": "left", "right analog": "right",
           "left joystick": "left", "right joystick": "right"}

# Inputs that mean "the ordinary way to use it": no qualifier on the label.
_PLAIN = {"", "press", "move", "tap", "click", "pull", "push", "use", "tilt", "press once", "-"}
_CLICKS = ("press", "click", "tap", "hold", "double")


class GameListError(ValueError):
    """The file cannot be read as a game list; `msg` says why, in every language."""

    def __init__(self, msg: Msg):
        super().__init__(str(msg))
        self.msg = msg


@dataclass
class GameList:
    game: str
    platform: str                                   # "playstation" | "xbox"
    # (game mode name, {canonical output: label}), in the file's order
    modes: list[tuple[str, dict[str, str]]] = field(default_factory=list)
    warnings: list[Msg] = field(default_factory=list)

    def to_actions(self) -> dict:
        """The shape the actions_*.json files and render() use."""
        return {"game": self.game, "outputs": {}, "modes": {name: dict(acts) for name, acts in self.modes}}


def _norm(text: str) -> str:
    s = text.lower()
    while re.search(r"\([^()]*\)", s):                   # "Cross (X) (Cross (X))"
        s = re.sub(r"\([^()]*\)", " ", s)
    s = s.replace("(", " ").replace(")", " ")
    s = s.replace("-", " ").replace("_", " ").replace("/", " ")
    s = re.sub(r"\bd ?pad\b", "dpad", s)
    return " ".join(s.split())


# Citation marks an AI tool leaves in what it writes: "Default Controller Layout【35†#】".
_CITATION = re.compile(r"【[^】]*】")
# Typographic punctuation, said plainly: a mode name goes onto the device, which is ASCII.
_PLAIN_PUNCTUATION = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-",
                                    "…": "...", "\u00a0": " "})


def _clean(text: str) -> str:
    """Cell text without Markdown emphasis, code marks or citation marks."""
    return " ".join(_CITATION.sub("", re.sub(r"[*`]", "", text)).split())


def _mode_name(heading: str) -> str:
    s = _clean(heading).translate(_PLAIN_PUNCTUATION)
    s = re.sub(r"^\d+\s*[.)]\s*", "", s)                     # "1. On-foot controls"
    s = re.sub(r"\s+controls?$", "", s, flags=re.IGNORECASE)
    return s.strip()


def _cells(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [_clean(c) for c in s.split("|")]


def _qualifier(input_text: str) -> str:
    q = " ".join(input_text.lower().split())
    return "" if q in _PLAIN else q


def outputs_for(button: str, input_text: str, platform: str) -> tuple[str, ...] | None:
    """The canonical outputs a table row's Button means, or None for a name not known."""
    key = _norm(button)
    if key.endswith(" button") and key not in _NAMES[platform]:
        key = key[: -len(" button")]                     # "A Button", "Menu Button"
    if key in _STICKS:
        side = _STICKS[key]
        i = input_text.lower()
        return (_CLICK[side],) if any(w in i for w in _CLICKS) else _STICK[side]
    return _NAMES[platform].get(key)


# How a Button cell may say more than a button: "Hold L1", "R2 while aiming".
_LEADING = re.compile(r"^(hold|tap|double[- ]tap|double[- ]press|double[- ]click|press|click)\s+(.+)$",
                      re.IGNORECASE)
_TRAILING = re.compile(r"^(.+?)\s+((?:while|when|near|during)\s.+)$", re.IGNORECASE)
_ALTERNATIVES = re.compile(r"\s*/\s*|\s+or\s+", re.IGNORECASE)


def _one_button(cell: str, input_text: str, platform: str) -> tuple[tuple[str, ...], str] | None:
    """One button and anything said around it: ("left_1",), "hold" for "Hold L1"."""
    if (outs := outputs_for(cell, input_text, platform)) is not None:
        return outs, ""
    if m := _LEADING.match(cell):
        word = m.group(1).lower().replace("-", " ")
        if (outs := outputs_for(m.group(2), f"{input_text} {word}", platform)) is not None:
            return outs, "" if word in _PLAIN else word
    if m := _TRAILING.match(cell):
        if (one := _one_button(m.group(1), input_text, platform)) is not None:
            outs, said = one
            return outs, f"{said} {m.group(2)}".strip()
    return None


def resolve_button(cell: str, input_text: str, platform: str) -> list[tuple[tuple[str, ...], str]] | None:
    """What a Button cell presses: one entry per button it names ("L1 / R1", "L1 or R1"
    name two), each with anything the cell adds to the Input column ("hold", "while
    aiming"). None when any part is not a button, or is two pressed together."""
    if (one := _one_button(cell, input_text, platform)) is not None:
        return [one]
    parts = [p for p in _ALTERNATIVES.split(cell) if p.strip()]
    if len(parts) < 2:
        return None
    found = [_one_button(p, input_text, platform) for p in parts]
    return None if any(f is None for f in found) else found


def _platform(value: str) -> str | None:
    v = _norm(_clean(value))
    if "xbox" in v:
        return "xbox"
    if "playstation" in v or re.search(r"\bps ?\d?\b", v) or "dualsense" in v or "dualshock" in v:
        return "playstation"
    return None


def _label(rows: list[tuple[str, str]]) -> str:
    plain: list[str] = []
    extra: dict[str, list[str]] = {}
    for q, action in rows:
        bucket = plain if not q else extra.setdefault(q, [])
        if action not in bucket:
            bucket.append(action)
    if not plain and len(extra) == 1:
        (q, acts), = extra.items()
        return f"{' / '.join(acts)} ({q})"
    text = " / ".join(plain)
    if extra:
        more = "; ".join(f"{q}: {' / '.join(acts)}" for q, acts in extra.items())
        text = f"{text} ({more})" if text else more
    return text


def _titled(title: str) -> tuple[str, str] | None:
    """A title that names the console instead of a Platform line, as controls guides
    write them: "Valorant: PlayStation 5 Controller Commands" -> ("Valorant",
    "playstation"). None when the part after the last colon names no console."""
    head, sep, tail = title.rpartition(":")
    platform = _platform(tail) if sep else None
    if not platform or not head.strip():
        return None
    return head.strip(), platform


_NAMED_CONSOLE = re.compile(r"\b(xbox|playstation|ps ?\d)\b", re.IGNORECASE)
_CONSOLE_TAIL = re.compile(r"\s*\((?:ps ?\d|xbox)\)$", re.IGNORECASE)


def with_console(game: str, platform: str, said: str = "") -> str:
    """The list's name with its console on the end: "Apex Legends (PS5)", "Apex Legends
    (Xbox)". A name that already names a console is kept; PS4 only when the file says it."""
    if _NAMED_CONSOLE.search(game):
        return game
    if platform == "xbox":
        return f"{game} (Xbox)"
    return f"{game} (PS4)" if re.search(r"\b(ps ?4|playstation ?4)\b", said, re.IGNORECASE) else f"{game} (PS5)"


def bare_name(game: str) -> str:
    """The name without the console on the end: "Apex Legends (PS5)" -> "Apex Legends".
    Lists were stored under that name before the console was added (2026-12-18)."""
    return _CONSOLE_TAIL.sub("", game)


_PLATFORM_LINE = re.compile(r"^[*_\s]*platform[*_\s]*:[*_\s]*(.*)$", re.IGNORECASE)
_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*$")


def parse_game_list(text: str) -> GameList:
    """Read a game list; raises GameListError when it has no game, platform or modes."""
    lines = text.splitlines()
    game = next((_clean(m.group(2)) for ln in lines
                 if (m := _HEADING.match(ln.strip())) and len(m.group(1)) == 1), None)
    if not game:
        raise GameListError(Msg("game_no_name"))
    given = next((m.group(1).strip() for ln in lines if (m := _PLATFORM_LINE.match(ln.strip()))), None)
    platform = _platform(given) if given is not None else None
    titled_from = game
    if given is None and (titled := _titled(game)):
        game, platform = titled
    if platform is None:
        raise GameListError(Msg("game_no_platform", given=given or ""))
    # Lists for one game on both consoles sit side by side, and an upload replaces only
    # the list of the same name: so every list says its console, "<game> (Xbox)".
    game = with_console(game, platform, given if given is not None else titled_from)

    # mode name -> output -> [(qualifier, action)], and the rows with a name not known
    modes: dict[str, dict[str, list[tuple[str, str]]]] = {}
    unknown: list[tuple[int, str]] = []
    mode = None
    cols = None            # (button, input, action) column indexes of the table being read
    for n, raw in enumerate(lines, start=1):
        line = raw.strip()
        if m := _HEADING.match(line):
            mode = _mode_name(m.group(2)) if len(m.group(1)) == 2 else None
            cols = None
            continue
        if not line.startswith("|"):
            if line:
                cols = None                           # a table ends at the first other line
            continue
        cells = _cells(line)
        if cols is None:
            heads = [c.lower() for c in cells]
            if mode and "button" in heads and "action" in heads:
                cols = (heads.index("button"), heads.index("input") if "input" in heads else None,
                        heads.index("action"))
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue                                  # the |---|---| line
        b, i, a = cols
        button = cells[b] if b < len(cells) else ""
        action = cells[a] if a < len(cells) else ""
        how = cells[i] if i is not None and i < len(cells) else ""
        if not button or not action:
            continue
        found = resolve_button(button, how, platform)
        if found is None:
            unknown.append((n, button))
            continue
        acts = modes.setdefault(mode, {})
        for outs, said in found:
            q = "; ".join(x for x in (_qualifier(how), said) if x)
            for o in outs:
                if (q, action) not in acts.setdefault(o, []):
                    acts[o].append((q, action))

    if not modes:
        raise GameListError(Msg("game_no_modes"))
    for name in modes:
        if problem := unsafe_text(name):
            raise GameListError(Msg("game_mode_name_unsafe", mode=name, problem=problem))
    return GameList(
        game=game, platform=platform,
        modes=[(name, {o: _label(rows) for o, rows in acts.items()}) for name, acts in modes.items()],
        warnings=[Msg("game_unknown_button", line=n, button=b, platform=PLATFORMS[platform])
                  for n, b in unknown],
    )
