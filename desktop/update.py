"""Is there a newer release, and if so fetch it and hand it to the user.

The desktop app asks GitHub for the latest release of this repo a few seconds after
it starts (and every 12 hours while it stays open). A newer version shows an
"Update to x.y" button in the header. Pressing it downloads the file for this
computer, checks it, and opens it:

  macOS    the .dmg, in the app's own data folder. Checked against the SHA-256
           GitHub publishes for the file and against this copy's own Developer ID
           team, then opened: the user drags the app onto Applications.
  Windows  the .zip, in the Downloads folder. Checked against the SHA-256, then
           shown in Explorer.

Nothing is installed or replaced by the app itself, and nothing about the user is
sent: the check is one plain GET of the public release feed.

The web page reaches this through DesktopApi (window.pywebview.api: update_state,
update_check, update_download, update_cancel), so there are no HTTP routes for
another web page to call. `python desktop/launcher.py --update-check` runs the whole
thing once without a window (scripts/update_check.sh).

Off, all of it, in: the Mac App Store and Microsoft Store builds (the stores update
the app themselves), a run from a checkout, and the Docker build (it has no desktop/).

Environment:
  QS_UPDATE_FEED   `off` = never check. A path or URL = read the release from there
                   instead of GitHub (scripts/update_check.sh; its file may then come
                   from anywhere, and is still checked the same way). Also turns the
                   check on in a run from a checkout.
  QS_UPDATE_OPEN   `0` = download and check, but do not open the result.
  QS_UPDATE_TEAM   require this Developer ID team on the disk image (default: the
                   team that signed this copy).
"""
import hashlib
import json
import logging
import os
import platform
import re
import shutil
import ssl
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

from host_os import IS_MAC, IS_WINDOWS

log = logging.getLogger("desktop.update")

APP_NAME = "QuadStick Profile Studio"
REPO = "Crypto69/quadstickprofiles"
FEED_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
DOWNLOAD_PREFIX = f"https://github.com/{REPO}/releases/download/"
RELEASES_PAGE = f"https://github.com/{REPO}/releases/latest"

FIRST_CHECK_SECONDS = 4.0            # after the window is up: let the page load first
RECHECK_SECONDS = 12 * 3600
CHUNK = 256 * 1024

BUSY = ("checking", "downloading", "verifying")
APPMODEL_ERROR_NO_PACKAGE = 15700


class UpdateError(Exception):
    """Something the user is told, in a sentence."""


class OpenFailed(UpdateError):
    """The download is good and stays where it is; only opening it failed."""


# ------------------------------------------------------------------------ the switch
def _feed_setting() -> str:
    return os.environ.get("QS_UPDATE_FEED", "").strip()


def _in_windows_package() -> bool:
    """Running from an MSIX package (the Microsoft Store build). Asked of Windows
    itself, so the Store build needs no marker of its own: it is the same folder as
    the zip, packed by make_msix.ps1."""
    if not IS_WINDOWS:
        return False
    try:
        import ctypes
        length = ctypes.c_uint32(0)
        rc = ctypes.windll.kernel32.GetCurrentPackageFullName(ctypes.byref(length), None)
        return rc != APPMODEL_ERROR_NO_PACKAGE
    except Exception:                                    # older Windows: no packages at all
        return False


def why_off() -> str | None:
    """Why this copy does not look for updates, or None when it does. The one switch:
    with a reason here there is no check, no button and no menu entry."""
    feed = _feed_setting()
    if feed.lower() == "off":
        return "QS_UPDATE_FEED=off"
    if IS_MAC:
        import mac_native
        if mac_native.SANDBOXED:
            return "the Mac App Store build (the App Store updates it)"
    if _in_windows_package():
        return "the Microsoft Store build (the Store updates it)"
    if not feed and not getattr(sys, "frozen", False):
        return "a run from a checkout (git pull updates it)"
    return None


# --------------------------------------------------------------------------- versions
def parse_version(text: str):
    """'v1.28' -> (1, 28). None for anything that does not start with numbers."""
    m = re.match(r"\s*v?(\d+(?:\.\d+)*)", text or "")
    return tuple(int(p) for p in m.group(1).split(".")) if m else None


