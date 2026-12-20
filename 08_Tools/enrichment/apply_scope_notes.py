"""Write the drafted NAV heading scope notes (proposals/descriptions-missing/scope.jsonl, Haiku, PR 72 era) into headings.json.
$0, deterministic, idempotent. Notes stay provisional: scope_note + scope_note_status. Existing notes are never overwritten.
  python apply_scope_notes.py [--check]
"""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
hp = R / "03_Atlas_Core/data/headings.json"
heads = json.loads(hp.read_text(encoding="utf-8-sig"))
notes = {}
for l in (R / "03_Atlas_Core/proposals/descriptions-missing/scope.jsonl").read_text(encoding="utf-8").splitlines():
    if l.strip():
        r = json.loads(l); notes[r["id"]] = r["scope_note"]
n = 0
for h in heads:
    if h["id"] in notes and not h.get("scope_note"):
        h["scope_note"] = notes[h["id"]]; h["scope_note_status"] = "model_drafted_provisional"; n += 1
print("scope notes written %d of %d headings (%d notes available)" % (n, len(heads), len(notes)))
if "--check" not in sys.argv:
    hp.write_text(json.dumps(heads, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
