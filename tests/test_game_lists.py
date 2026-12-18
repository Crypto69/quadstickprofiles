"""core/qsprofile/games.py: a Markdown game list read into game actions per game mode."""
from pathlib import Path

import pytest

from qsprofile.catalog import OUTPUTS
from qsprofile.games import GameListError, bare_name, parse_game_list, with_console

ROOT = Path(__file__).resolve().parents[1]

PS = """# Some Game
Platform: PlayStation 5

Notes, sources and anything else outside a table are passed over.

## 1. On-foot controls

| Button | Input | Action |
|---|---|---|
| Left Stick | Move | Move |
| Cross (X) | Press | Jump |
| L1 | Press | Holster |
| L1 | Hold | Weapon wheel |
| L3 | Press | Run |
| L3 | Double press | Sprint |
| R2 | Hold | Pedal |
| D-Pad Up | Press | Phone |
| Paddle 4 | Press | Nothing |

## Summary

| Gameplay mode | Command mappings |
|---|---:|
| On-foot controls | 9 |
"""


GAMES = sorted(f for f in (ROOT / "games").glob("*.md") if f.name.lower() != "readme.md")


@pytest.mark.parametrize("path", GAMES, ids=lambda f: f.name)
def test_every_list_in_games_imports(path):
    """The check a submitted game list must pass (games/README.md). A file that cannot
    be read fails here; rows left out (button combos, sentences) are allowed."""
    gl = parse_game_list(path.read_text(encoding="utf-8"))
    assert gl.modes, path.name
    assert path.name.endswith(".md") and " " not in path.name, "name it like Game_Name_PS5_Controls.md"


def test_no_two_lists_in_games_are_the_same_game():
    seen = {}
    for f in GAMES:
        game = parse_game_list(f.read_text(encoding="utf-8")).game
        assert game.casefold() not in seen, f"{f.name} and {seen[game.casefold()]} are both '{game}'"
        seen[game.casefold()] = f.name
    assert len(seen) >= 100


def test_the_bundled_gta6_list_reads_cleanly():
    gl = parse_game_list((ROOT / "games/GTA_6_PS5_Controls.md").read_text(encoding="utf-8"))
    assert gl.game == "Grand Theft Auto VI (PS5)" and gl.platform == "playstation"
    assert [n for n, _ in gl.modes] == ["On foot", "Aiming", "Melee", "Vehicle", "Aircraft",
                                        "Bicycle", "Swimming", "Parachute"]
    assert gl.warnings == []
    for _, acts in gl.modes:
        assert set(acts) <= set(OUTPUTS)
    vehicle = dict(gl.modes)["Vehicle"]
    assert vehicle["right_2"] == "Accelerate"
    assert vehicle["left_joy_left"] == "Steer"


def test_rows_fold_into_one_label_per_button():
    gl = parse_game_list(PS)
    assert [n for n, _ in gl.modes] == ["On-foot"]           # number and "controls" dropped
    acts = dict(gl.modes)["On-foot"]
    assert acts["x"] == "Jump"                                 # "Cross (X)"
    assert acts["left_1"] == "Holster (hold: Weapon wheel)"
    assert acts["left_3"] == "Run (double press: Sprint)"
    assert acts["right_2"] == "Pedal (hold)"
    assert acts["dpad_N"] == "Phone"
    assert {acts[f"left_joy_{d}"] for d in ("up", "down", "left", "right")} == {"Move"}


def test_an_unknown_button_is_left_out_and_said():
    gl = parse_game_list(PS)
    assert [(w.code, w.params["button"], w.params["line"]) for w in gl.warnings] == \
        [("game_unknown_button", "Paddle 4", 18)]


def test_xbox_names_are_stored_under_playstation_outputs():
    gl = parse_game_list("# G\nPlatform: Xbox Series X\n## Drive\n| Button | Input | Action |\n|-|-|-|\n"
                         "| X | Press | Reload |\n| A | Press | Jump |\n| RT | Press | Gas |\n"
                         "| LS | Move | Steer |\n| LS | Click | Horn |\n| View | Press | Map |\n")
    acts = dict(gl.modes)["Drive"]
    assert acts["square"] == "Reload" and acts["x"] == "Jump" and acts["right_2"] == "Gas"
    assert acts["left_joy_up"] == "Steer" and acts["left_3"] == "Horn" and acts["select"] == "Map"