def is_newer(latest: str, current: str) -> bool:
    a, b = parse_version(latest), parse_version(current)
    if a is None or b is None:
        return False
    n = max(len(a), len(b))
    return a + (0,) * (n - len(a)) > b + (0,) * (n - len(b))


def asset_suffix():
    """How this computer's file ends in a release, or None when there is none. These
    endings are a promise to every copy already installed: never change them."""
    if IS_MAC:
        arch = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x86_64"
        return f"-macos-{arch}.dmg"
    if IS_WINDOWS:
        return "-windows-x64.zip"
    return None


def pick_asset(assets, suffix):
    for a in assets or []:
        name = a.get("name") or ""
        if suffix and name.endswith(suffix) and a.get("browser_download_url"):
            digest = a.get("digest") or ""
            return {"name": Path(name).name, "url": a["browser_download_url"],
                    "size": int(a.get("size") or 0),
                    "sha256": digest[7:].lower() if digest.startswith("sha256:") else ""}
    return None


def release_notes(body: str) -> str:
    """The part of the release text that says what changed: the "What's new in ..."
    section release.yml writes from CHANGELOG.md (or a "New in ..." one), else all
    of it. The rest of the release text is how to install."""
    body = (body or "").replace("\r\n", "\n").strip()
    m = re.search(r"^##\s+(?:What['’]s new|New) in[^\n]*\n(.*?)(?=^##\s|\Z)",
                  body, re.S | re.M | re.I)
    return (m.group(1) if m else body).strip()


# ---------------------------------------------------------------------------- network
class _HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.lower().startswith("https://"):
            raise urllib.error.URLError(f"redirected to a page that is not https ({newurl})")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open_url(url: str, strict: bool, timeout: float = 30.0):
    """A response for `url`. TLS trust comes from the operating system (truststore):
    a frozen Python has no certificate file of its own, so the default context fails
    on every user's machine and works on the one that built it."""
    try:
        import truststore
        ctx = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except Exception:                                    # not installed: Python's own
        ctx = ssl.create_default_context()
    handlers = [urllib.request.HTTPSHandler(context=ctx)]
    if strict:
        handlers.append(_HttpsOnly())
    req = urllib.request.Request(url, headers={
        "User-Agent": "QuadStickProfileStudio-desktop",  # GitHub's API refuses requests without one
        "Accept": "application/vnd.github+json, application/octet-stream;q=0.9, */*;q=0.5"})
    return urllib.request.build_opener(*handlers).open(req, timeout=timeout)


def _as_url(where: str) -> str:
    """A feed or file given as a plain path (the check script) -> a file: URL."""
    return where if re.match(r"^[a-z][a-z0-9+.-]+://", where, re.I) else Path(where).resolve().as_uri()


def _why(e: BaseException) -> str:
    """A reason for a failed request, short enough for the dialog."""
    if isinstance(e, urllib.error.HTTPError):
        if e.code in (403, 429):
            return "GitHub is limiting requests from this network for now"
        return f"the server answered {e.code}"
    if isinstance(e, urllib.error.URLError):
        reason = e.reason
        if isinstance(reason, ssl.SSLError):
            return "the secure connection could not be checked"
        return "there is no connection to the internet" if isinstance(reason, OSError) else str(reason)
    if isinstance(e, TimeoutError):
        return "the connection timed out"
    if isinstance(e, OSError) and getattr(e, "errno", None) == 28:
        return "the disk is full"
    if isinstance(e, OSError):
        return e.strerror or str(e)
    return str(e) or type(e).__name__


# -------------------------------------------------------------------------- signature
_TEAM = {}


def own_team_id():
    """The Developer ID team that signed this copy of the app, or None (a run from a
    checkout, an unsigned build)."""
    if "id" in _TEAM:
        return _TEAM["id"]
    team = os.environ.get("QS_UPDATE_TEAM", "").strip() or None
    if team is None and IS_MAC and getattr(sys, "frozen", False):
        bundle = Path(sys.executable).resolve().parents[2]       # x.app/Contents/MacOS/x
        try:
            out = subprocess.run(["/usr/bin/codesign", "-dv", "--verbose=2", str(bundle)],
                                 capture_output=True, text=True, timeout=60).stderr
            m = re.search(r"^TeamIdentifier=(\S+)", out, re.M)
            team = m.group(1) if m else None
        except Exception:
            log.exception("could not read this app's own signature")
    if team is not None and not re.fullmatch(r"[A-Z0-9]{10}", team):
        team = None                                              # "not set": ad-hoc or unsigned
    _TEAM["id"] = team
    return team


