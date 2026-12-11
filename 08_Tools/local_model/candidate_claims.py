"""Draft one textbook claim per new concept of the cleaned night-01 candidate. No model calls.

  python candidate_claims.py --out <workspace-only dir>

Same claim shape as `ingest_plan.py claims`. Claims quote source text, so `--out` (claims.json) stays on the
workspace; the committed `candidate/claims-manifest.json` holds ids, subjects, flags and hashes only. The subject
is the nearest Core concept above the new one. The quotes are unverified OCR: no excerpt verification and no
scientific verdict is produced here.
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

import build_candidate as bc
import clean_candidate as cc

sys.path.insert(0, str(bc.ROOT / "08_Tools"))
from atlas_ingest import digest, encode  # noqa: E402


def names(record, en, th):
    terms = record.get("terms") or {}
    found = bc.keys(terms.get("en"), terms.get("th")) | bc.keys(record.get("label"), record.get("label"))
    return bool(found & bc.keys(en, th))


def number_flags(record):
    return [f for f in record["staging"].get("flags", []) if f.startswith("number_")]


def corrected(record):
    return any(a.get("state") == "admitted_correction" for a in record.get("audit") or [])


def pick(rows, en, th):
    """The record that names the concept, preferring definitions without open number or audit problems."""
    return min(rows, key=lambda r: (not names(r, en, th), r.get("kind") not in ("concept", "terminology"),
                                    bool(number_flags(r)), corrected(r), r["volume_id"], r["pdf_page"], r["id"]))


def draft(ref, concept, record, subject):
    en, th = concept
    named = names(record, en, th)
    flags = ["quote_needs_scan_transcript"] + number_flags(record)
    if not named:
        flags.append("record_does_not_name_concept")
    if corrected(record):
        flags.append("needs_correction_verdict")
    if not subject:
        flags.append("no_core_subject")
    gloss = record.get("gloss_en") or ""
    lead = (f"The textbook presents {en} ({th or 'no Thai label'}): " if named
            else f"The textbook states, in a record filed under {en}: ")
    printed = record.get("printed_page")
    claim = {"id": "ENRC-" + record["id"], "source_id": record["source_id"], "pdf_page": record["pdf_page"],
             "locator": record["locator"],
             "printed_page": int(printed) if isinstance(printed, str) and printed.isdigit() else printed,
             "quote": record["source_text"], "statement": (lead + gloss).strip(),
             "subject": {"id": subject, "namespace": "core"} if subject else None, "related": None}
    entry = {"claim_id": claim["id"], "inventory_id": record["id"], "provisional_ref": ref, "subject": subject,
             "flags": flags, "quote_sha256": digest(claim["quote"].encode("utf-8")),
             "claim_sha256": digest(encode(claim))}
    return claim, entry


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True, help="workspace-only directory for claims.json (quotes source text)")
    args = parser.parse_args(argv)
    tree = cc.Tree().replay()
    if not tree.records:
        raise SystemExit("no reviewed records: run on the workspace (prose/chunk-*/review/*.reviewed.json)")
    core = {c["id"] for c in bc.load(bc.CORE / "data" / "concepts.json")}
    claims, manifest = [], []
    for ref in sorted(tree.added):
        en, th = tree.label[ref], tree.th[ref]
        record = pick([tree.records[x["record"]] for x in tree.added[ref]["evidence"]], en, th)
        subject = next((r for r in tree.above(ref)[1:] if r in core), None)
        claim, entry = draft(ref, (en, th), record, subject)
        claims.append(claim)
        manifest.append(entry)
    repeated = sorted(k for k, n in Counter(c["id"] for c in claims).items() if n > 1)
    if repeated:
        raise SystemExit(f"one record claimed twice: {repeated[:5]}")
    summary = {"new_concepts": len(tree.added), "claims_drafted": len(claims), "excerpt_verifications": 0,
               "scientific_verdicts": 0, "flags": dict(sorted(Counter(f for m in manifest for f in m["flags"]).items()))}
    bc.dump(Path(args.out) / "claims.json", claims)
    bc.dump(bc.OUT / "claims-manifest.json", {
        "schema": 1, "run": "night-01-prose", "stage": "evidence-claims", "summary": summary,
        "note": "Claim text stays on the workspace (claims.json). Subject: nearest Core concept above the new one. "
                "Quotes are unverified merged OCR; nothing here is admitted.", "claims": manifest})
    print(summary)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
