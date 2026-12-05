"""Check a snapshot after a Phase C delivery: counts, expected claim IDs present, quarantined IDs absent.
Usage: factual-audit-claude-snapcheck.py VERSION BATCH [EXTRA_SCAN_CHECKED ...]"""
import json, sys
from pathlib import Path

T = Path(__file__).resolve().parent
sys.path.insert(0, str(T))
from atlas_ingest import digest, encode  # noqa: E402


def load(p):
    return json.loads(Path(p).read_text("utf-8-sig"))


version, batch, *extra = sys.argv[1:]
snap = T / "atlas-snapshots" / version
claims = {c["id"]: c for c in load(snap / "claims.json")}
findings = {f["id"]: f for f in load(snap / "scientific_findings.json")}
want = [*[c for x in extra for c in load(x)], *load(T / f"factual-audit-claude-{batch}.scan-checked.json")]
verdicts = {v["claim_id"]: v for v in load(T / f"factual-audit-claude-{batch}.verdicts.json")}
quar = load(T / f"factual-audit-claude-{batch}.quarantine.json")["claims"]
errors = []
for c in want:
    h, v = digest(encode(c)), verdicts.get(c["id"])
    where = claims if v and v["status"] == "approved" else findings
    if c["id"] not in where or where[c["id"]].get("claim_sha256") != h:
        errors.append(f"{c['id']}: missing or hash differs in {'claims' if where is claims else 'findings'}")
errors += [f"{q}: quarantined but present" for q in quar if q in claims or q in findings]
print(json.dumps({"version": version, "claims": len(claims), "scientific_findings": len(findings),
                  "checked": len(want), "quarantined_absent": len(quar), "errors": errors}))
sys.exit(1 if errors else 0)
