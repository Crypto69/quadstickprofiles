# dmgbuild settings for the macOS disk image (desktop/make_dmg.sh runs it):
#   python -m dmgbuild -s desktop/dmg/settings.py -D app=<path to the .app> -D here=desktop/dmg \
#       "QuadStick Profile Studio" out.dmg
# The window: the app on the left, a link to /Applications on the right, on
# background.png (make_background.py draws it from the numbers below).
import os

app = defines["app"]                          # noqa: F821  (dmgbuild provides `defines`)
here = defines.get("here", ".")               # noqa: F821  this folder (not needed to read the layout)

files = [app]
symlinks = {"Applications": "/Applications"}

format = "ULMO"                               # lzma: the smallest download; macOS 10.15+ (the app needs 12)
size = None                                   # as big as its contents

# The height includes the title bar. The icons and their names end near y = 285
# of what is left, so a Finder that also shows a tab bar and a path bar (about
# 80 px more) still fits them. On a Mac set to show hidden files (Cmd+Shift+.)
# the image's own three (.DS_Store, .background.tiff, .VolumeIcon.icns) appear
# in a row below, with a scroll bar; they are deliberately not given a place
# here, because any place inside the window would put them on the picture.
window_rect = ((240, 160), (660, 440))
icon_size = 128
text_size = 13
icon_locations = {
    os.path.basename(app): (170, 190),
    "Applications": (490, 190),
}
background = os.path.join(here, "background.png")
icon = os.path.join(here, "..", "icons", "app.icns")      # the mounted volume's own icon

default_view = "icon-view"
show_icon_preview = False
show_status_bar = False
show_tab_view = False
show_toolbar = False
show_pathbar = False
show_sidebar = False
include_icon_view_settings = True
include_list_view_settings = False
arrange_by = None
label_pos = "bottom"
