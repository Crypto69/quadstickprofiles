"""desktop/update.py: the "Update available" button's logic, with a made-up release
feed on disk and no network. scripts/update_check.sh does the same against a real
build and its real release file; this proves the rules on any machine."""
import hashlib
import json
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
import update  # noqa: E402
from desktop_api import DesktopApi  # noqa: E402
from update import Updater, is_newer, parse_version, pick_asset, release_notes  # noqa: E402

SUFFIX = "-macos-arm64.dmg"
NAME = "QuadStickProfileStudio-99.0-macos-arm64.dmg"


@pytest.fixture
def release(tmp_path, monkeypatch):
    """A release file, a feed offering it as 99.0, and the env a test run uses."""
    monkeypatch.setattr(update, "asset_suffix", lambda: SUFFIX)
    monkeypatch.setattr(update, "check_signature", lambda path: False)   # no Developer ID here
    monkeypatch.setenv("QS_UPDATE_OPEN", "0")
    asset = tmp_path / "src" / NAME
    asset.parent.mkdir()
    asset.write_bytes(b"pretend disk image " * 1000)

    def write(sha=None, tag="v99.0", size=None, name=NAME, extra=None):
        data = asset.read_bytes()
        feed = {"tag_name": tag, "draft": False, "prerelease": False,
                "html_url": "https://example.invalid/releases/v99.0",
                "body": "## What's new in 99.0\n\n- **Faster** things.\n\n## Run it\n\nUnzip it.\n",
                "assets": [{"name": name, "size": len(data) if size is None else size,
                            "digest": "sha256:" + (sha or hashlib.sha256(data).hexdigest()),
                            "browser_download_url": str(asset)}]}
        feed.update(extra or {})
        f = tmp_path / "feed.json"
        f.write_text(json.dumps(feed))
        monkeypatch.setenv("QS_UPDATE_FEED", str(f))
        return f

    return asset, write


def wait(up: Updater, timeout=10.0):
    end = time.monotonic() + timeout
    time.sleep(0.05)
    while up.busy() and time.monotonic() < end:
        time.sleep(0.05)
    return up.state()


# ---------------------------------------------------------------------------- pieces
def test_versions_compare_as_numbers_not_text():
    assert parse_version("v1.28") == (1, 28)
    assert parse_version("1.28.1-beta") == (1, 28, 1)
    assert parse_version("dev") is None
    assert is_newer("1.10", "1.9")
    assert is_newer("v1.28.1", "1.28")
    assert not is_newer("1.28", "1.28.0")
    assert not is_newer("1.27", "1.28")
    assert not is_newer("1.29", "dev")          # a copy that does not know its version


def test_the_file_is_found_by_how_its_name_ends():
    assets = [{"name": "x-1.0-windows-x64.zip", "browser_download_url": "https://a/z"},
              {"name": "x-1.0-macos-arm64.zip", "browser_download_url": "https://a/m"},
              {"name": "x-1.0-macos-arm64.dmg", "browser_download_url": "https://a/d",
               "size": 5, "digest": "sha256:ABC"}]
    assert pick_asset(assets, "-macos-arm64.dmg") == {
        "name": "x-1.0-macos-arm64.dmg", "url": "https://a/d", "size": 5, "sha256": "abc"}
    assert pick_asset(assets, "-windows-x64.zip")["url"] == "https://a/z"
    assert pick_asset(assets, "-macos-x86_64.dmg") is None


def test_the_notes_are_the_whats_new_part_release_yml_writes():
    body = "## What's new in 1.29\n- a\n- b\n\n## Run it\nUnzip.\n"
    assert release_notes(body) == "- a\n- b"
    assert release_notes("## New in 1.29\n- c\n") == "- c"
    assert release_notes("just text") == "just text"


# ----------------------------------------------------------------------- the updater
def test_a_newer_release_is_downloaded_checked_and_ready(tmp_path, release):
    asset, write = release
    write()
    up = Updater("1.28", tmp_path / "updates")
    assert up.enabled
    up.check(block=True)
    s = up.state()
    assert (s["status"], s["latest"], s["name"]) == ("available", "99.0", NAME)
    assert s["notes"] == "- **Faster** things."
    up.download()
    s = wait(up)
    assert s["status"] == "ready", s["message"]
    got = Path(s["file"])
    assert got == tmp_path / "updates" / NAME and got.read_bytes() == asset.read_bytes()
    assert not list((tmp_path / "updates").glob("*.part"))


def test_the_same_or_an_older_version_is_not_offered(tmp_path, release):
    _, write = release
    write(tag="v1.28")
    up = Updater("1.28", tmp_path / "updates")
    up.check(block=True)
    assert up.state()["status"] == "current"


