"""Batch 2, any scan-check group: derive scan-checked claims, verifications, verdict drafts.

Generalised from factual-audit-claude-batch2-g1-build.py (unchanged). Same logic; the group
number is an argument. Each phase writes one NEW file and refuses to overwrite.
  derive   GROUP REVIEW MAPPING GROUPS TRANSCRIPTS OUT
  verify   QUEUE TRANSCRIPTS OUT
  verdicts QUEUE DERIVED VERIFICATIONS OUT
"""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "g1build", Path(__file__).with_name("factual-audit-claude-batch2-g1-build.py"))
g1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g1)


def derive(group, review, mapping, groups, transcripts, out):
    index = int(group) - 1
    data = g1.load(groups)
    if data["groups"][index]["group"] != int(group):
        sys.exit("Group index mismatch")
    # g1.derive reads groups[0]; hand it a one-group view without touching the file.
    with tempfile.TemporaryDirectory() as folder:
        view = Path(folder) / "group.json"
        view.write_text(json.dumps({"groups": [data["groups"][index]]}, ensure_ascii=False), encoding="utf-8")
        g1.derive(review, mapping, view, transcripts, out)


if __name__ == "__main__":
    phase = sys.argv[1]
    if phase == "derive":
        derive(*sys.argv[2:])
    else:
        {"verify": g1.verify, "verdicts": g1.verdicts}[phase](*sys.argv[2:])
