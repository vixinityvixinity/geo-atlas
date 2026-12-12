"""Apply the independent scientific review (03_Atlas_Core/review/independent-claim-review-codex.json) to Core.

Deterministic and idempotent; no model calls. Layers stay separate:
  * the textbook claim's `statement`, `evidence`, hashes are never rewritten;
  * every `corrected` or `wrong` claim is demoted from the audited graph to `source_record_only`
    (status `corrected` / `flagged`) and carries a `scientific_review` block;
  * the corrected wording becomes a scientific finding `FND-<claim id>` (derived id, not allocated);
  * the two corrected scientific findings get the new wording; the earlier text is kept as `superseded_statement`.
`unsure` and `supported` records are untouched.

  python -B -X utf8 08_Tools/review/apply_independent_review.py [--check]
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = [ROOT / "03_Atlas_Core/data", ROOT / "04_Website/src/data"]
REVIEW = ROOT / "03_Atlas_Core/review/independent-claim-review-codex.json"
REVIEWER = "Independent scientific review (Codex GPT-6.3 Astra, PR 59, snapshot of PR 58); scans not inspected"
NOTE = "Textbook statement kept as a source record; scientific wording is in the linked finding."
INSTRUCTION = re.compile(r"\s*(?<=[.!?])\s+(?:Specify|Use a|Use the|Check|Cite)\b[^.]*\.?\s*$")

def sha(text): return hashlib.sha256(text.encode("utf-8")).hexdigest()

def load(name): return json.loads((DATA[0] / name).read_text(encoding="utf-8"))

def save(name, rows):
    text = json.dumps(rows, indent=2, ensure_ascii=False) + "\n"
    for folder in DATA: (folder / name).write_text(text, encoding="utf-8", newline="\n")

def clean(text):
    """Drop a trailing instruction sentence ('Specify ...'); the finding states facts only."""
    out = INSTRUCTION.sub("", text).strip()
    return out if out != text else text

def run(check=False):
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    refs = review["references"]
    claims, findings = load("claims.json"), load("scientific_findings.json")
    by_claim = {c["id"]: c for c in claims}; by_find = {f["id"]: f for f in findings}
    have = set(by_find)
    stats = {"claims_demoted": 0, "findings_added": 0, "findings_reworded": 0, "already": 0, "trimmed": [], "skipped": []}
    def sources(r):
        out = []
        for key in r["references"]:
            ref = refs[key]; out.append({"title": ref["title"], "url": ref["url"], "locator": ref["locator"]})
        return out
    def block(r, finding_id=None):
        b = {"reviewer": REVIEWER, "verdict": r["verdict"], "explanation": r["explanation"],
             "reviewed_statement_sha256": r["statement_sha256"], "scope": r["scope"], "scan_status": r["scan_status"]}
        if finding_id: b["finding"] = finding_id
        if r["scope"] != "scientific_content": b["needs_scan_check"] = True
        return b
    for r in review["claims"]:
        if r["verdict"] not in ("corrected", "wrong"): continue
        c = by_claim[r["id"]]
        if sha(c["statement"]) != r["statement_sha256"]:
            stats["skipped"].append(r["id"]); continue
        fid = "FND-" + r["id"]
        if "scientific_review" in c and fid in have: stats["already"] += 1; continue
        text = clean(r["corrected_statement"])
        if text != r["corrected_statement"]: stats["trimmed"].append(r["id"])
        c["scientific_review"] = block(r, fid)
        c["status"] = "corrected" if r["verdict"] == "corrected" else "flagged"
        c["graph_policy"] = "source_record_only"
        c["reason"] = ("Independent review: " + r["verdict"] + ". " + r["explanation"] + " " + NOTE)
        f = {"id": fid, "subject": c["subject"], "related": c.get("related"), "statement": text,
             "evidence": c["evidence"], "corrects_claim": r["id"], "scientific_sources": sources(r),
             "scientific_review": block(r)}
        if c.get("claim_sha256"): f["claim_sha256"] = c["claim_sha256"]
        findings.append(dict(sorted(f.items()))); have.add(fid)
        stats["claims_demoted"] += 1; stats["findings_added"] += 1
    for r in review["scientific_findings"]:
        if r["verdict"] != "corrected": continue
        f = by_find[r["id"]]
        if "scientific_review" in f: stats["already"] += 1; continue
        if sha(f["statement"]) != r["statement_sha256"]: stats["skipped"].append(r["id"]); continue
        text = clean(r["corrected_statement"])
        if text != r["corrected_statement"]: stats["trimmed"].append(r["id"])
        f["superseded_statement"] = f["statement"]; f["statement"] = text
        f["scientific_review"] = block(r)
        f["scientific_sources"] = f.get("scientific_sources", []) + [s for s in sources(r) if s["url"] not in {x["url"] for x in f.get("scientific_sources", [])}]
        stats["findings_reworded"] += 1
    if stats["skipped"]: print("hash mismatch, skipped:", stats["skipped"]); return 1, stats
    if not check: save("claims.json", claims); save("scientific_findings.json", findings)
    return 0, stats

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true")
    code, stats = run(ap.parse_args().check); print(json.dumps(stats, indent=1)); sys.exit(code)
