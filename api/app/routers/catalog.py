from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from qsprofile import catalog as C, labels as L
from qsprofile.i18n import translator
from qsprofile.preferences import CATEGORY_IDS
from .. import models as M, schemas as S
from ..bridge import known_input, known_output, known_function
from ..db import get_session

router = APIRouter(tags=["catalog"])


@router.get("/catalog", response_model=S.CatalogOut)
def get_catalog(lang: str | None = None, db: Session = Depends(get_session)):
    """Every keyword the editor may offer, with its friendly words in `lang` (en, es,
    fr, de, pt-BR, ja, zh-CN, ko; English when missing or unknown, and for any word a
    language has not translated yet). Only words change with the language: keywords,
    ids, groups and every other field are the same in all of them."""
    inputs = db.scalars(select(M.InputCatalog).order_by(M.InputCatalog.sort_order)).all()
    outputs = db.scalars(select(M.OutputCatalog).order_by(M.OutputCatalog.sort_order, M.OutputCatalog.name)).all()
    functions = db.scalars(select(M.FunctionCatalog).order_by(M.FunctionCatalog.sort_order)).all()
    # the tables also hold words an imported file brought in that the firmware does not
    # know (bridge.UNKNOWN). The editor builds its pickers from this response, so only
    # what core knows is served: a stored typo is shown on its row, never offered.
    inputs = [i for i in inputs if known_input(i.name)]
    outputs = [o for o in outputs if known_output(o.name)]
    functions = [f for f in functions if known_function(f.name)]
    t = translator(lang)
    input_entries = [S.InputEntry.model_validate(i, from_attributes=True) for i in inputs]
    output_entries = [S.OutputEntry.model_validate(o, from_attributes=True) for o in outputs]
    function_entries = [S.FunctionEntry.model_validate(f, from_attributes=True) for f in functions]
    if t.lang != "en":
        # The English rows are as seeded; another language says each word again from
        # core's language files (qsprofile.labels), English where it has none yet. A
        # kb_* / ir_* word outside core's lists keeps the row's own label (its keyword).
        for i in input_entries:
            i.label = L.input_label(i.name, t) or i.label
            if i.kind == "digital":
                i.jack = L.digital_jack(int(i.name.rsplit("_", 1)[1]), t)
        for o in output_entries:
            o.label = L.output_label(o.name, t) or o.label
        for f in function_entries:
            f.description = L.function_description(f.name, t) or f.description
    return S.CatalogOut(
        inputs=input_entries,
        outputs=output_entries,
        functions=function_entries,
        tubes={k: L.tube(k, t) for k in C.TUBES}, tube_order=C.TUBE_ORDER,
        joystick_directions=C.JOY_DIRS, joystick_zones=C.JOY_ZONES,
        digital_jacks={n: L.digital_jack(n, t) for n in C.DIGITAL_JACKS}, xbox_to_ps=C.XBOX_TO_PS,
        no_xbox_equivalent=sorted(C.NO_XBOX_EQUIVALENT),
        mode_change_outputs=sorted(C.MODE_CHANGE_OUTPUTS),
        output_families={"keyboard": C._KB_RE.pattern, "ir": C._IR_RE.pattern},
        # each preference also carries `category_id`, and preference_category_ids runs
        # beside preference_categories: a page groups by the id, which no language changes
        preferences={k: L.preference(k, t) for k in C.PREFERENCES},
        preference_categories=[L.preference_category(c, t) for c in C.PREFERENCE_CATEGORIES],
        preference_category_ids=[CATEGORY_IDS[c] for c in C.PREFERENCE_CATEGORIES],
        mode_overridable=sorted(C.MODE_OVERRIDABLE),
        emulation_modes={n: L.emulation_mode(n, t) for n in C.EMULATION_MODES},
        hidden_drive_modes={fw: sorted(ms) for fw, ms in C.HIDDEN_DRIVE_MODES.items()},
        firmware_versions=list(C.FIRMWARE_VERSIONS), default_firmware=C.DEFAULT_FIRMWARE,
        legacy_inputs={n: L.legacy_input(n, t) for n in C.LEGACY_INPUTS},
        limits={"max_modes": C.MAX_MODES, "max_rows_per_mode": C.MAX_ROWS_PER_MODE,
                "max_keyword_chars": C.MAX_KEYWORD_CHARS, "max_line_bytes": C.MAX_LINE_BYTES,
                "max_function_param": C.MAX_FUNCTION_PARAM},
    )
