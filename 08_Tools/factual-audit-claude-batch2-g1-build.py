"""Batch 2 group 1: derive scan-checked claims, verifications and verdict drafts.

Phases (each writes one NEW file; refuses to overwrite):
  derive   REVIEW MAPPING GROUPS TRANSCRIPTS OUT
  verify   QUEUE TRANSCRIPTS OUT          (claim_sha256/revision copied from a dry-run queue)
  verdicts QUEUE DERIVED VERIFICATIONS OUT (status 'corrected'; finding/sources copied from audit record)
Never alters audit records, IDs or original Thai; only adds subject id, scan_packet,
concept_review and (where the scan differs) the scan-exact quote.
"""
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OCR = ROOT / "02_OCR" / "outputs" / "ocr"
CORE = ROOT / "03_Atlas_Core" / "data"
REVIEWER = "Claude (visual scan check)"
VERDICT_REVIEWER = "Claude (from audit record)"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_new(path, value):
    path = Path(path)
    if path.exists():
        sys.exit(f"Refusing to overwrite {path}")
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def concept_labels():
    manifest = load(CORE / "manifest.json")
    concepts = load(CORE / manifest["files"]["concepts"])
    return {row["id"]: row["label"].get("en") or next(iter(row["label"].values())) for row in concepts}


def derive(review, mapping, groups, transcripts, out):
    claims = {row["id"]: row for row in load(review)}
    mapping = load(mapping)
    transcripts = load(transcripts)["transcripts"]
    labels = concept_labels()
    derived, skipped, flagged = [], {}, []
    for entry in load(groups)["groups"][0]["claims"]:
        identifier = entry["claim_id"]
        concept = mapping.get(identifier)
        if concept is None:
            skipped[identifier] = "concept mapping null"
            continue
        if concept not in labels:
            sys.exit(f"{identifier}: concept {concept} not in Core")
        if identifier not in transcripts:
            sys.exit(f"{identifier}: no transcript")
        claim = copy.deepcopy(claims[identifier])
        record = claim["audit_handoff"]["record"]
        excerpt = transcripts[identifier]["scan_excerpt"]
        scan = OCR / record["scan_path"]
        differs_quote = excerpt != claim["quote"]
        differs_original = excerpt != record["original_thai"]
        if differs_original:
            flagged.append(identifier)
        claim["subject"] = {"id": concept, "label": labels[concept]}
        claim["audit_handoff"]["concept_review"] = {
            "status": "proposed", "rationale": "ChatGPT concept mapping (08_Tools/factual-audit-claude-batch2-mapping.json)"}
        claim["audit_handoff"]["scan_packet"] = {
            "schema_version": 1,
            "scan_sha256": hashlib.sha256(scan.read_bytes()).hexdigest(),
            "record": {
                "claim_id": identifier, "page_id": claim["page_id"], "source_id": claim["source_id"],
                "pdf_page": claim["pdf_page"], "printed_page": claim.get("printed_page"),
                "locator": claim["locator"], "region_ids": record.get("region_ids", []),
                "scan_path": record["scan_path"], "previous_staged_quote": claim["quote"],
                "scan_excerpt": excerpt, "quote_update_required": differs_quote,
                "original_thai": record["original_thai"],
                "scan_differs_from_original_thai": differs_original,
                "scan_note": transcripts[identifier]["note"],
                "reference_date": None, "qualification": None,
                "evidence": record.get("evidence", []),
                "proposed_subject": {"id": concept, "label": labels[concept]},
                "mapping_note": None, "reviewer": REVIEWER}}
        claim["quote"] = excerpt
        derived.append(claim)
    write_new(out, derived)
    print(json.dumps({"derived": len(derived), "skipped": skipped, "flagged_vs_original_thai": flagged},
                     ensure_ascii=False))


def verify(queue, transcripts, out):
    transcripts = load(transcripts)["transcripts"]
    rows = []
    for row in load(queue)["review_queue"]:
        if "claim_id" not in row:
            continue
        if row["reason"] != "quote_requires_scan_verification":
            sys.exit(f"{row['claim_id']}: unexpected queue reason {row['reason']}")
        rows.append({"claim_id": row["claim_id"], "source_id": row["source_id"], "pdf_page": row["pdf_page"],
                     "revision": row["revision"], "claim_sha256": row["claim_sha256"], "reviewer": REVIEWER,
                     "status": "verified", "transcript": transcripts[row["claim_id"]]["scan_excerpt"]})
    write_new(out, rows)
    print(json.dumps({"verifications": len(rows)}))


def verdicts(queue, derived, verifications, out):
    claims = {row["id"]: row for row in load(derived)}
    excerpts = {row["claim_id"]: row for row in load(verifications)}
    rows, errors = [], []
    for row in load(queue)["review_queue"]:
        if "claim_id" not in row:
            continue
        identifier = row["claim_id"]
        excerpt = excerpts.get(identifier)
        if row["reason"] != "scientific_audit_required":
            errors.append(f"{identifier}: queue reason {row['reason']}")
        elif not excerpt or excerpt["claim_sha256"] != row["claim_sha256"] or excerpt["revision"] != row["revision"]:
            errors.append(f"{identifier}: hash/revision mismatch with verification")
        else:
            record = claims[identifier]["audit_handoff"]["record"]
            sources = [{"url": e["url"], "locator": e["locator"], "title": e.get("title")}
                       for e in record.get("evidence", [])]
            if not record.get("finding") or not sources:
                errors.append(f"{identifier}: missing finding or sources")
                continue
            rationale = (f"Audit verdict (record dated {claims[identifier]['audit_handoff']['audit_date']}): "
                         f"{record['verdict']}; issue types: {', '.join(record.get('issue_types', [])) or 'none'}. "
                         f"Uncertainty: {record.get('uncertainty') or 'none stated'} "
                         f"Original textbook statement kept separately in the claim record.")
            rows.append({"claim_id": identifier, "claim_sha256": row["claim_sha256"], "reviewer": VERDICT_REVIEWER,
                         "status": "corrected", "finding": record["finding"], "scientific_sources": sources,
                         "audit_verdict": record["verdict"], "rationale": rationale})
    if errors:
        sys.exit("Errors, nothing written:\n" + "\n".join(errors))
    write_new(out, rows)
    print(json.dumps({"verdicts": len(rows), "last_claim_id": rows[-1]["claim_id"] if rows else None}))


if __name__ == "__main__":
    {"derive": derive, "verify": verify, "verdicts": verdicts}[sys.argv[1]](*sys.argv[2:])
