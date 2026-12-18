"""Game lists: the bundled ones are seeded, people upload their own as Markdown."""
from conftest import GAMES

GAME = """# Test Racer
Platform: Xbox

## Driving
| Button | Input | Action |
|---|---|---|
| RT | Press | Accelerate |
| Y | Press | Exit |
| Paddle | Press | Nothing |

## Walking
| Button | Input | Action |
|---|---|---|
| A | Press | Jump |
"""


def _upload(client, text, name="racer.md"):
    return client.post("/games/import", files={"file": (name, text.encode("utf-8"), "text/markdown")})


def test_the_list_is_names_only_and_one_game_is_served_whole(client):
    games = {g["game"]: g for g in client.get("/games").json()}
    assert games["Grand Theft Auto VI (PS5)"]["modes"][:3] == ["On foot", "Aiming", "Melee"]
    assert "Grand Theft Auto VI (Xbox)" in games and "Call of Duty (PS5)" in games   # the JSON ones too
    assert all(g.endswith(("(PS5)", "(Xbox)")) for g in games)       # every list says its console
    assert all(set(g) == {"game", "modes"} for g in games.values())   # small, however many games
    gta = client.get("/games/Grand Theft Auto VI (PS5)").json()
    assert gta["modes"][0]["actions"]["x"] == "Jump / climb"
    xbox = client.get("/games/Grand Theft Auto VI (Xbox)").json()
    assert xbox["modes"][0]["actions"]["select"] == "Map"
    assert client.get("/games/Nope").json()["code"] == "game_not_found"


def test_an_upload_is_stored_under_playstation_names_and_listed(client):
    r = _upload(client, GAME)
    assert r.status_code == 201, r.text
    out = r.json()
    assert out["replaced"] is False
    assert out["game"]["modes"] == [{"name": "Driving", "actions": {"right_2": "Accelerate", "triangle": "Exit"}},
                                    {"name": "Walking", "actions": {"x": "Jump"}}]
    assert [(w["code"], w["params"]["button"]) for w in out["warnings"]] == [("game_unknown_button", "Paddle")]
    assert out["game"]["game"] == "Test Racer (Xbox)"            # an Xbox list says so
    assert "Test Racer (Xbox)" in [g["game"] for g in client.get("/games").json()]


def test_uploading_the_same_game_again_replaces_it(client):
    _upload(client, GAME)
    r = _upload(client, GAME.replace("# Test Racer", "# test racer").replace("Accelerate", "Gas"))
    assert r.status_code == 201 and r.json()["replaced"] is True
    names = [g["game"] for g in client.get("/games").json()]
    assert "Test Racer (Xbox)" not in names and names.count("test racer (Xbox)") == 1
    racer = client.get("/games/test racer (Xbox)").json()
    assert racer["modes"][0]["actions"]["right_2"] == "Gas"


def test_a_file_that_is_not_a_game_list_is_refused_with_its_reason(client):
    r = _upload(client, "# Only a name\n")
    assert r.status_code == 422
    body = r.json()
    assert body["code"] == "game_list_invalid"
    assert body["params"]["problem"]["code"] == "game_no_platform"
    assert _upload(client, GAME, name="racer.csv").json()["code"] == "game_list_wrong_type"


def test_a_game_list_can_be_removed(client):
    _upload(client, GAME)
    assert client.delete("/games/Test Racer (Xbox)").status_code == 204
    assert "Test Racer (Xbox)" not in [g["game"] for g in client.get("/games").json()]
    assert client.delete("/games/Test Racer (Xbox)").json()["code"] == "game_not_found"


def test_every_list_in_games_is_seeded_and_fortnite_is_the_fuller_one(client):
    from app.seed import game_list_files
    names = {g["game"] for g in client.get("/games").json()}
    assert len(game_list_files(GAMES)) >= 100 and len(names) >= 100
    # games/Fortnite_PS5_Controls.md, not the few labels actions_fortnite.json seeds
    fortnite = client.get("/games/Fortnite (PS5)").json()
    assert "Fortnite" not in names                                    # the JSON one gave way
    assert len(fortnite["modes"]) > 2


def test_a_bundled_list_replaces_only_the_old_json_labels_never_an_upload(db):
    from app import models as M
    from app.seed import seed_templates
    from conftest import ACTIONS
    from sqlalchemy import delete, select
    db.execute(delete(M.GameAction).where(M.GameAction.profile_id.is_(None)))
    db.add(M.GameAction(game="Fortnite", output="x", action="My own upload"))
    db.commit()
    seed_templates(db, ACTIONS, GAMES)
    rows = db.scalars(select(M.GameAction).where(M.GameAction.profile_id.is_(None),
                                                 M.GameAction.game == "Fortnite")).all()
    assert [r.action for r in rows] == ["My own upload"]


def test_lists_stored_before_the_console_was_named_move_to_the_new_name(db):
    """Until 2026-12-18 a PlayStation list was "Apex Legends"; it is "Apex Legends (PS5)" now.
    Seeded rows under the old name move; an upload under it stays."""
    from app import models as M
    from app.seed import game_action_rows, seed_templates
    from conftest import ACTIONS
    from qsprofile.games import parse_game_list
    from sqlalchemy import delete, select
    db.execute(delete(M.GameAction).where(M.GameAction.profile_id.is_(None)))
    apex = parse_game_list((GAMES / "Apex_Legends_PS5_Controls.md").read_text(encoding="utf-8")).to_actions()
    db.add_all(game_action_rows({**apex, "game": "Apex Legends"}))          # as seeded before
    db.add(M.GameAction(game="Valorant", output="x", action="My own upload"))
    db.commit()
    seed_templates(db, ACTIONS, GAMES)
    games = set(db.scalars(select(M.GameAction.game).where(M.GameAction.profile_id.is_(None))))
    assert "Apex Legends" not in games and "Apex Legends (PS5)" in games
    assert "Valorant" in games and "Valorant (PS5)" in games
    assert not {"Fortnite", "Call of Duty"} & games


def test_a_bundled_list_downloads_as_a_sample_byte_for_byte(client):
    samples = client.get("/games/samples").json()
    by_game = {s["game"]: s["file"] for s in samples}
    assert by_game["Grand Theft Auto VI (PS5)"] == "GTA_6_PS5_Controls.md"
    assert "README.md" not in by_game.values() and len(samples) >= 100
    r = client.get("/games/samples/GTA_6_PS5_Controls.md")
    assert r.status_code == 200
    assert r.content == (GAMES / "GTA_6_PS5_Controls.md").read_bytes()
    assert 'filename="GTA_6_PS5_Controls.md"' in r.headers["content-disposition"]
    assert r.headers["x-export-path"]            # the desktop app hands it over from exports/
    # only the files the list names: not the guide, not a path
    for bad in ("README.md", "nope.md", "..%2F..%2Fapi%2Fapp%2Fsettings.py"):
        r = client.get(f"/games/samples/{bad}")
        assert r.status_code == 404 and b"BaseSettings" not in r.content
