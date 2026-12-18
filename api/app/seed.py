"""Seed the catalogs from core/qsprofile/catalog.py and import the fixtures.

    python -m app.seed                # catalogs + fixtures (idempotent)
    python -m app.seed --catalog-only
"""
import json
import sys
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from qsprofile import load
from qsprofile.games import bare_name, parse_game_list, with_console
from . import models as M
from .bridge import profile_from_config, prune_unknown_words
from .catalog_seed import input_rows, output_rows, function_rows
from .db import SessionLocal
from .settings import settings

# fixture file -> (actions file, display name override, starter-profile note or None)
#
# A starter profile is one you copy from rather than play with, so it is kept
# on its own shelf in the library and offered when creating a profile. The device
# CSVs stay as ordinary profiles: they are his live files, and a re-export of one
# must still be byte-identical to what is on the flash drive.
FIXTURES = {
    "ddfortnite.csv": ("actions_fortnite.json", "ddfortnite", None),
    "cod.csv": ("actions_cod.json", "Call of Duty", None),
    "ddfortnite.xlsx": ("actions_fortnite.json", "Fortnite starter",
                        "Seven modes built around the left stick, the right stick and the D-pad, "
                        "with Fortnite's button names already filled in. A good base for any "
                        "third-person shooter."),
    "Call_of_Duty.xlsx": ("actions_cod.json", "Call of Duty starter",
                          "Eight modes including a gyro mode, with Call of Duty's button names. "
                          "A good base for a first-person shooter."),
    "Call_of_Duty_Advanced_Warfare_XBox_One.xlsx": (
        "actions_cod.json", "Xbox-named starter",
        "The same idea under Xbox button names, for a PC or an Xbox. Five modes."),
    # synthetic, unverified on a device: the only per-mode
    # preference override example, so the DB round-trip for kind="preference" is seeded
    "synthetic_pref_override.csv": ("actions_cod.json", "Per-mode override (synthetic, unverified)",
                                    None),
    # QuadStick's own default.csv, as it ships on every flash drive (QuadStick's "Default
    # Configuration" sheet, copied off the owner's device 2026-12-18). The New profile
    # window offers it as "Default", the one starter it shows (LibraryView.vue).
    # Last, so the fixtures keep their ids: scripts/desktop_check.sh exports profile 1,
    # ddfortnite.
    "default.csv": (None, "Default",
                    "The profile every QuadStick ships with: left stick, mixed sticks, right "
                    "stick, D-pad and two mouse modes."),
}


def _upsert(db: Session, model, rows):
    """One SELECT per table instead of a `db.get` per row (538 round-trips on every
    container start and every desktop launch). Existing rows still have their fields
    refreshed from the catalog, so a renamed label reaches an already-seeded database;
    only fields that actually differ are written, so unchanged rows stay clean.
    Rows this seed does not know about (ensure_output's kb_* / ir_*, and the words
    from imported files that bridge.prune_unknown_words looks after) are left alone."""
    existing = {o.name: o for o in db.scalars(select(model))}
    stored = list(existing.values())
    new = []
    for r in rows:
        obj = existing.get(r["name"])
        if obj is None:
            new.append(model(**r))
        else:
            for k, v in r.items():
                if getattr(obj, k) != v:
                    setattr(obj, k, v)
    db.add_all(new)
    return stored


def seed_catalogs(db: Session):
    inputs = _upsert(db, M.InputCatalog, input_rows())
    outputs = _upsert(db, M.OutputCatalog, output_rows())
    functions = _upsert(db, M.FunctionCatalog, function_rows())
    prune_unknown_words(db, inputs, outputs, functions)
    db.commit()


def game_action_rows(actions: dict, profile_id=None):
    rows = []
    for out, act in actions.get("outputs", {}).items():
        if act:
            rows.append(M.GameAction(profile_id=profile_id, game=actions["game"], output=out, action=act))
    for mode_name, outs in actions.get("modes", {}).items():
        for out, act in outs.items():
            if act:
                rows.append(M.GameAction(profile_id=profile_id, game=actions["game"], mode_name=mode_name,
                                         output=out, action=act))
    return rows


def _row_set(rows) -> set[tuple]:
    return {(r.mode_name, r.output, r.action) for r in rows}


