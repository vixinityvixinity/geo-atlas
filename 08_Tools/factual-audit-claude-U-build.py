"""Primary-source recheck (U batches) of quarantined Phase C claims.
  merge SCRATCH BATCH RESULT.json...   merge recheck results into the original reader entries -> SCRATCH/BATCH-reader.json
  build SCRATCH BATCH                  run the Phase C build checks on SCRATCH/BATCH-reader.json (needs a fresh
                                       SCRATCH/BATCH-urls.json from factual-audit-claude-urlcheck.py) and write
                                       factual-audit-claude-BATCH.{register,scan-checked,extraction,quarantine}.json
Fields kept from the original entry: claim_id, page, locator, subject, concept_id, english_gloss and (unless the
recheck re-cropped the scan) original_thai. The recheck replaces verdict, finding, evidence and uncertainty.
"""
import importlib.util, json, sys, tempfile
from pathlib import Path

T = Path(__file__).resolve().parent
load = lambda p: json.loads(Path(p).read_text("utf-8-sig"))
REPLACE = ("verdict", "finding", "suggested_thai", "uncertainty", "issue_types", "evidence")


def merge(scratch, batch, results):
    S = Path(scratch)
    orig = {c["entry"]["claim_id"]: c for c in load(S / "U-claims.json")["claims"]}
    upd = {}
    for f in results:
        for r in load(f)["claims"]:
            if r["claim_id"] in upd:
                sys.exit(f"STOP: {r['claim_id']} in two result files")
            upd[r["claim_id"]] = r
    unknown = sorted(set(upd) - set(orig))
    if unknown:
        sys.exit(f"STOP: unknown claim ids {unknown}")
    pages, stats = {}, {}
    for cid, c in orig.items():
        e = dict(c["entry"])
        r = upd.get(cid)
        if r:
            e["prior_review_note"] = e.pop("review_note", None)
            for k in REPLACE:
                if k in r:
                    e[k] = r[k]
            if r.get("original_thai"):
                if not r.get("scan_checked"):
                    sys.exit(f"STOP: {cid} changes original_thai without a scan check")
                e["original_thai"] = r["original_thai"]
            e["scan_checked"] = bool(e.get("scan_checked")) or bool(r.get("scan_checked"))
            if e.get("verdict") != "unresolved" and not e.get("scan_checked"):
                e["verdict"] = "unresolved"
                r["recheck_note"] = (r.get("recheck_note") or "") + " [merge: kept unresolved, passage not scan-checked]"
            e["recheck_note"] = r.get("recheck_note")
            e.pop("reused_from", None) if r.get("evidence") else None
        else:
            e["recheck_note"] = "not rechecked"
        stats[e["verdict"]] = stats.get(e["verdict"], 0) + 1
        pages.setdefault(c["page_id"], {"page_id": c["page_id"], "page_kind": c["page_kind"], "register": []})["register"].append(e)
    out = S / f"{batch}-reader.json"
    out.write_text(json.dumps({"batch": batch, "source": "primary-source recheck of quarantined Phase C claims",
                               "pages": list(pages.values())}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"claims": len(orig), "rechecked": len(upd), "pages": len(pages), "verdicts": stats}))


def build(scratch, batch):
    reader = Path(scratch) / f"{batch}-reader.json"
    spec = importlib.util.spec_from_file_location("phasec", T / "factual-audit-claude-phaseC.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    pages = [p["page_id"] for p in load(reader)["pages"]]
    tmp = Path(tempfile.mkdtemp()) / "progress.json"
    tmp.write_text(json.dumps({"batches": {batch: {"pages": pages}}}), encoding="utf-8")
    m.PROGRESS = tmp
    m.build(batch, str(reader))


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    {"merge": lambda: merge(a[0], a[1], a[2:]), "build": lambda: build(a[0], a[1])}[cmd]()
