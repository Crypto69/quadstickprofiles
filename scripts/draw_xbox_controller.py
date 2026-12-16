"""Draw the Xbox controller for the editor's controller tab: web/src/assets/xbox-controller.svg.

The app's own drawing, in the style of the PS5 one (assets/ps5-controller.webp): the
controller in the middle, a rounded label for every button at the end of a green
leader line. Same 880 x 608 canvas, so web/src/device/pad.ts places its click spots
with the same pixel coordinates. No logos: the Xbox button is drawn as a plain disc.

    python scripts/draw_xbox_controller.py          # rewrites the SVG
"""
import re
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "web" / "src" / "assets" / "xbox-controller.svg"

W, H = 880, 608
LINE = "#4f8a24"      # the PS5 drawing's leader lines, after they went green
GLOW = "#8acb51"
INK = "#1d1814"
FONT = "'Arial Rounded MT Bold', 'Helvetica Neue', Arial, sans-serif"

# --- the controller --------------------------------------------------------------
BODY = (
    "M440,178 C390,176 330,172 300,174 C262,178 240,196 228,222 "
    "C210,262 186,330 180,388 C174,440 185,500 214,520 C240,535 268,520 290,495 "
    "C320,462 370,452 440,452 C510,452 560,462 590,495 C612,520 640,535 666,520 "
    "C695,500 706,440 700,388 C694,330 670,262 652,222 C640,196 618,178 580,174 "
    "C550,172 490,176 440,178 Z"
)


def poly(pts):
    return "M" + " L".join(f"{x},{y}" for x, y in pts) + " Z"


# trigger (behind) and bumper (on the top edge), left side; the right is mirrored
TRIGGER_L = "M262,180 C270,148 300,130 334,132 C350,133 358,148 356,168 C330,168 296,172 262,186 Z"
BUMPER_L = "M222,214 C236,186 272,166 322,160 C344,158 362,160 370,166 L368,182 C320,180 270,190 236,226 Z"


def mirror_path(d):
    """The same path, flipped left to right: every x becomes W - x."""
    out, is_x = [], True
    for t in re.findall(r"[A-Za-z]|-?\d+(?:\.\d+)?", d):
        if t.isalpha():
            out.append(t)
            is_x = True
            continue
        out.append(f"{W - float(t):g}" if is_x else t)
        out.append("," if is_x else " ")
        is_x = not is_x
    return "".join(out).strip()


LSTICK, RSTICK = (296, 277), (521, 365)
DPAD = (351, 365)
ABXY = {"Y": ((575, 240), "#f2c200"), "B": ((611, 276), "#e5463d"),
        "A": ((575, 312), "#56b836"), "X": ((539, 276), "#3a8fe0")}
VIEW, MENU, SHARE, GUIDE = (400, 271), (477, 271), (440, 305), (440, 217)


def stick(c):
    x, y = c
    return (f'<circle cx="{x}" cy="{y}" r="39" fill="#161719" stroke="#08090a" stroke-width="3"/>'
            f'<circle cx="{x}" cy="{y}" r="28" fill="url(#cap)" stroke="#0b0b0c" stroke-width="2"/>'
            f'<circle cx="{x}" cy="{y}" r="19" fill="none" stroke="#45484d" stroke-width="2"/>')


def dpad(c):
    x, y = c
    a, b = 12, 32
    cross = [(x - a, y - b), (x + a, y - b), (x + a, y - a), (x + b, y - a), (x + b, y + a),
             (x + a, y + a), (x + a, y + b), (x - a, y + b), (x - a, y + a), (x - b, y + a),
             (x - b, y - a), (x - a, y - a)]
    return (f'<circle cx="{x}" cy="{y}" r="43" fill="#161719" stroke="#08090a" stroke-width="3"/>'
            f'<path d="{poly(cross)}" fill="#3b3e43" stroke="#0b0b0c" stroke-width="2.5" '
            f'stroke-linejoin="round"/>')


def face(letter):
    (x, y), colour = ABXY[letter]
    return (f'<circle cx="{x}" cy="{y}" r="17" fill="#141517" stroke="#050506" stroke-width="2.5"/>'
            f'<text x="{x}" y="{y + 7}" text-anchor="middle" font-family="{FONT}" '
            f'font-weight="700" font-size="20" fill="{colour}">{letter}</text>')


def small_button(c, icon):
    x, y = c
    return (f'<circle cx="{x}" cy="{y}" r="13" fill="#1b1c1f" stroke="#060607" stroke-width="2"/>'
            + icon(x, y, "#c9ccd1", 1.4))


def view_icon(x, y, col, w):
    return (f'<rect x="{x - 5}" y="{y - 4}" width="7" height="6" rx="1" fill="none" stroke="{col}" stroke-width="{w}"/>'
            f'<rect x="{x - 2}" y="{y - 1}" width="7" height="6" rx="1" fill="none" stroke="{col}" stroke-width="{w}"/>')


