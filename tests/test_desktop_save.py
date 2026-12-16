"""desktop/desktop_api: how an export or a backup reaches the person.

The Mac App Store build asks where, in a standard Save dialog, and saves nothing to a
pre-set folder: App Review refused 1.31 under guideline 2.4.5(i) for exports landing
in ~/Downloads by themselves. Windows asks the same way. The GitHub Mac build shows the
file in its exports folder, as before."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
import desktop_api  # noqa: E402
from desktop_api import DesktopApi  # noqa: E402


@pytest.fixture
def exported(tmp_path):
    exports = tmp_path / "exports"
    exports.mkdir()
    f = exports / "ddfortnite.csv"
    f.write_bytes(b"QuadStick,a\r\n")
    return exports, f


@pytest.fixture
def shown(monkeypatch):
    seen = []
    monkeypatch.setattr(DesktopApi, "_show", staticmethod(lambda p: seen.append(Path(p))))
    return seen


def fake_dialog(monkeypatch, answer):
    """A pywebview stand-in whose Save dialog answers `answer`; records each call."""
    calls = []

    class Window:
        def create_file_dialog(self, kind, **kw):
            calls.append((kind, kw))
            return answer

    mod = type(sys)("webview")
    mod.windows = [Window()]
    mod.FileDialog = type("FD", (), {"SAVE": 30, "FOLDER": 20})
    monkeypatch.setitem(sys.modules, "webview", mod)
    return calls


def test_outside_the_store_the_file_is_shown_where_it_is_and_no_dialog_opens(
        exported, shown, monkeypatch):
    exports, f = exported
    calls = fake_dialog(monkeypatch, None)
    api = DesktopApi(exports, "http://127.0.0.1", ask_where=False)
    assert api.saves_with_dialog() is False
    assert api.save_export(str(f)) == str(f.resolve())
    assert shown == [f.resolve()]
    assert calls == []


def test_in_the_store_build_a_save_dialog_asks_where_with_the_name_filled_in(
        exported, shown, tmp_path, monkeypatch):
    exports, f = exported
    dest = tmp_path / "chosen" / "my game.csv"
    dest.parent.mkdir()
    calls = fake_dialog(monkeypatch, str(dest))
    api = DesktopApi(exports, "http://127.0.0.1", ask_where=True)
    assert api.saves_with_dialog() is True
    assert api.save_export(str(f)) == str(dest)
    assert calls == [(30, {"save_filename": "ddfortnite.csv"})]
    assert dest.read_bytes() == b"QuadStick,a\r\n"
    assert shown == [dest]


def test_cancelling_the_save_dialog_saves_nothing(exported, shown, tmp_path, monkeypatch):
    exports, f = exported
    fake_dialog(monkeypatch, None)
    api = DesktopApi(exports, "http://127.0.0.1", ask_where=True)
    assert api.save_export(str(f)) is None
    assert shown == []
    assert sorted(p.name for p in tmp_path.rglob("*") if p.is_file()) == ["ddfortnite.csv"]


def test_only_files_in_the_exports_folder_are_handed_over(exported, shown, tmp_path, monkeypatch):
    exports, _ = exported
    secret = tmp_path / "elsewhere.txt"
    secret.write_text("private")
    calls = fake_dialog(monkeypatch, str(tmp_path / "copy.txt"))
    for ask in (True, False):
        api = DesktopApi(exports, "http://127.0.0.1", ask_where=ask)
        assert api.save_export(str(secret)) is None
        assert api.save_export(str(exports / ".." / "elsewhere.txt")) is None
    assert calls == [] and shown == []


@pytest.mark.parametrize("sandboxed, windows, asks", [
    (True, False, True),      # Mac App Store
    (False, True, True),      # Windows, Store or zip
    (False, False, False),    # GitHub Mac build
])
def test_the_store_mac_and_windows_ask_by_default(exported, monkeypatch, sandboxed, windows, asks):
    exports, _ = exported
    monkeypatch.setattr(desktop_api, "SANDBOXED", sandboxed)
    monkeypatch.setattr(desktop_api, "IS_WINDOWS", windows)
    # bookmarks: a stand-in, so the sandboxed case needs no mac_native (CI is Linux)
    assert DesktopApi(exports, "http://127.0.0.1", bookmarks=object()).saves_with_dialog() is asks


def test_the_store_entitlements_no_longer_reach_downloads():
    plist = (Path(__file__).resolve().parents[1] / "desktop" / "mas.entitlements.plist").read_text()
    assert "files.downloads" not in plist
    assert "files.user-selected.read-write" in plist


def fake_platformdirs(monkeypatch, tmp_path):
    """user_folders asks platformdirs; CI's test job does not install it."""
    monkeypatch.setitem(sys.modules, "platformdirs", SimpleNamespace(
        user_data_dir=lambda *a, **k: str(tmp_path / "data"),
        user_log_dir=lambda *a, **k: str(tmp_path / "logs")))


@pytest.mark.parametrize("sandboxed, windows", [(True, False), (False, True)])
def test_the_store_mac_and_windows_keep_exports_in_the_data_folder(
        tmp_path, monkeypatch, sandboxed, windows):
    import launcher
    monkeypatch.delenv("QS_DESKTOP_HOME", raising=False)
    monkeypatch.setattr(launcher, "SANDBOXED", sandboxed)
    monkeypatch.setattr(launcher, "IS_WINDOWS", windows)
    fake_platformdirs(monkeypatch, tmp_path)
    data, logs, exports = launcher.user_folders()
    assert exports == data / "exports"
    assert "Downloads" not in str(exports)


def test_the_github_mac_build_keeps_its_documents_folder(tmp_path, monkeypatch):
    import launcher
    monkeypatch.delenv("QS_DESKTOP_HOME", raising=False)
    monkeypatch.setattr(launcher, "SANDBOXED", False)
    monkeypatch.setattr(launcher, "IS_WINDOWS", False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    fake_platformdirs(monkeypatch, tmp_path)
    _, _, exports = launcher.user_folders()
    assert exports == tmp_path / "home" / "Documents" / "QuadStick exports"
