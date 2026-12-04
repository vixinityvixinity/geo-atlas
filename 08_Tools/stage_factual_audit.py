"""Stage a schema-1 factual correction register for Atlas ingestion review."""
import argparse
from collections import Counter
import os
from pathlib import Path, PurePosixPath
import re
import tempfile

from atlas_ingest import ROOT, candidates, digest, encode, read, required_text, source_pages, unique
from validate import validate

VERDICTS = {"supported", "correct", "qualify", "update", "correct_and_update", "unresolved"}


def stage(register, core, registry, ocr_root):
    if register["schema_version"] != 1:
        raise ValueError("Expected factual correction register schema 1")
    pages = source_pages(core, registry)
    records = unique(register["claims"], lambda row: required_text(row, "claim_id"))
    results = []
    for identifier, row in sorted(records.items()):
        page_id = row["page_id"]
        source, number, filename, pdf_hash = pages[page_id]
        if (not re.fullmatch(re.escape(page_id) + r"-c[0-9]{2,}", identifier)
                or row["pdf_page"] != number or row["pdf_file"] != filename):
            raise ValueError(f"Claim or page identity mismatch: {identifier}")
        if row["verdict"] not in VERDICTS:
            raise ValueError(f"Unknown audit verdict: {identifier}")
        scan_path = PurePosixPath("batch", "300dpi", page_id, "scan.png")
        if PurePosixPath(row["scan_path"]) != scan_path:
            raise ValueError(f"Unexpected scan path: {identifier}")
        metadata = read(ocr_root / scan_path.parent / "page.json")
        if (not (ocr_root / scan_path).is_file()
                or [metadata[k] for k in ("page_id", "pdf_page", "pdf", "pdf_sha256")]
                != [page_id, number, filename, pdf_hash]):
            raise ValueError(f"Scan identity mismatch: {identifier}")
        quote = row.get("original_thai") or row.get("original_source_text")
        statement = row.get("english_gloss")
        if not all(isinstance(item, str) and item.strip() for item in (quote, statement, row.get("locator"))):
            raise ValueError(f"Missing quote, gloss or locator: {identifier}")
        blockers = ["concept_mapping_required", "revision_bound_scan_transcript_required"]
        if row["verdict"] == "supported":
            blockers.append("approval_bound_to_mapped_claim_required")
        else:
            blockers.append("raw_source_statement_requires_separate_disposition")
        claim = {
            "id": identifier, "page_id": page_id, "source_id": source, "pdf_page": number,
            "printed_page": row.get("printed_page"), "locator": row["locator"],
            "quote": quote, "statement": statement,
            "subject": {"id": identifier, "namespace": "factual-audit-unmapped", "label": row["subject"]},
            "audit_handoff": {
                "register_schema": register["schema_version"],
                "audit_date": register["audit_date"],
                "source_pdf_sha256": pdf_hash,
                "record_sha256": digest(encode(row)),
                "record": row,
                "discipline_candidates": candidates(core, row["subject"]),
                "review_requirements": blockers,
            },
        }
        results.append(claim)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("register", type=Path)
    parser.add_argument("output", type=Path, help="New handoff file, or an identical existing handoff")
    args = parser.parse_args()
    output = args.output.resolve()
    if output == args.register.resolve():
        parser.error("Choose a separate handoff file")
    if any(output.is_relative_to((ROOT / name).resolve())
           for name in ("02_OCR", "03_Atlas_Core", "04_Website", "05_Renderer", "06_GeoLab")):
        parser.error("Choose a handoff location outside the source and website folders")
    core_dir = ROOT / "03_Atlas_Core" / "data"
    manifest = read(core_dir / "manifest.json")
    core = {key: read(core_dir / path) for key, path in manifest["files"].items()}
    validate(core)
    ocr = ROOT / "02_OCR" / "outputs" / "ocr"
    claims = stage(read(args.register), core, read(ocr / "sources.json"), ocr)
    payload = encode(claims) + b"\n"
    with tempfile.TemporaryDirectory(prefix=".audit-", dir=output.parent) as temporary:
        staged = Path(temporary) / "handoff.json"
        staged.write_bytes(payload)
        try:
            if os.name == "nt":
                staged.rename(output)
            else:
                os.link(staged, output)
        except FileExistsError:
            if output.read_bytes() != payload:
                parser.error("Use a new output path for a changed register")
    print(encode({"staged": len(claims), "pages": len({row["page_id"] for row in claims}),
                  "verdicts": Counter(row["audit_handoff"]["record"]["verdict"] for row in claims),
                  "output": str(output)}).decode("utf-8"))


if __name__ == "__main__":
    main()
