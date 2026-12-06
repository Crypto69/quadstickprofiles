#!/bin/sh
# Prove the update feature end to end without GitHub: run a desktop build (or the
# launcher from a checkout) with --update-check and a made-up release feed that
# offers <file> as version 99.0, and see the app find it, download it, check it and
# call it ready. Nothing is opened (QS_UPDATE_OPEN=0), and everything happens in a
# throwaway home folder.
#
#   sh scripts/update_check.sh desktop/dist/QuadStickProfileStudio-1.29-macos-arm64.dmg \
#        "desktop/dist/QuadStick Profile Studio.app/Contents/MacOS/QuadStick Profile Studio"
#   sh scripts/update_check.sh desktop/dist/QuadStickProfileStudio-1.29-windows-x64.zip \
#        "desktop/dist/QuadStick Profile Studio/QuadStick Profile Studio.exe"
#   sh scripts/update_check.sh <file> .venv/bin/python desktop/launcher.py
#
# <file> must end the way this computer's release file does (-macos-arm64.dmg,
# -windows-x64.zip). A signed macOS app only accepts a disk image signed by its own
# Developer ID team, so this is also the check that the app and the disk image of
# one build belong together. Then the ways it must refuse: a file that does not
# match the release's SHA-256, and (signed macOS app only) a disk image that is not
# signed. Last, QS_UPDATE_FEED=off turns it all off.
# Used by release.yml after each desktop build. Needs `python` for reading JSON.
set -e
[ $# -ge 2 ] || { echo "usage: $0 <release file> <command...>"; exit 2; }
asset="$1"; shift
[ -f "$asset" ] || { echo "no such file: $asset"; exit 2; }
home="${TMPDIR:-/tmp}"; home="${home%/}/qs-update-check-$$"
rm -rf "$home"; mkdir -p "$home"

win=""
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) win=1 ;; esac
native() { if [ -n "$win" ]; then cygpath -m "$1"; else printf '%s' "$1"; fi; }
sha() { if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi; }

asset="$(cd "$(dirname "$asset")" && pwd)/$(basename "$asset")"
name="$(basename "$asset")"

feed() {  # feed <feed file> <sha256> <path of the release file>
  size=$(wc -c < "$3" | tr -d ' ')
  cat > "$1" <<EOF
{"tag_name": "v99.0", "draft": false, "prerelease": false,
 "html_url": "https://github.com/Crypto69/quadstickprofiles/releases/tag/v99.0",
 "body": "## What's new in 99.0\n\n- **A made-up release** for \`scripts/update_check.sh\`.\n\n## Run it\n\nUnzip and open.\n",
 "assets": [{"name": "$name", "size": $size, "digest": "sha256:$2",
             "browser_download_url": "$(native "$3")"}]}
EOF
}

fail=0
ok()  { echo "ok   $1"; }
bad() { echo "FAIL $1"; fail=1; }

run() {  # run <label> <feed or "off"> <command...>: one --update-check, state in $home/<label>.json
  label="$1"; f="$2"; shift 2
  mkdir -p "$home/$label"
  if [ "$f" = off ]; then feedvar=off; else feedvar="$(native "$f")"; fi
  QS_DESKTOP_HOME="$(native "$home/$label")" QS_UPDATE_FEED="$feedvar" QS_UPDATE_OPEN=0 \
    "$@" --update-check > "$home/$label.out" 2>&1 || true
  # also printed, but the windowed Windows build has no console to print to
  cp "$home/$label/logs/update-check.json" "$home/$label.json" 2>/dev/null || echo '{}' > "$home/$label.json"
}

field() {  # field <label> <key>
  python -c 'import json,sys; print(json.load(open(sys.argv[1])).get(sys.argv[2], ""))' "$home/$1.json" "$2" 2>/dev/null
}

show() {  # show <label>: what the app said, for a failure
  echo "--- $1"; cat "$home/$1.out" 2>/dev/null; cat "$home/$1/logs/launcher.log" 2>/dev/null
}

# ---- 1. the real file: found, downloaded, checked, ready
feed "$home/good-feed.json" "$(sha "$asset")" "$asset"
run good "$home/good-feed.json" "$@"
st="$(field good status)"
if [ "$st" = ready ]; then
  got="$home/good/data/updates/$name"          # a throwaway home keeps it out of Downloads
  if [ -f "$got" ] && [ "$(sha "$got")" = "$(sha "$asset")" ]; then
    ok "found 99.0 (this copy is $(field good current)), downloaded, checked and ready"
  else
    bad "ready, but the file at '$got' is missing or different"
  fi
else
  bad "the real file ended as '$st': $(field good message)"; show good
fi
notes="$(field good notes)"
case "$notes" in
  *"A made-up release"*) case "$notes" in *"Unzip and open"*) bad "release notes include the install part" ;;
                                          *) ok "release notes: the 'What's new' part only" ;; esac ;;
  *) bad "release notes are missing: '$notes'" ;;
esac
signed=""
if grep -q "signature ok" "$home/good/logs/launcher.log" 2>/dev/null; then
  signed=1; ok "the disk image's signature matches this app's Developer ID team"
else
  echo "note the signature was not checked (unsigned app, a checkout, or not macOS)"
fi

# ---- 2. a file that is not the one the release names
feed "$home/wrong-feed.json" "0000000000000000000000000000000000000000000000000000000000000000" "$asset"
run wrong "$home/wrong-feed.json" "$@"
st="$(field wrong status)"
if [ "$st" = error ] && [ -z "$(ls "$home/wrong/data/updates" 2>/dev/null)" ]; then
  ok "a download that does not match its SHA-256 is refused and removed"
else
  bad "a download with the wrong SHA-256 ended as '$st'"; show wrong
fi

# ---- 3. signed macOS app: an unsigned disk image with the right SHA-256
if [ -n "$signed" ]; then
  # a small disk image of our own making, under the release file's name
  # (a signature cannot be taken off a disk image: codesign refuses)
  plain="$home/plain/$name"; mkdir -p "$home/plain/src"
  echo "not the app" > "$home/plain/src/readme.txt"
  hdiutil create -quiet -srcfolder "$home/plain/src" -volname "QuadStick Profile Studio" -format UDZO "$plain"
  feed "$home/unsigned-feed.json" "$(sha "$plain")" "$plain"
  run unsigned "$home/unsigned-feed.json" "$@"
  st="$(field unsigned status)"
  if [ "$st" = error ] && [ -z "$(ls "$home/unsigned/data/updates" 2>/dev/null)" ]; then
    ok "an unsigned disk image is refused and removed"
  else
    bad "an unsigned disk image ended as '$st'"; show unsigned
  fi
fi

# ---- 4. the off switch
run off off "$@"
if [ "$(field off enabled)" = False ] && [ "$(field off status)" = idle ]; then
  ok "QS_UPDATE_FEED=off turns the update check off"
else
  bad "QS_UPDATE_FEED=off did not turn it off"; show off
fi

if [ $fail -ne 0 ]; then
  echo "update check FAILED (files kept in $home)"; exit 1
fi
rm -rf "$home"
echo "update check passed"
