"""Game lists: what each controller button does in a game, per game mode.

A game list is the shared set of game actions for one game (rows of `game_actions`
with no profile). The bundled ones are seeded from `actions/` at start: the
`actions_*.json` files and the Markdown game lists (`*.md`, docs/file-format.md
"Game lists"). People add their own by uploading a Markdown game list; uploading one
for a game that already has a list replaces it. A profile's own game actions are
never touched by any of this: the editor copies a game mode's actions into the
profile when it makes a QuadStick mode for it.

The bundled Markdown files are also offered as they are, as samples to start a list
of one's own from (GET /games/samples).
"""
from pathlib import Path

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from qsprofile.games import GameListError, parse_game_list

from .. import models as M, schemas as S
from ..db import get_session
from ..errors import fail
from ..headers import export_path_header
from ..seed import game_action_rows, game_list_files
from ..settings import settings
from ..uploads import read_capped
from .profiles import _export_target, write_atomically

router = APIRouter(prefix="/games", tags=["games"])

# A game list is a page of text; this is far more than any real one.
MAX_GAME_LIST_BYTES = 256 * 1024


def _game_out(game: str, rows: list[M.GameAction]) -> S.GameOut:
    general: dict[str, str] = {}
    modes: dict[str, dict[str, str]] = {}
    for r in rows:                                   # by id: the order they were written
        if r.mode_name:
            modes.setdefault(r.mode_name, {})[r.output] = r.action
        else:
            general[r.output] = r.action
    return S.GameOut(game=game, outputs=general,
                     modes=[S.GameMode(name=n, actions=a) for n, a in modes.items()])


def _shared(db: Session, game: str | None = None) -> list[M.GameAction]:
    q = select(M.GameAction).where(M.GameAction.profile_id.is_(None))
    if game is not None:
        q = q.where(M.GameAction.game == game)
    return list(db.scalars(q.order_by(M.GameAction.id)))


def _samples() -> dict[str, str]:
    """File name -> game, for every bundled Markdown list (games/*.md)."""
    out = {}
    for f in game_list_files(settings.games_dir):
        try:
            out[f.name] = parse_game_list(f.read_text(encoding="utf-8")).game
        except (GameListError, OSError, UnicodeDecodeError):
            continue                     # tests/test_game_lists.py keeps every one valid
    return out


# Declared before /{game}, which would otherwise take "samples" for a game's name.
@router.get("/samples", response_model=list[S.GameSample])
def list_samples():
    """The bundled game lists, to download one as a sample: the game and its file."""
    samples = _samples()
    return [S.GameSample(game=g, file=f) for f, g in sorted(samples.items(), key=lambda x: x[1].casefold())]


@router.get("/samples/{file}")
def download_sample(file: str):
    """One bundled game list, byte for byte. Only a file `GET /games/samples` names:
    nothing else under games/ (or anywhere) is served. Written to exports/ like every
    other download, so the desktop app hands it over the same way (its Save dialog)."""
    if file not in _samples():
        raise fail(404, "game_sample_not_found", file=file[:60])
    data = (settings.games_dir / file).read_bytes()
    out = _export_target(file)
    write_atomically(out, lambda path: Path(path).write_bytes(data))
    return Response(data, media_type="text/markdown; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{file}"',
                             "X-Export-Path": export_path_header(out)})


@router.get("", response_model=list[S.GameSummary])
def list_games(db: Session = Depends(get_session)):
    """Every game list by name, with its game modes' names: enough to search and pick
    from, and small however many games there are. GET /games/{game} serves one whole."""
    modes: dict[str, list[str]] = {}
    rows = db.execute(select(M.GameAction.game, M.GameAction.mode_name)
                      .where(M.GameAction.profile_id.is_(None)).order_by(M.GameAction.id))
    for game, mode in rows:
        names = modes.setdefault(game, [])
        if mode and mode not in names:
            names.append(mode)
    return [S.GameSummary(game=g, modes=modes[g]) for g in sorted(modes, key=str.casefold)]


@router.get("/{game}", response_model=S.GameOut)
def get_game(game: str, db: Session = Depends(get_session)):
    """One game list: what each button does in each of its game modes."""
    rows = _shared(db, game)
    if not rows:
        raise fail(404, "game_not_found", game=game)
    return _game_out(game, rows)


@router.post("/import", response_model=S.GameImportOut, status_code=201)
async def import_game(file: UploadFile = File(...), db: Session = Depends(get_session)):
    """Upload a Markdown game list; it replaces the list of the same game, if any."""
    if Path(file.filename or "").suffix.lower() not in (".md", ".markdown", ".txt"):
        raise fail(415, "game_list_wrong_type")
    data = await read_capped(file, MAX_GAME_LIST_BYTES)
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise fail(422, "file_unreadable", file=file.filename, reason=e)
    try:
        gl = parse_game_list(text)
    except GameListError as e:
        raise fail(422, "game_list_invalid", file=file.filename, problem=e.msg)
    # the same game, however it was capitalised before, is replaced rather than doubled
    same = [g for g in db.scalars(select(M.GameAction.game).where(M.GameAction.profile_id.is_(None))
                                  .distinct()) if g.casefold() == gl.game.casefold()]
    if same:
        db.execute(delete(M.GameAction).where(M.GameAction.profile_id.is_(None), M.GameAction.game.in_(same)))
    db.add_all(game_action_rows(gl.to_actions()))
    db.commit()
    warnings = [S.Coded(message=str(w), code=w.code, params=w.to_json()["params"]) for w in gl.warnings]
    return S.GameImportOut(game=_game_out(gl.game, _shared(db, gl.game)), replaced=bool(same),
                           warnings=warnings)


@router.delete("/{game}", status_code=204)
def delete_game(game: str, db: Session = Depends(get_session)):
    """Remove a game list. Profiles keep the game actions they already copied."""
    if not _shared(db, game):
        raise fail(404, "game_not_found", game=game)
    db.execute(delete(M.GameAction).where(M.GameAction.profile_id.is_(None), M.GameAction.game == game))
    db.commit()
