"""Read-only inventory of non-supported Fact Audit claims (batch 2).

For each claim: (a) scan packet / scan-checked transcript under the staged outputs,
(b) quote matches OCR or that transcript after atlas_ingest normalization,
(c) proposed concept mapping, (d) finding plus evidence URLs.
Writes one new JSON file; refuses to overwrite.

usage: factual-audit-claude-batch2-inventory.py CLAIMS STAGED_DIR OCR_BATCH_DIR OUT
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas_ingest import digest, encode, normalized  # noqa: E402

SCAN_KEYS = ("scan_packet", "scan_excerpt", "transcript")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def walk(node, ids, found, filename):
    if isinstance(node, dict):
        identifier = node.get("claim_id") or node.get("id")
        if identifier in ids and any(key in node for key in SCAN_KEYS):
            text = node.get("transcript") or node.get("scan_excerpt")
            if isinstance(node.get("scan_packet"), dict):
                text = text or node["scan_packet"].get("record", {}).get("scan_excerpt")
            found.setdefault(identifier, []).append(
                {"file": filename, "keys": sorted(k for k in SCAN_KEYS if k in node),
                 "text": text if isinstance(text, str) else None})
        for value in node.values():
            walk(value, ids, found, filename)
    elif isinstance(node, list):
        for value in node:
            walk(value, ids, found, filename)


def main(claims_path, staged_dir, batch_dir, out_path):
    out = Path(out_path)
    if out.exists():
        sys.exit(f"Refusing to overwrite {out}")
    claims = [row for row in load(claims_path)
              if row["audit_handoff"]["record"]["verdict"] != "supported"]
    ids = {row["id"] for row in claims}
    if len(ids) != len(claims):
        sys.exit("Duplicate claim IDs")
    found = {}
    for path in sorted(Path(staged_dir).glob("*.json")):
        walk(load(path), ids, found, path.name)
    rows, gaps, per_verdict = [], Counter(), Counter()
    for claim in sorted(claims, key=lambda row: row["id"]):
        handoff = claim["audit_handoff"]
        record = handoff["record"]
        page = Path(batch_dir) / claim["page_id"]
        quote = normalized(claim["quote"])
        ocr = [engine for engine in ("paddle", "tesseract")
               if (page / f"{engine}.txt").is_file()
               and quote in normalized((page / f"{engine}.txt").read_text(encoding="utf-8-sig"))]
        packets = found.get(claim["id"], [])
        transcript_match = any(p["text"] and normalized(p["text"]) == quote for p in packets)
        subject = claim.get("subject", {})
        mapping = (handoff.get("concept_review", {}).get("status") == "proposed"
                   or subject.get("namespace", "viewer-v01") != "factual-audit-unmapped")
        urls = [e for e in record.get("evidence", [])
                if str(e.get("url", "")).startswith(("https://", "http://")) and e.get("locator")]
        checks = {"a_scan_packet": bool(packets),
                  "b_quote_matches": bool(ocr) or transcript_match,
                  "c_concept_mapping": mapping,
                  "d_finding_and_evidence": bool(str(record.get("finding") or "").strip()) and bool(urls)}
        for key, ok in checks.items():
            if not ok:
                gaps[key] += 1
        per_verdict[record["verdict"]] += 1
        rows.append({"claim_id": claim["id"], "verdict": record["verdict"],
                     "claim_sha256": digest(encode(claim)), "page_id": claim["page_id"],
                     "scan_path": record.get("scan_path"), "scan_status": record.get("scan_status"),
                     **checks, "complete": all(checks.values()),
                     "quote_ocr_engines": ocr, "quote_matches_transcript": transcript_match,
                     "scan_packet_sources": [{"file": p["file"], "keys": p["keys"]} for p in packets],
                     "subject": subject, "evidence_urls": len(urls)})
    complete = [r["claim_id"] for r in rows if r["complete"]]
    report = {"claims_file": str(claims_path), "claims_total": len(rows),
              "per_verdict": dict(sorted(per_verdict.items())),
              "missing_per_check": {k: gaps[k] for k in ("a_scan_packet", "b_quote_matches",
                                                          "c_concept_mapping", "d_finding_and_evidence")},
              "complete_count": len(complete), "complete_claim_ids": complete,
              "complete_per_verdict": dict(Counter(r["verdict"] for r in rows if r["complete"])),
              "gap_patterns": dict(Counter(
                  "+".join(k for k in ("a_scan_packet", "b_quote_matches", "c_concept_mapping",
                                       "d_finding_and_evidence") if not r[k]) or "none"
                  for r in rows)),
              "claims": rows}
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("claims", "complete_claim_ids")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:])