def test_drafts_prereleases_and_releases_without_our_file_are_ignored(tmp_path, release):
    _, write = release
    for extra in ({"draft": True}, {"prerelease": True}):
        write(extra=extra)
        up = Updater("1.28", tmp_path / "updates")
        up.check(block=True)
        assert up.state()["status"] == "current"
    write(name="QuadStickProfileStudio-99.0-windows-x64.zip")
    up = Updater("1.28", tmp_path / "updates")
    up.check(block=True)
    assert up.state()["status"] == "current"         # files still uploading: try later


def test_a_download_that_does_not_match_its_sha256_is_refused_and_deleted(tmp_path, release):
    _, write = release
    write(sha="0" * 64)
    up = Updater("1.28", tmp_path / "updates")
    up.check(block=True)
    up.download()
    s = wait(up)
    assert s["status"] == "error" and "does not match" in s["message"]
    assert not any((tmp_path / "updates").iterdir())


def test_a_short_download_is_refused(tmp_path, release):
    _, write = release
    write(size=10 ** 6)
    up = Updater("1.28", tmp_path / "updates")
    up.check(block=True)
    up.download()
    s = wait(up)
    assert s["status"] == "error" and "stopped early" in s["message"]


def test_a_file_that_cannot_be_checked_at_all_is_not_opened(tmp_path, release, monkeypatch):
    _, write = release
    feed = write()
    data = json.loads(feed.read_text())
    data["assets"][0]["digest"] = ""                 # no SHA-256 and no signature check
    feed.write_text(json.dumps(data))
    up = Updater("1.28", tmp_path / "updates")
    up.check(block=True)
    up.download()
    s = wait(up)
    assert s["status"] == "error" and "could not be checked" in s["message"]


def test_a_failed_background_check_is_quiet_and_a_failed_asked_one_is_told(tmp_path, monkeypatch):
    monkeypatch.setenv("QS_UPDATE_FEED", str(tmp_path / "missing.json"))
    up = Updater("1.28", tmp_path / "updates")
    up.check(user=False, block=True)
    assert up.state()["status"] == "idle"
    up.check(user=True, block=True)
    s = up.state()
    assert s["status"] == "error" and s["message"].startswith("Could not check")


def test_old_downloads_are_cleared_from_the_apps_own_folder(tmp_path, release):
    _, write = release
    write()
    folder = tmp_path / "updates"
    folder.mkdir()
    (folder / "QuadStickProfileStudio-1.20-macos-arm64.dmg").write_bytes(b"old")
    (folder / f"{NAME}.part").write_bytes(b"half")
    up = Updater("1.28", folder)
    up.check(block=True)
    assert not any(folder.iterdir())


def test_the_users_downloads_folder_is_never_cleared(tmp_path, release):
    _, write = release
    write()
    folder = tmp_path / "Downloads"
    folder.mkdir()
    (folder / "holiday.jpg").write_bytes(b"mine")
    Updater("1.28", folder, own_folder=False).check(block=True)
    assert (folder / "holiday.jpg").exists()


def test_off_switch(tmp_path, monkeypatch):
    monkeypatch.setenv("QS_UPDATE_FEED", "off")
    up = Updater("1.28", tmp_path)
    assert not up.enabled and up.off_reason == "QS_UPDATE_FEED=off"
    up.check(block=True)
    assert up.state()["status"] == "idle"


def test_a_run_from_a_checkout_does_not_look_unless_given_a_feed(monkeypatch):
    monkeypatch.delenv("QS_UPDATE_FEED", raising=False)
    monkeypatch.delattr(sys, "frozen", raising=False)
    assert update.why_off() is not None


def test_the_store_builds_do_not_look(monkeypatch):
    monkeypatch.setenv("QS_UPDATE_FEED", "/some/feed.json")
    monkeypatch.setattr(update, "_in_windows_package", lambda: True)
    assert "Microsoft Store" in update.why_off()


def test_the_real_feed_refuses_a_file_from_anywhere_but_this_repo(tmp_path, release, monkeypatch):
    _, write = release
    feed = write()
    up = Updater("1.28", tmp_path / "updates")
    up.strict = True                                 # as with the real GitHub feed
    monkeypatch.setattr(update, "_open_url", lambda url, strict, timeout=30.0: open(feed, "rb"))
    up.check(user=True, block=True)
    s = up.state()
    assert s["status"] == "error" and "unexpected address" in s["message"]


def test_the_desktop_api_passes_the_calls_on(tmp_path, release):
    _, write = release
    write()
    up = Updater("1.28", tmp_path / "updates")
    api = DesktopApi(tmp_path, "http://127.0.0.1:1", updater=up)
    up.check(block=True)
    assert api.update_state()["status"] == "available"
    api.update_download()
    assert wait(up)["status"] == "ready"
    assert DesktopApi(tmp_path, "http://127.0.0.1:1").update_state() == {
        "enabled": False, "status": "idle"}