def check_signature(path: Path) -> bool:
    """macOS: the disk image must carry a Developer ID signature from the same team
    as this copy. True when checked, False when there is nothing to check against.
    Raises UpdateError when the signature is missing or someone else's."""
    if not IS_MAC:
        return False
    team = own_team_id()
    if team is None:
        log.info("this copy is not signed, so the download's signature is not checked")
        return False
    # Apple's own "Developer ID" requirement, pinned to our team
    requirement = ("=anchor apple generic"
                   " and certificate 1[field.1.2.840.113635.100.6.2.6] exists"
                   " and certificate leaf[field.1.2.840.113635.100.6.1.13] exists"
                   f' and certificate leaf[subject.OU] = "{team}"')
    r = subprocess.run(["/usr/bin/codesign", "--verify", "--strict", "-R", requirement, str(path)],
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        log.error("signature check failed for %s: %s", path, (r.stderr or r.stdout).strip())
        raise UpdateError("The download is not signed by the maker of this app, so it was "
                          "not opened. Get the new version from the release page instead.")
    log.info("signature ok: %s is signed by team %s", path.name, team)
    return True


# ---------------------------------------------------------------------------- updater
class Updater:
    """`folder` is where the download goes; `own_folder` says the folder is the app's
    own (old downloads are cleared from it), not the user's Downloads."""

    def __init__(self, current: str, folder: Path, own_folder: bool = True):
        self.current = current
        self.folder = Path(folder)
        self.own_folder = own_folder
        self.feed = _feed_setting()
        self.off_reason = why_off()
        self.enabled = self.off_reason is None
        self.strict = not self.feed                      # the real feed: github.com over https only
        self.auto_open = os.environ.get("QS_UPDATE_OPEN", "1").strip() != "0"
        self._lock = threading.Lock()
        self._cancel = threading.Event()
        self._stop = threading.Event()
        self._release = None                             # version, notes, page, asset
        self._s = {"status": "idle", "message": "", "received": 0, "file": ""}

    # .................................................................... state
    def state(self) -> dict:
        with self._lock:
            rel = self._release or {}
            asset = rel.get("asset") or {}
            return {"enabled": self.enabled,
                    "os": "mac" if IS_MAC else "windows" if IS_WINDOWS else "other",
                    "app": APP_NAME, "current": self.current,
                    "status": self._s["status"], "message": self._s["message"],
                    "latest": rel.get("version", ""), "notes": rel.get("notes", ""),
                    "page": rel.get("page", "") or RELEASES_PAGE, "name": asset.get("name", ""),
                    "size": asset.get("size", 0), "received": self._s["received"],
                    "file": self._s["file"]}

    def _set(self, status: str, message: str = "", **more):
        with self._lock:
            self._s.update(status=status, message=message, **more)

    def busy(self) -> bool:
        with self._lock:
            return self._s["status"] in BUSY

    # .................................................................... check
    def start(self):
        """The background check: soon after start-up, then twice a day."""
        if not self.enabled:
            log.info("update check is off: %s", self.off_reason)
            return

        def loop():
            wait = FIRST_CHECK_SECONDS
            while not self._stop.wait(wait):
                self.check(user=False, block=True)
                wait = RECHECK_SECONDS
        threading.Thread(target=loop, name="update-check", daemon=True).start()

    def stop(self):
        self._stop.set()
        self._cancel.set()

    def check(self, user: bool = True, block: bool = False):
        """Ask the feed. `user`: someone asked (About > Check for updates), so a
        failure is shown; the background check keeps quiet about one."""
        if not self.enabled:
            return
        with self._lock:
            before = self._s["status"]
            if before in BUSY or (not user and before in ("ready", "error")):
                return
            self._s.update(status="checking", message="")
        if block:
            self._check(user, before)
        else:
            threading.Thread(target=self._check, args=(user, before),
                             name="update-check-now", daemon=True).start()

    def _check(self, user: bool, before: str):
        try:
            release = self._read_feed()
        except Exception as e:                                   # noqa: BLE001 - told or logged
            log.warning("update check failed: %s", e)
            with self._lock:
                if user:
                    self._s.update(status="error", message=(
                        f"Could not check for a new version: {_why(e)}."))
                else:                                            # as it was, minus the "checking"
                    self._s.update(status="available" if self._release else "idle", message="")
            return
        with self._lock:
            same = bool(release and self._release
                        and release["asset"] == self._release["asset"])
            self._release = release
            if release is None:
                self._s.update(status="current", message="", received=0, file="")
            elif same and before == "ready" and Path(self._s["file"]).is_file():
                self._s.update(status="ready", message=_ready_text(   # still open and waiting
                    release["version"], Path(self._s["file"])))
            else:
                self._s.update(status="available", message="", received=0, file="")
        self._tidy(release)

    def _read_feed(self):
        """The newer release as a dict, or None when this copy is the newest."""
        with _open_url(_as_url(self.feed) if self.feed else FEED_URL, self.strict) as r:
            data = json.loads(r.read(4 * 1024 * 1024).decode("utf-8"))
        if not isinstance(data, dict) or data.get("draft") or data.get("prerelease"):
            return None
        latest = str(data.get("tag_name") or "").strip().lstrip("vV")
        if not is_newer(latest, self.current):
            log.info("up to date: this is %s, the latest release is %s", self.current, latest or "?")
            return None
        asset = pick_asset(data.get("assets"), asset_suffix())
        if asset is None:
            # a release whose files are still being uploaded, or an OS it has none for
            log.info("release %s has no file for this computer (yet)", latest)
            return None
        if self.strict and not asset["url"].startswith(DOWNLOAD_PREFIX):
            raise UpdateError(f"the release points at an unexpected address ({asset['url']})")
        log.info("update available: %s -> %s (%s, %d bytes)",
                 self.current, latest, asset["name"], asset["size"])
        page = str(data.get("html_url") or RELEASES_PAGE)
        if not page.startswith("https://"):
            page = RELEASES_PAGE
        return {"version": latest, "notes": release_notes(data.get("body")), "page": page,
                "asset": asset}

    def _tidy(self, release):
        """In the app's own folder: drop half-finished downloads and the files of
        versions that are no longer the one on offer."""
        if not self.own_folder or not self.folder.is_dir():
            return
        keep = release["asset"]["name"] if release else None
        for f in self.folder.iterdir():
            if f.is_file() and f.name != keep:
                try:
                    f.unlink()
                except OSError:
                    pass

    # ................................................................. download
    def download(self):
        """Fetch, check and open the update. Returns at once; state() follows it."""
        with self._lock:
            if self._release is None or self._s["status"] in BUSY:
                return
            if self._s["status"] == "ready" and Path(self._s["file"]).is_file():
                path = Path(self._s["file"])
            else:
                path = None
                self._cancel.clear()
                self._s.update(status="downloading", message="", received=0, file="")
            release = self._release
        if path is not None:                                     # already here: show it again
            try:
                self._show(path)
            except OpenFailed as e:
                self._set("error", str(e), file="")
            return
        threading.Thread(target=self._download, args=(release,),
                         name="update-download", daemon=True).start()

    def cancel(self):
        with self._lock:
            if self._s["status"] == "downloading":
                self._cancel.set()

    def _download(self, release):
        asset = release["asset"]
        dest = self.folder / asset["name"]
        part = dest.with_name(dest.name + ".part")
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            if not (dest.is_file() and asset["sha256"] and _sha256(dest) == asset["sha256"]):
                if not self._fetch(asset, part):                 # cancelled
                    part.unlink(missing_ok=True)
                    self._set("available")
                    return
                os.replace(part, dest)
            self._set("verifying", received=asset["size"] or dest.stat().st_size)
            signed = check_signature(dest)
            if not (signed or asset["sha256"]):
                raise UpdateError("The download could not be checked, so it was not opened.")
            self._show(dest)
            self._set("ready", _ready_text(release["version"], dest), file=str(dest))
            log.info("update %s is ready at %s", release["version"], dest)
        except OpenFailed as e:
            self._set("error", str(e), file="")
        except UpdateError as e:
            self._fail(str(e), dest, part)
        except Exception as e:                                   # noqa: BLE001 - told to the user
            log.exception("the update download failed")
            self._fail(f"The download did not finish: {_why(e)}. Try again, or get the new "
                       "version from the release page.", None, part)

    def _fail(self, message, dest, part):
        for f in (dest, part):                                   # a bad file must not be reused
            if f is not None:
                try:
                    f.unlink(missing_ok=True)
                except OSError:
                    pass
        self._set("error", message, received=0, file="")

    def _fetch(self, asset, part: Path) -> bool:
        """Download to `part`, hashing on the way. False when cancelled."""
        need = asset["size"] or 0
        free = shutil.disk_usage(self.folder).free
        if need and free < need * 1.05 + 50 * 1024 * 1024:
            raise UpdateError(f"There is not enough free disk space for the download "
                              f"({need / 1e6:.0f} MB needed, {free / 1e6:.0f} MB free).")
        sha = hashlib.sha256()
        got = 0
        with _open_url(_as_url(asset["url"]), self.strict, timeout=60) as r, open(part, "wb") as out:
            while True:
                if self._cancel.is_set():
                    return False
                block = r.read(CHUNK)
                if not block:
                    break
                out.write(block)
                sha.update(block)
                got += len(block)
                with self._lock:
                    self._s["received"] = got
        if need and got != need:
            raise UpdateError(f"The download stopped early ({got / 1e6:.0f} of {need / 1e6:.0f} MB). "
                              "Try again.")
        if asset["sha256"] and sha.hexdigest() != asset["sha256"]:
            log.error("sha256 mismatch for %s: got %s, the release says %s",
                      asset["name"], sha.hexdigest(), asset["sha256"])
            raise UpdateError("The download does not match the file in the release, so it was "
                              "not opened. Try again.")
        return True

    def _show(self, path: Path):
        """Open the disk image (macOS) or show the zip in Explorer (Windows)."""
        if not self.auto_open:
            return
        try:
            if IS_MAC:
                subprocess.run(["/usr/bin/open", str(path)], check=True, timeout=120)
            elif IS_WINDOWS:
                # one string, the path alone in quotes: Explorer does not take the
                # quoting subprocess gives a list when the path has spaces
                subprocess.Popen(f'explorer /select,"{path}"')
        except Exception as e:                                   # noqa: BLE001 - told to the user
            log.exception("could not open %s", path)
            raise OpenFailed(f"The new version was downloaded to {path}, but it could not be "
                             f"opened from here ({_why(e)}). Open it by hand.") from e


def _sha256(path: Path) -> str:
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def _ready_text(version: str, path: Path) -> str:
    if IS_MAC:
        return (f"The disk image is open and checked. Quit {APP_NAME}, drag the new "
                f"{APP_NAME} onto Applications, replacing the old one, then open it again. "
                "Your profiles stay where they are.")
    if IS_WINDOWS:
        return (f"{path.name} is in {path.parent} and checked. Quit {APP_NAME}, unzip it, "
                f"and use the new {APP_NAME} folder in place of the old one. Your profiles "
                "stay where they are.")
    return f"The new version is at {path}."


def download_folder(data_dir: Path, home_override: bool) -> tuple[Path, bool]:
    """Where an update goes, and whether that folder is the app's own. macOS: the
    data folder (writing to Downloads makes macOS ask for permission). Windows: the
    Downloads folder, where the user will look for the zip to unzip. A throwaway
    QS_DESKTOP_HOME (the checks) keeps both inside it."""
    if IS_WINDOWS and not home_override:
        return Path.home() / "Downloads", False
    return Path(data_dir) / "updates", True


def run_once(updater: Updater, timeout: float = 900.0) -> dict:
    """Check, download if there is something, wait, and return the state: the
    launcher's --update-check, for scripts/update_check.sh."""
    import time
    updater.check(user=True, block=True)
    if updater.state()["status"] == "available":
        updater.download()
        deadline = time.monotonic() + timeout
        time.sleep(0.2)
        while updater.busy() and time.monotonic() < deadline:
            time.sleep(0.2)
    return updater.state()
