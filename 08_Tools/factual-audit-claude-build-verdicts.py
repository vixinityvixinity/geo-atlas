"""Build approved verdicts for supported, concept-mapped claims from their audit records.

Deterministic: rationale text is assembled only from fields already in the audit
record (finding, evidence titles/URLs, uncertainty) and the scan packet's
reference_date/qualification. Refuses to write if any hash check fails.

usage: factual-audit-claude-build-verdicts.py QUEUE CLAIMS VERIFICATIONS OUT
"""
import json
import sys
from pathlib import Path

REVIEWER = "Claude (from audit record)"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def rationale(claim):
    record = claim["audit_handoff"]["record"]
    scope = claim["audit_handoff"].get("scan_packet", {}).get("record", {})
    parts = [f"Audit verdict (record dated {claim['audit_handoff']['audit_date']}): {record['verdict']}.",
             f"Finding: {record['finding']}"]
    evidence = "; ".join(f"{row['title']} <{row['url']}>" + (f" [{row['locator']}]" if row.get("locator") else "")
                         for row in record.get("evidence", []))
    if evidence:
        parts.append(f"Evidence: {evidence}.")
    if record.get("uncertainty"):
        parts.append(f"Uncertainty: {record['uncertainty']}")
    if scope.get("reference_date"):
        date = scope["reference_date"]
        parts.append(f"Reference date: {date}" + ("" if date.endswith((".", "!", "?")) else "."))
    if scope.get("qualification"):
        parts.append(f"Qualification: {scope['qualification']}")
    return " ".join(parts)


def main(queue_path, claims_path, verifications_path, out_path):
    out = Path(out_path)
    if out.exists():
        sys.exit(f"Refusing to overwrite {out}")
    queue = {row["claim_id"]: row for row in load(queue_path)["review_queue"] if "claim_id" in row}
    claims = {row["id"]: row for row in load(claims_path)}
    excerpts = {row["claim_id"]: row for row in load(verifications_path) if "claim_id" in row}
    verdicts, skipped, errors = [], {}, []
    for identifier in sorted(claims):
        claim = claims[identifier]
        handoff = claim["audit_handoff"]
        mapping = handoff.get("concept_review", {}).get("status")
        row = queue.get(identifier)
        if mapping != "proposed":
            skipped[identifier] = f"concept_review {mapping}; queue reason {row and row['reason']}"
            continue
        if not row or row["reason"] != "scientific_audit_required":
            errors.append(f"{identifier}: queue reason {row and row['reason']}")
            continue
        excerpt = excerpts.get(identifier)
        if not excerpt or excerpt["claim_sha256"] != row["claim_sha256"] or excerpt["revision"] != row["revision"]:
            errors.append(f"{identifier}: queue hash/revision does not match verification")
            continue
        if handoff["record"].get("verdict") != "supported":
            errors.append(f"{identifier}: audit verdict {handoff['record'].get('verdict')}")
            continue
        verdicts.append({"claim_id": identifier, "claim_sha256": row["claim_sha256"],
                         "reviewer": REVIEWER, "status": "approved", "rationale": rationale(claim)})
    if errors:
        sys.exit("Errors, nothing written:\n" + "\n".join(errors))
    out.write_text(json.dumps(verdicts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"verdicts": len(verdicts), "skipped": skipped,
                      "last_claim_id": verdicts[-1]["claim_id"] if verdicts else None}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:])
