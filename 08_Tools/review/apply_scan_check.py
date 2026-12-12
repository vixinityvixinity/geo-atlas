"""Apply the scan check of the claims the independent review marked unsure (PR 61 file) to Core.

Deterministic, idempotent, no model calls. Same layering as apply_independent_review.py:
  * `corrected` claims are demoted to source_record_only (status corrected), carry a `scientific_review`
    block with scope scan_check, and the corrected wording becomes finding FND-<claim id>;
  * `supported` claims get a `scan_check` block only (status, graph_policy untouched);
  * `unsure` claims are untouched. Textbook statement/evidence/hashes are never rewritten.

  python -B -X utf8 08_Tools/review/apply_scan_check.py [--check]
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = [ROOT / "03_Atlas_Core/data", ROOT / "04_Website/src/data"]
SCAN = ROOT / "03_Atlas_Core/review/unsure-scan-check-claude.json"
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}
NOTE = "Textbook statement kept as a source record; scan-checked wording is in the linked finding."

def load(n): return json.loads((DATA[0] / n).read_text(encoding="utf-8"))
def save(n, rows):
    t = json.dumps(rows, indent=2, ensure_ascii=False) + "\n"
    for d in DATA: (d / n).write_text(t, encoding="utf-8", newline="\n")

def run(check=False):
    scan = json.loads(SCAN.read_text(encoding="utf-8"))
    claims, findings = load("claims.json"), load("scientific_findings.json")
    by = {c["id"]: c for c in claims}; have = {f["id"] for f in findings}
    st = {"demoted": 0, "findings_added": 0, "supported_marked": 0, "already": 0, "unsure_untouched": 0}
    for r in scan["claims"]:
        c = by[r["id"]]; v = r["verdict"]
        if v == "unsure": st["unsure_untouched"] += 1; continue
        if "scan_check" in c: st["already"] += 1; continue
        blk = {"reviewer": "Scan check against the printed page (%s, PR 61); model verdict, not independent of Claude" % MODELS[r["checked_by"]],
               "verdict": v, "explanation": r["reason"], "locations": r["locations"], "scope": "scan_check"}
        if v == "supported":
            c["scan_check"] = blk; st["supported_marked"] += 1; continue
        fid = "FND-" + r["id"]; blk["finding"] = fid
        c["scan_check"] = blk
        c["status"] = "corrected"; c["graph_policy"] = "source_record_only"
        c["reason"] = "Scan check: corrected. " + r["reason"] + " " + NOTE
        if fid not in have:
            f = {"id": fid, "subject": c["subject"], "related": c.get("related"), "statement": r["corrected_statement"],
                 "evidence": c["evidence"], "corrects_claim": r["id"], "scientific_sources": [],
                 "scientific_review": {k: v2 for k, v2 in blk.items() if k != "finding"}}
            if c.get("claim_sha256"): f["claim_sha256"] = c["claim_sha256"]
            findings.append(dict(sorted(f.items()))); have.add(fid); st["findings_added"] += 1
        st["demoted"] += 1
    if not check: save("claims.json", claims); save("scientific_findings.json", findings)
    return st

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true")
    print(json.dumps(run(ap.parse_args().check), indent=1))
