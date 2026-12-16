"""desktop/desktop_api: the page asks the desktop app for the system's languages,
because the web view only reports the ones the app bundle declares."""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
import desktop_api  # noqa: E402
from desktop_api import DesktopApi  # noqa: E402


def api(tmp_path):
    return DesktopApi(tmp_path, "http://127.0.0.1:1")


def test_mac_asks_foundation(tmp_path, monkeypatch):
    monkeypatch.setattr(desktop_api, "IS_MAC", True)
    monkeypatch.setattr(desktop_api, "IS_WINDOWS", False)
    # a stand-in: on CI's Linux job mac_native is not importable at all
    monkeypatch.setattr(desktop_api, "mac_native",
                        SimpleNamespace(preferred_languages=lambda: ["es-MX", "en-US"]))
    assert api(tmp_path).system_languages() == ["es-MX", "en-US"]


def test_windows_asks_the_locale_name(tmp_path, monkeypatch):
    monkeypatch.setattr(desktop_api, "IS_MAC", False)
    monkeypatch.setattr(desktop_api, "IS_WINDOWS", True)
    monkeypatch.setattr(desktop_api, "_windows_languages", lambda: ["de-DE"])
    assert api(tmp_path).system_languages() == ["de-DE"]


def test_a_failure_is_an_empty_list_not_an_error(tmp_path, monkeypatch):
    monkeypatch.setattr(desktop_api, "IS_MAC", True)
    monkeypatch.setattr(desktop_api, "IS_WINDOWS", False)

    def boom():
        raise RuntimeError("no Foundation")
    monkeypatch.setattr(desktop_api, "mac_native", SimpleNamespace(preferred_languages=boom))
    assert api(tmp_path).system_languages() == []


def test_linux_says_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(desktop_api, "IS_MAC", False)
    monkeypatch.setattr(desktop_api, "IS_WINDOWS", False)
    assert api(tmp_path).system_languages() == []
