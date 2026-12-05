"""Deterministic delivery steps for Fact Audit batches (issue 3). Every output is a NEW file.

  verify   QUEUE CLAIMS OUT     excerpt verifications for queue rows 'quote_requires_scan_verification';
                                transcript = the claim's scan-checked quote. Stops on hash mismatch.
  verdicts QUEUE CLAIMS OUT     verdicts for queue rows 'scientific_audit_required', taken from each claim's
                                audit_handoff.record: supported -> approved; correct/qualify/update/
                                correct_and_update -> corrected (finding + evidence URLs required);
                                unresolved -> skipped (listed). Stops on hash mismatch.
  hash     CLAIMS               print claim_sha256 per claim (same encoding as atlas_ingest.digest(encode(...)))
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atlas_ingest import digest, encode  # noqa: E402

TRANSCRIPT_REVIEWER = "Claude (visual scan check)"
VERDICT_REVIEWER = "Claude (Fact Audit record)"


def load(p):
    return json.loads(Path(p).read_text("utf-8-sig"))


def write_new(path, value):
    path = Path(path)
    if path.exists():
        sys.exit(f"Refusing to overwrite {path}")
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def rows(queue, reason):
    out = [r for r in load(queue)["review_queue"] if "claim_id" in r]
    bad = [f"{r['claim_id']}: {r['reason']}" for r in out if r["reason"] != reason]
    if bad:
        sys.exit("STOP: unexpected queue reasons:\n" + "\n".join(bad))
    return out


def claims_by_id(path):
    return {c["id"]: c for c in load(path)}


def check_hash(row, claim):
    h = digest(encode(claim))
    if h != row["claim_sha256"]:
        sys.exit(f"STOP: {row['claim_id']} claim_sha256 mismatch queue={row['claim_sha256']} local={h}")


def verify(queue, claims, out):
    claims = claims_by_id(claims)
    result = []
    for r in rows(queue, "quote_requires_scan_verification"):
        c = claims[r["claim_id"]]
        check_hash(r, c)
        reviewer = c["audit_handoff"].get("scan_packet", {}).get("record", {}).get("reviewer") or TRANSCRIPT_REVIEWER
        result.append({"claim_id": r["claim_id"], "source_id": r["source_id"], "pdf_page": r["pdf_page"],
                       "revision": r["revision"], "claim_sha256": r["claim_sha256"], "reviewer": reviewer,
                       "status": "verified", "transcript": c["quote"]})
    write_new(out, result)
    print(json.dumps({"verifications": len(result)}))


def verdicts(queue, claims, out):
    claims = claims_by_id(claims)
    result, skipped = [], {}
    for r in rows(queue, "scientific_audit_required"):
        c = claims[r["claim_id"]]
        check_hash(r, c)
        rec = c["audit_handoff"]["record"]
        scope = c["audit_handoff"].get("scan_packet", {}).get("record", {})
        sources = [{"url": e["url"], "locator": e["locator"], "title": e.get("title")} for e in rec.get("evidence", [])]
        base = (f"Audit verdict (record dated {c['audit_handoff']['audit_date']}): {rec['verdict']}; "
                f"issue types: {', '.join(rec.get('issue_types', [])) or 'none'}. Finding: {rec.get('finding')} "
                f"Uncertainty: {rec.get('uncertainty') or 'none stated'}")
        if scope.get("reference_date"):
            base += f" Reference date: {scope['reference_date']}."
        if scope.get("qualification"):
            base += f" Qualification: {scope['qualification']}"
        if rec["verdict"] == "unresolved":
            skipped[r["claim_id"]] = "audit verdict unresolved"
            continue
        if not sources or any(not s["url"].startswith(("https://", "http://")) or not s["locator"] for s in sources):
            sys.exit(f"STOP: {r['claim_id']} missing evidence URL/locator")
        if rec["verdict"] == "supported":
            row = {"claim_id": r["claim_id"], "claim_sha256": r["claim_sha256"], "reviewer": VERDICT_REVIEWER,
                   "status": "approved", "rationale": base}
        else:
            if not rec.get("finding"):
                sys.exit(f"STOP: {r['claim_id']} corrected verdict without finding")
            row = {"claim_id": r["claim_id"], "claim_sha256": r["claim_sha256"], "reviewer": VERDICT_REVIEWER,
                   "status": "corrected", "finding": rec["finding"], "scientific_sources": sources,
                   "audit_verdict": rec["verdict"],
                   "rationale": base + " Original textbook statement kept separately in the claim record."}
        result.append(row)
    write_new(out, result)
    print(json.dumps({"verdicts": len(result), "skipped": skipped}, ensure_ascii=False))


def hashes(claims):
    print(json.dumps({c["id"]: digest(encode(c)) for c in load(claims)}, indent=1))


if __name__ == "__main__":
    {"verify": verify, "verdicts": verdicts, "hash": hashes}[sys.argv[1]](*sys.argv[2:])