def menu_icon(x, y, col, w):
    return "".join(f'<line x1="{x - 5}" y1="{y + d}" x2="{x + 5}" y2="{y + d}" stroke="{col}" '
                   f'stroke-width="{w}" stroke-linecap="round"/>' for d in (-3.5, 0, 3.5))


def share_icon(x, y, col, w):
    return (f'<path d="M{x - 5},{y} L{x - 5},{y + 4} L{x + 5},{y + 4} L{x + 5},{y}" fill="none" '
            f'stroke="{col}" stroke-width="{w}" stroke-linejoin="round"/>'
            f'<path d="M{x},{y + 1.5} L{x},{y - 5} M{x - 3},{y - 2} L{x},{y - 5} L{x + 3},{y - 2}" '
            f'fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')


def guide(c):
    x, y = c
    return (f'<circle cx="{x}" cy="{y}" r="21" fill="#d7dadd" stroke="#060607" stroke-width="2.5"/>'
            f'<circle cx="{x}" cy="{y}" r="15" fill="#f4f5f6" stroke="#a9adb2" stroke-width="1.5"/>')


# --- the labels ------------------------------------------------------------------
def pill(c, text=None, icon=None, w=46, h=34, arrow=False):
    """A label like the PS5 drawing's: a pale rounded key with a dark rim."""
    x, y = c
    out = []
    if arrow:   # "click the stick in", as on the PS5 drawing's L3
        out.append(f'<path d="M{x - 9},{y - h / 2 - 15} L{x + 9},{y - h / 2 - 15} L{x + 9},{y - h / 2 - 9} '
                   f'L{x + 13},{y - h / 2 - 9} L{x},{y - h / 2 + 1} L{x - 13},{y - h / 2 - 9} '
                   f'L{x - 9},{y - h / 2 - 9} Z" fill="#8fa8f0" stroke="#3c56b4" stroke-width="1.5" '
                   f'stroke-linejoin="round"/>')
    out.append(f'<rect x="{x - w / 2}" y="{y - h / 2}" width="{w}" height="{h}" rx="{min(h, w) / 2}" '
               f'fill="url(#key)" stroke="#0c0900" stroke-width="2.5"/>')
    if text:
        size = 19 if len(text) <= 2 else 15
        out.append(f'<text x="{x}" y="{y + size * 0.36}" text-anchor="middle" font-family="{FONT}" '
                   f'font-weight="700" font-size="{size}" fill="{INK}">{text}</text>')
    if icon:
        out.append(icon(x, y))
    return f'<g filter="url(#halo)">{"".join(out)}</g>'


def leader(points, dot):
    d = "M" + " L".join(f"{x},{y}" for x, y in points)
    x, y = dot
    return (f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="2" stroke-linejoin="round" '
            f'filter="url(#halo)"/>'
            f'<circle cx="{x}" cy="{y}" r="4" fill="#fff"/><circle cx="{x}" cy="{y}" r="3" fill="{LINE}"/>')


def big(icon):
    def draw(x, y):
        return f'<g transform="translate({x} {y}) scale(1.6) translate({-x} {-y})">{icon(x, y, INK, 1.6)}</g>'
    return draw


def dpad_keys(c, gap=7, length=22, width=18):
    """The D-pad label: four separate keys pointing at the centre, with clear gaps,
    so each direction reads (and is clicked) as its own button."""
    cx, cy = c
    out = []
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        px, py = -dy, dx
        sh = width / 2
        tip = (cx + dx * gap, cy + dy * gap)
        pts = [tip,
               (tip[0] + dx * sh + px * sh, tip[1] + dy * sh + py * sh),
               (cx + dx * (gap + length) + px * sh, cy + dy * (gap + length) + py * sh),
               (cx + dx * (gap + length) - px * sh, cy + dy * (gap + length) - py * sh),
               (tip[0] + dx * sh - px * sh, tip[1] + dy * sh - py * sh)]
        out.append(f'<path d="{poly(pts)}" fill="url(#key)" stroke="#0c0900" stroke-width="2.5" '
                   f'stroke-linejoin="round"/>')
    return f'<g filter="url(#halo)">{"".join(out)}</g>'


def guide_icon(x, y):
    return (f'<circle cx="{x}" cy="{y}" r="9" fill="none" stroke="{INK}" stroke-width="2.5"/>'
            f'<circle cx="{x}" cy="{y}" r="3.5" fill="{INK}"/>')


# Label positions. Keep in step with XBOX_PARTS in web/src/device/pad.ts.
LABELS = {
    "lt": (35, 118), "lb": (35, 170), "l3": (35, 277), "lstick": (90, 277),
    "view": (330, 60), "guide": (440, 60), "menu": (550, 60),
    "rt": (845, 118), "rb": (845, 170),
    "y": (845, 228), "b": (845, 282), "a": (845, 336), "x": (845, 390),
    "dpad": (351, 567), "share": (440, 567), "rstick": (521, 567), "r3": (576, 567),
}


