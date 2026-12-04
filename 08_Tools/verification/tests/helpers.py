import copy
import json
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent
TOOLS = TESTS.parent
FIXTURE = TESTS / "fixtures" / "core_min"
sys.path.insert(0, str(TOOLS))

from tgeo_tools.loader import CoreSource  # noqa: E402

_CACHE = {}


def fixture():
    """Fresh deep copy of the minimal valid Core fixture: (manifest, data)."""
    if "core" not in _CACHE:
        _CACHE["core"] = CoreSource(FIXTURE).load()
    return copy.deepcopy(_CACHE["core"])


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def page(source="SRC-A", pdf_page=3, text="Aeolian processes shape dunes.", status="unreviewed", **extra):
    rec = {"source_id": source, "pdf_page": pdf_page, "printed_page": pdf_page + 7, "text_raw": text,
           "text_reviewed": text if status == "reviewed" else None, "review_status": status}
    rec.update(extra)
    return rec
