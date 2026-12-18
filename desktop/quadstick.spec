# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for the desktop build. One-folder (fast start, fewer antivirus
# false alarms); build.sh / build.ps1 zip the folder. Run from the repo root:
#   python -m PyInstaller --noconfirm --clean desktop/quadstick.spec \
#       --distpath desktop/dist --workpath desktop/build
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

HERE = Path(SPECPATH).resolve()
ROOT = HERE.parent
NAME = "QuadStick Profile Studio"

# core/ and api/ are editable installs, which PyInstaller's analysis cannot see
# through; point it at the source trees directly.
SRC = [str(ROOT / "core"), str(ROOT / "api")]
for path in SRC:
    if path not in sys.path:
        sys.path.insert(0, path)

datas = collect_data_files("qsprofile")      # keywords/*.txt, assets/*.webp, locales/*.json
datas += [
    (str(ROOT / "web" / "dist"), "web_dist"),
    (str(ROOT / "fixtures"), "fixtures"),
    (str(ROOT / "actions"), "actions"),
    (str(ROOT / "games"), "games"),                           # game lists (games/README.md)
    (str(ROOT / "api" / "alembic"), "alembic"),               # env.py + versions/, loaded by path
    (str(HERE / "locales"), "desktop_locales"),               # words.py: message boxes, drive refusals
]

# version.txt is written by build.sh / build.ps1 and is gitignored, so running
# this spec directly on a clean tree must still work: bundle it only if it is
# there, and fall back to "dev" for the bundle's version string.
VERSION_FILE = HERE / "version.txt"
APP_VERSION = "dev"
if VERSION_FILE.is_file():
    datas.append((str(VERSION_FILE), "."))
    first = (VERSION_FILE.read_text().splitlines() or [""])[0]
    APP_VERSION = first.partition("=")[2].strip() or "dev"

hiddenimports = collect_submodules("app") + [
    "sqlalchemy.dialects.sqlite", "sqlalchemy.dialects.sqlite.pysqlite",
    "uvicorn.loops.asyncio", "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.http.auto", "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan.off", "uvicorn.lifespan.on", "uvicorn.logging",
    "pydantic_settings", "openpyxl", "multipart", "python_multipart",
    "alembic.runtime.migration", "alembic.script", "alembic.command",
]
# The update check verifies https through the OS's own certificates (update.py): a
# frozen Python's default context looks for a file that only exists on the build machine.
ts_datas, ts_binaries, ts_hidden = collect_all("truststore")
datas += ts_datas
hiddenimports += ts_hidden

excludes = ["psycopg", "psycopg_binary", "psycopg_pool", "uvloop", "httptools",
            "playwright", "pytest", "tkinter", "_tkinter"]

icon = None
for candidate in ("icons/app.icns" if sys.platform == "darwin" else "icons/app.ico",):
    if (HERE / candidate).is_file():
        icon = str(HERE / candidate)

a = Analysis(
    [str(HERE / "launcher.py")],
    pathex=[str(HERE), *SRC],
    binaries=ts_binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=excludes,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name=NAME,
    console=False,                       # no terminal window; the launcher logs to a file
    icon=icon,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name=NAME)

# CFBundleVersion is the build number the Mac App Store wants to grow with every
# upload of a version; build_mas.sh passes the commit count. Otherwise the version.
import os
BUILD_NUMBER = os.environ.get("QS_BUILD_NUMBER") or APP_VERSION

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name=f"{NAME}.app",
        icon=icon,
        bundle_identifier="ai.myaccessibility.quadstickprofilestudio",
        info_plist={
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "12.0",
            "CFBundleShortVersionString": APP_VERSION,
            "CFBundleVersion": BUILD_NUMBER,
            # App Store Connect refuses a Mac build without a category, and asks about
            # encryption on every upload unless this says there is none (there is
            # none: the app talks only to itself over plain http on 127.0.0.1).
            "LSApplicationCategoryType": "public.app-category.utilities",
            "ITSAppUsesNonExemptEncryption": False,
            # The languages the app speaks (web/src/i18n, desktop/locales), so macOS says
            # its own words in them too: the Save and Open panels' buttons, and the
            # web view's navigator.languages. Without this an English-only bundle gets
            # English panels on a Spanish Mac. Apple's names: zh-Hans is zh-CN.
            "CFBundleLocalizations": ["en", "es", "fr", "de", "pt-BR", "ja", "zh-Hans", "ko"],
            "CFBundleDevelopmentRegion": "en",
        },
    )