def svg():
    L = LABELS
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        "<defs>",
        '<linearGradient id="shell" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#43464b"/><stop offset="1" stop-color="#25272a"/></linearGradient>',
        '<linearGradient id="cap" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#3d4045"/><stop offset="1" stop-color="#202225"/></linearGradient>',
        '<linearGradient id="key" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#fbf3ec"/><stop offset="0.55" stop-color="#e3d6ce"/>'
        '<stop offset="1" stop-color="#b3a69d"/></linearGradient>',
        # the soft green halo the PS5 labels have, kept as faint as theirs
        # userSpaceOnUse: a straight line has a zero-height box, which would clip it away
        f'<filter id="halo" filterUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
        f'<feMorphology in="SourceAlpha" operator="dilate" radius="1.5" result="fat"/>'
        f'<feGaussianBlur in="fat" stdDeviation="3.5" result="blur"/>'
        f'<feFlood flood-color="{GLOW}" flood-opacity="0.45"/>'
        f'<feComposite in2="blur" operator="in" result="glow"/>'
        f'<feMerge><feMergeNode in="glow"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
        "</defs>",
        # triggers behind, then bumpers, then the body over them
        f'<path d="{TRIGGER_L}" fill="#1b1c1f" stroke="#060607" stroke-width="3" filter="url(#halo)"/>',
        f'<path d="{mirror_path(TRIGGER_L)}" fill="#1b1c1f" stroke="#060607" stroke-width="3" filter="url(#halo)"/>',
        f'<path d="{BUMPER_L}" fill="#2b2d31" stroke="#060607" stroke-width="3"/>',
        f'<path d="{mirror_path(BUMPER_L)}" fill="#2b2d31" stroke="#060607" stroke-width="3"/>',
        f'<path d="{BODY}" fill="url(#shell)" stroke="#060607" stroke-width="3.5" filter="url(#halo)"/>',
        stick(LSTICK), stick(RSTICK), dpad(DPAD),
        *(face(k) for k in "YBAX"),
        small_button(VIEW, view_icon), small_button(MENU, menu_icon), small_button(SHARE, share_icon),
        guide(GUIDE),
        # leader lines: from the button out to its label
        leader([(60, 118), (250, 118), (312, 140)], (315, 142)),                     # LT
        leader([(60, 170), (240, 170), (258, 179)], (261, 181)),                     # LB
        leader([(113, 277), (LSTICK[0], 277)], LSTICK),                              # left stick
        leader([(355, 60), (VIEW[0], 60), (VIEW[0], VIEW[1] - 14)], (VIEW[0], VIEW[1] - 14)),
        leader([(440, 78), (440, GUIDE[1] - 22)], (440, GUIDE[1] - 22)),
        leader([(525, 60), (MENU[0], 60), (MENU[0], MENU[1] - 14)], (MENU[0], MENU[1] - 14)),
        leader([(820, 118), (630, 118), (568, 140)], (565, 142)),                    # RT
        leader([(820, 170), (640, 170), (622, 179)], (619, 181)),                    # RB
        leader([(820, 228), (612, 228), (592, 236)], (590, 237)),                    # Y
        leader([(820, 282), (640, 282), (629, 278)], (627, 278)),                    # B
        leader([(820, 336), (610, 336), (590, 322)], (588, 321)),                    # A
        leader([(820, 390), (620, 390), (552, 334), (541, 296)], (540, 293)),        # X
        leader([(DPAD[0], 533), (DPAD[0], DPAD[1] + 46)], (DPAD[0], DPAD[1] + 43)),  # D-pad
        leader([(440, 550), (440, SHARE[1] + 15)], (440, SHARE[1] + 13)),            # Share
        leader([(RSTICK[0], 550), (RSTICK[0], RSTICK[1])], RSTICK),                  # right stick
        # the labels themselves, over the lines
        pill(L["lt"], "LT"), pill(L["lb"], "LB"),
        pill(L["l3"], "L", arrow=True, w=40), pill(L["lstick"], "L", w=40),
        pill(L["view"], icon=big(view_icon)), pill(L["guide"], icon=guide_icon),
        pill(L["menu"], icon=big(menu_icon)),
        pill(L["rt"], "RT"), pill(L["rb"], "RB"),
        pill(L["y"], "Y", w=36), pill(L["b"], "B", w=36), pill(L["a"], "A", w=36), pill(L["x"], "X", w=36),
        dpad_keys(L["dpad"]), pill(L["share"], icon=big(share_icon)),
        pill(L["rstick"], "R", w=40), pill(L["r3"], "R", arrow=True, w=40),
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    OUT.write_text(svg(), encoding="utf-8")
    print("wrote", OUT)