def game_list_files(games_dir: Path | None) -> list[Path]:
    """The Markdown game lists in games/ (games/README.md is the guide, not a list)."""
    if not games_dir or not games_dir.is_dir():
        return []
    return sorted(f for f in games_dir.glob("*.md") if f.name.lower() != "readme.md")


def seed_templates(db: Session, actions_dir: Path, games_dir: Path | None = None):
    """Shared (profile_id NULL) game lists: one per Markdown list in games/, then one per
    actions_*.json not covered by one. Every list is named with its console, the JSON
    ones as PlayStation ("Fortnite (PS5)"). A game already there is left alone, so an
    uploaded list is never overwritten by a bundled one.

    Seeded rows that were never uploaded do move on. Lists were stored without their
    console until 2026-12-18 ("Apex Legends", now "Apex Legends (PS5)"): rows under the
    bare name that are exactly this list's, or exactly the JSON's of that game, go, and
    the list is stored under its new name. A Markdown list also takes the place of the
    shorter JSON list of the same game."""
    def shared(game: str):
        return list(db.scalars(select(M.GameAction).where(M.GameAction.profile_id.is_(None),
                                                          M.GameAction.game == game)))

    bundled_json = {}
    for f in sorted(actions_dir.glob("actions_*.json")):
        actions = json.loads(f.read_text())
        bundled_json[bare_name(actions["game"])] = actions
    lists = [(parse_game_list(f.read_text(encoding="utf-8")).to_actions(), True)
             for f in game_list_files(games_dir)]
    covered = {a["game"] for a, _ in lists}
    for bare, actions in bundled_json.items():
        named = {**actions, "game": with_console(actions["game"], "playstation")}
        if named["game"] not in covered:
            lists.append((named, False))

    for actions, markdown in lists:
        game, old = actions["game"], bare_name(actions["game"])
        json_rows = _row_set(game_action_rows(bundled_json[old])) if old in bundled_json else None
        if old != game and (stale := shared(old)) and _row_set(stale) in (
                _row_set(game_action_rows(actions)), json_rows):
            for r in stale:
                db.delete(r)
            db.flush()
        stored = shared(game)
        if stored:
            if not (markdown and _row_set(stored) == json_rows):
                continue
            for r in stored:
                db.delete(r)
            db.flush()
        db.add_all(game_action_rows(actions))
        db.flush()      # the session does not autoflush: the next list's query must see these
    db.commit()


def seed_fixtures(db: Session, fixtures_dir: Path, actions_dir: Path):
    imported = []
    for fname, (actions_file, display, template_note) in FIXTURES.items():
        path = fixtures_dir / fname
        if not path.exists():
            print(f"  skip {fname}: not found")
            continue
        if db.scalar(select(M.Profile.id).where(M.Profile.name == display).limit(1)):
            print(f"  skip {fname}: '{display}' already imported")
            continue
        actions = json.loads((actions_dir / actions_file).read_text()) if actions_file else {}
        cfg, _problems = load(str(path))
        p = profile_from_config(db, cfg, game=actions.get("game"))
        p.name = display
        # The owner's PlayStation profiles run DualShock 4 emulation (mode 4) through the
        # Brook Wingman, but none of his files carries an enable_DS3_emulation row: the
        # device takes it from prefs.csv. The seed adds nothing, so a re-export of a
        # device CSV stays byte-identical (decision D1).
        if template_note:
            p.is_template = True
            p.template_note = template_note
        p.notes = f"Imported from fixtures/{fname}"
        p.game_actions = game_action_rows(actions) if actions else []
        p.input_names = [M.InputName(input=k, name=v) for k, v in actions.get("inputs", {}).items()]
        db.add(p)
        db.commit()
        imported.append((p.id, display, len(p.modes)))
        print(f"  imported {fname} -> profile {p.id} '{display}' ({len(p.modes)} modes, {cfg.console}, "
              f"firmware {p.firmware}"
              f"{', starter profile' if p.is_template else ''})")
    return imported


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    with SessionLocal() as db:
        print("seeding catalogs from qsprofile.catalog")
        seed_catalogs(db)
        if "--catalog-only" in argv:
            return 0
        print("seeding shared game-action templates")
        seed_templates(db, settings.actions_dir, settings.games_dir)
        print("importing fixtures")
        seed_fixtures(db, settings.fixtures_dir, settings.actions_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
