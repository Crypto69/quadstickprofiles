"""Draw the picture behind the icons in the disk image's window.

    python desktop/dmg/make_background.py      (needs Pillow; run from the repo root
                                               after `npm ci` in web/ for the font)

Outputs (committed, so a build needs neither Pillow nor the font):
  desktop/dmg/background.png       660 x 600, what settings.py names
  desktop/dmg/background@2x.png    the same at twice the size; dmgbuild finds it by
                                   its name and folds both into one image

The picture is taller than the window on purpose. Finder pins it top left at its own
size and paints white where it ends, and how much of the window is left for it
depends on the Mac (the title bar's height by macOS version, a tab bar or a path bar
if the user shows them). Everything that matters is in the top 300 px.

The window shows the app on the left and the Applications folder on the right (the
positions are in settings.py, read here so the two cannot drift), an arrow between
them, and a plate under each icon. The plates matter: Finder writes the file names
in black or white by the Mac's light or dark mode, not by this picture, so on a
light background white names would vanish. A mid-tone plate reads under both.

The palette and the type are the app's own (web/src/styles/tokens.css, Atkinson
Hyperlegible from web/node_modules).
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FONTS = ROOT / "web/node_modules/@fontsource/atkinson-hyperlegible/files"
SCALE = 4                                    # drawn large, scaled down: smooth edges

PAPER = (244, 244, 241)                      # --paper-sunk
DOT = (207, 207, 201)                        # --line
INK = (29, 29, 27)                           # --ink
INK_SOFT = (85, 85, 79)                      # --ink-soft
MODE = (31, 79, 191)                         # --mode
MODE_SOFT = (232, 237, 251)                  # --mode-soft
PLATE = (128, 128, 122)                      # mid-tone: black and white names both read

APP = "QuadStick Profile Studio.app"
settings = {}
exec((HERE / "settings.py").read_text(), {"defines": {"app": APP}}, settings)
W = settings["window_rect"][1][0]
H = 600
ICON = settings["icon_size"]
(AX, AY), (BX, BY) = (settings["icon_locations"][k] for k in (APP, "Applications"))


def font(size, bold=True):
    try:
        return ImageFont.truetype(
            str(FONTS / f"atkinson-hyperlegible-latin-{700 if bold else 400}-normal.woff"), size * SCALE)
    except OSError:
        return ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", size * SCALE,
                                  index=1 if bold else 0)


def spaced(draw, xy, text, fnt, fill, tracking=0.0, centre=False):
    """Text with letter spacing (Pillow has none of its own). Returns its width."""
    widths = [draw.textlength(c, font=fnt) for c in text]
    total = sum(widths) + tracking * SCALE * (len(text) - 1)
    x, y = xy[0] * SCALE, xy[1] * SCALE
    if centre:
        x -= total / 2
    for c, w in zip(text, widths):
        draw.text((x, y), c, font=fnt, fill=fill)
        x += w + tracking * SCALE
    return total / SCALE


def draw():
    img = Image.new("RGB", (W * SCALE, H * SCALE), PAPER)
    d = ImageDraw.Draw(img)
    s = SCALE

    # a quiet dot grid
    for x in range(10, W, 20):
        for y in range(10, H, 20):
            d.ellipse([(x - 0.8) * s, (y - 0.8) * s, (x + 0.8) * s, (y + 0.8) * s], fill=DOT)

    # the name, as in the app's header
    x = 30
    x += spaced(d, (x, 24), "QuadStick", font(22), INK) + 7
    spaced(d, (x, 24), "Profile Studio", font(22, bold=False), INK_SOFT)

    # a soft disc behind each icon
    r = ICON // 2 + 10
    for cx, cy in ((AX, AY), (BX, BY)):
        d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], fill=MODE_SOFT)

    # the arrow, and what to do
    x0, x1 = AX + r + 18, BX - r - 18
    d.line([(x0 * s, AY * s), ((x1 - 10) * s, AY * s)], fill=MODE, width=4 * s)
    d.polygon([((x1 - 16) * s, (AY - 10) * s), ((x1 - 16) * s, (AY + 10) * s), (x1 * s, AY * s)],
              fill=MODE)
    spaced(d, ((x0 + x1) / 2, AY - 34), "DRAG TO", font(12), MODE, 1.6, centre=True)
    spaced(d, ((x0 + x1) / 2, AY + 16), "INSTALL", font(12), MODE, 1.6, centre=True)

    # the plate behind each file name (Finder centres the name under the icon). The
    # app's is wide enough for "QuadStick Profile Studio.app" on one line, as it
    # shows on a Mac set to show every file name extension.
    top = AY + ICON // 2 + 4
    for cx, half in ((AX, 96), (BX, 62)):
        d.rounded_rectangle([(cx - half) * s, top * s, (cx + half) * s, (top + 24) * s],
                            radius=7 * s, fill=PLATE)
    return img


if __name__ == "__main__":
    big = draw()
    big.resize((W * 2, H * 2), Image.LANCZOS).save(HERE / "background@2x.png", optimize=True)
    big.resize((W, H), Image.LANCZOS).save(HERE / "background.png", optimize=True)
    print("wrote", HERE / "background.png", "and", HERE / "background@2x.png")
