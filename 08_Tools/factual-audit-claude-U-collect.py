"""Collect every quarantined Phase C claim with its reader entry, for primary-source rechecking.
Usage: factual-audit-claude-U-collect.py SCRATCH_PHASEC_DIR OUT.json [GROUPS]
Writes OUT.json (all claims) and OUT-gN.json group files (balanced by batch order)."""
import json, sys
from pathlib import Path

T = Path(__file__).resolve().parent
S, out = Path(sys.argv[1]), Path(sys.argv[2])
groups = int(sys.argv[3]) if len(sys.argv) > 3 else 4
load = lambda p: json.loads(Path(p).read_text("utf-8-sig"))
claims = []
for q in sorted(T.glob("factual-audit-claude-C??.quarantine.json")):
    b = load(q)["batch"]
    qids = load(q)["claims"]
    reader = load(S / f"{b}-reader.json")
    for pg in reader["pages"]:
        for r in pg.get("register", []):
            if r["claim_id"] in qids:
                claims.append({"batch": b, "page_id": pg["page_id"], "page_kind": pg.get("page_kind"),
                               "quarantine_reason": qids[r["claim_id"]]["reason"], "entry": r,
                               "scan": f"02_OCR/outputs/ocr/batch/300dpi/{pg['page_id']}/scan.png"})
found = {c["entry"]["claim_id"] for c in claims}
expected = {cid for q in T.glob("factual-audit-claude-C??.quarantine.json") for cid in load(q)["claims"]}
out.write_text(json.dumps({"count": len(claims), "missing": sorted(expected - found), "claims": claims},
                          ensure_ascii=False, indent=1), encoding="utf-8")
size = -(-len(claims) // groups)
for i in range(groups):
    part = claims[i * size:(i + 1) * size]
    out.with_name(f"{out.stem}-g{i + 1}.json").write_text(json.dumps({"claims": part}, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({"claims": len(claims), "missing": sorted(expected - found), "group_size": size}))
