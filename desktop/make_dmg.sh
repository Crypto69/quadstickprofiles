#!/bin/sh
# Pack the macOS app into a disk image whose window says "drag me to
# Applications": the app, a link to /Applications, and the picture in desktop/dmg/
# behind them. This is the file the in-app update downloads and opens
# (desktop/update.py), and the Mac download on the release page.
#
#   sh desktop/make_dmg.sh "desktop/dist/QuadStick Profile Studio.app" \
#       desktop/dist/QuadStickProfileStudio-1.29-macos-arm64.dmg
#
# Needs dmgbuild (desktop/requirements.txt). It writes the window layout into the
# image directly, so it works on a build machine with nobody logged in (the usual
# AppleScript-and-Finder way does not). Not signed here: sign the result with
# `sh desktop/sign.sh <dmg>`; a signed app only accepts a disk image signed by the
# same Developer ID team. Make it from the app *after* it is notarised and stapled
# (notarize.sh does, given a third argument), so the copy inside opens offline.
set -eu
APP="$1"; OUT="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"
[ -d "$APP" ] || { echo "make_dmg.sh: no app at $APP" >&2; exit 1; }
rm -f "$OUT"
python -m dmgbuild -s "$HERE/dmg/settings.py" -D app="$APP" -D here="$HERE/dmg" \
  "QuadStick Profile Studio" "$OUT"
hdiutil verify -quiet "$OUT"
echo "make_dmg.sh: built $OUT ($(du -m "$OUT" | cut -f1) MB)"