@pytest.mark.parametrize("text, code", [
    ("Platform: PlayStation\n## A\n| Button | Action |\n|-|-|\n| L1 | X |\n", "game_no_name"),
    ("# G\n## A\n| Button | Action |\n|-|-|\n| L1 | X |\n", "game_no_platform"),
    ("# G\nPlatform: Switch\n## A\n| Button | Action |\n|-|-|\n| L1 | X |\n", "game_no_platform"),
    ("# G\nPlatform: PS5\nNo tables here.\n", "game_no_modes"),
    ("# G\nPlatform: PS5\n## Cars, boats\n| Button | Action |\n|-|-|\n| L1 | X |\n", "game_mode_name_unsafe"),
])
def test_a_file_that_is_not_a_game_list_says_why(text, code):
    with pytest.raises(GameListError) as e:
        parse_game_list(text)
    assert e.value.msg.code == code


def test_the_xbox_gta6_list_differs_only_where_the_game_does():
    """Same game modes and buttons, but GTA 6 on Xbox opens the map with View, which is
    the PlayStation Create button (`select`), not the touchpad (`touch`, Xbox Share)."""
    ps = parse_game_list((ROOT / "games/GTA_6_PS5_Controls.md").read_text(encoding="utf-8"))
    xb = parse_game_list((ROOT / "games/GTA_6_Xbox_Controls.md").read_text(encoding="utf-8"))
    assert xb.game == "Grand Theft Auto VI (Xbox)" and xb.platform == "xbox" and xb.warnings == []
    assert [n for n, _ in xb.modes] == [n for n, _ in ps.modes]
    for (_, a), (_, b) in zip(ps.modes, xb.modes):
        assert a.pop("touch") == "Map" and b.pop("select") == "Map"
        assert a == b


@pytest.mark.parametrize("cell, outputs, said", [
    ("A Button", ["x"], ""),                      # Xbox
    ("Cross (X) (Cross (X))", ["x"], ""),
    ("↑", ["dpad_N"], ""),
    ("Hold L1", ["left_1"], "hold"),
    ("R2 while aiming", ["right_2"], "while aiming"),
])
def test_a_button_cell_may_say_more_than_the_button(cell, outputs, said):
    from qsprofile.games import resolve_button
    platform = "xbox" if cell == "A Button" else "playstation"
    found = resolve_button(cell, "Press", platform)
    assert found is not None and len(found) == 1
    assert list(found[0][0]) == outputs and found[0][1] == said


def test_alternatives_put_the_action_on_each_button_and_combos_are_left_out():
    gl = parse_game_list("# G\nPlatform: PS5\n## A\n| Button | Input | Action |\n|-|-|-|\n"
                         "| L1 / R1 | Press | Lean |\n| D-Pad Left or Right | Press | Cycle |\n"
                         "| L1 + R1 | Press | Ultimate |\n")
    acts = dict(gl.modes)["A"]
    assert acts["left_1"] == acts["right_1"] == "Lean"
    assert acts["dpad_W"] == acts["dpad_E"] == "Cycle"
    assert [w.params["button"] for w in gl.warnings] == ["L1 + R1"]


def test_typography_and_citation_marks_are_cleaned_from_mode_names():
    gl = parse_game_list("# G\nPlatform: PS5\n## 1. Baldur’s Gate – basics【35†#】\n"
                         "| Button | Action |\n|-|-|\n| L1 | Jump |\n")
    assert [n for n, _ in gl.modes] == ["Baldur's Gate - basics"]


def test_a_title_may_name_the_console_and_an_xbox_list_is_called_so():
    ps = parse_game_list("# Valorant: PlayStation 5 Controller Commands\n## A\n| Button | Action |\n"
                         "|-|-|\n| L1 | X |\n")
    xb = parse_game_list("# Valorant: Xbox Series X|S Controller Commands\n## A\n| Button | Action |\n"
                         "|-|-|\n| LB | X |\n")
    assert (ps.game, ps.platform) == ("Valorant (PS5)", "playstation")
    assert (xb.game, xb.platform) == ("Valorant (Xbox)", "xbox")


def test_every_list_says_its_console():
    assert with_console("Apex Legends", "playstation") == "Apex Legends (PS5)"
    assert with_console("Apex Legends", "playstation", "PS4") == "Apex Legends (PS4)"
    assert with_console("Apex Legends", "xbox") == "Apex Legends (Xbox)"
    assert with_console("NBA 2K26 PS5", "playstation") == "NBA 2K26 PS5"      # already says it
    assert bare_name("Apex Legends (PS5)") == bare_name("Apex Legends (Xbox)") == "Apex Legends"
    assert bare_name("Apex Legends") == "Apex Legends"
    assert parse_game_list("# G\nPlatform: PlayStation 4\n## A\n| Button | Action |\n|-|-|\n"
                           "| L1 | X |\n").game == "G (PS4)"
