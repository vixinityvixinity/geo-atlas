"""Read completed OCR checkpoints and build a reviewed Atlas Core snapshot."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import unicodedata
from collections import defaultdict
from difflib import SequenceMatcher

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "03_Atlas_Core"))
from lookup import resolve
from validate import validate

ENGINES = {"tesseract": "tsv", "paddle": "json"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")


def digest(content):
    return hashlib.sha256(content).hexdigest()


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def ocr_key(text):
    return "".join(unicodedata.normalize("NFC", text).split())


def source_pages(core, registry):
    by_filename = unique(core["sources"], lambda row: row["filename"])
    volumes = unique(registry, lambda row: row["file"])
    if volumes.keys() != by_filename.keys():
        raise ValueError("OCR and Core source catalogs disagree")
    pages = {}
    for volume in registry:
        source = by_filename[volume["file"]]
        if source["pdf_page_count"] != volume["pages"]:
            raise ValueError(f"Page count mismatch: {volume['id']}")
        for number in range(1, volume["pages"] + 1):
            page_id = f"{volume['id']}-p{number:04d}"
            if page_id in pages:
                raise ValueError(f"Duplicate OCR registry entry: {page_id}")
            pages[page_id] = (source["id"], number, volume["file"], volume["sha256"])
    return pages


def checkpoint_pages(folder, pages):
    for mode in ("both", *ENGINES):
        checkpoint = folder / f"results-{mode}.json"
        if not checkpoint.is_file():
            continue
        engines = ENGINES if mode == "both" else (mode,)
        for row in read(checkpoint):
            page_id = row["page_id"]
            source, number, filename, pdf_hash = pages[page_id]
            page = folder / page_id
            meta = read(page / "page.json")
            actual = tuple(meta[key] for key in ("page_id", "pdf_page", "pdf", "pdf_sha256"))
            if actual != (page_id, number, filename, pdf_hash):
                raise ValueError(f"Registry mismatch: {page_id}")
            scan_hash = digest((page / "scan.png").read_bytes())
            readings = []
            for engine in engines:
                text = (page / f"{engine}.txt").read_text(encoding="utf-8-sig")
                native = page / f"{engine}.{ENGINES[engine]}"
                artifact = native.read_bytes()
                content = artifact.decode("utf-8-sig")
                if engine == "paddle":
                    payload = json.loads(content)["res"]
                    if not isinstance(payload["rec_texts"], list):
                        raise ValueError(f"Invalid Paddle result: {native}")
                    if text != "\n".join(payload["rec_texts"]):
                        raise ValueError(f"Paddle artifact pair changed: {native}")
                else:
                    reader = csv.DictReader(io.StringIO(content), delimiter="\t")
                    if not {"level", "left", "top", "width", "height", "conf", "text"} <= set(reader.fieldnames or []):
                        raise ValueError(f"Invalid Tesseract result: {native}")
                if row.get(f"{engine}_characters") != len(ocr_key(text)):
                    raise ValueError(f"Checkpoint and {engine} text differ: {page_id}")
                record = {"engine": engine, "text": text, "artifact_sha256": digest(artifact),
                          "scan_sha256": scan_hash, "dpi": meta["dpi"], "pdf_sha256": pdf_hash}
                readings.append((source, number, digest(encode(record)), encode(record)))
            yield readings


def initialize(database):
    database.execute("""CREATE TABLE IF NOT EXISTS readings (
        source TEXT, page INTEGER, digest TEXT, record BLOB NOT NULL,
        PRIMARY KEY (source, page, digest))""")


def ingest(database, batches):
    for batch in batches:
        with database:
            database.executemany("INSERT OR IGNORE INTO readings VALUES (?, ?, ?, ?)", batch)


def load_readings(database):
    pages = defaultdict(dict)
    for source, number, fingerprint, record in database.execute(
        "SELECT source, page, digest, record FROM readings ORDER BY source, page, digest"
    ):
        pages[(source, number)][fingerprint] = json.loads(record)
    return pages


def candidates(core, label):
    query = normalized(label)
    if not query:
        return []
    matches = []
    for concept in core["concepts"]:
        names = [name for name in (*concept["label"].values(), *concept["aliases"]) if name]
        score = max((SequenceMatcher(None, query, normalized(name), autojunk=False).ratio()
                     for name in names), default=0)
        if score >= .80:
            matches.append({"concept_id": concept["id"], "score": round(score, 4)})
    return sorted(matches, key=lambda match: (-match["score"], match["concept_id"]))


def concept_id(core, reference):
    return resolve(core, reference["id"], reference.get("namespace", "viewer-v01"))


def unique(rows, key):
    indexed = {}
    for row in rows:
        identifier = key(row)
        if identifier in indexed:
            raise ValueError(f"Duplicate record: {identifier}")
        indexed[identifier] = row
    return indexed


def page_key(row):
    if type(row["pdf_page"]) is not int:
        raise ValueError("Expected a 1-based integer PDF page")
    return row["source_id"], row["pdf_page"]


def required_text(row, field):
    value = row[field]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Expected nonempty {field}")
    return value


def reconcile(core, pages, verifications, claims, verdicts):
    claims = unique(claims, lambda row: required_text(row, "id"))
    verdicts = unique(verdicts, lambda row: required_text(row, "claim_id"))
    reviews = unique((row for row in verifications if "claim_id" not in row), page_key)
    excerpts = unique((row for row in verifications if "claim_id" in row),
                      lambda row: required_text(row, "claim_id"))
    if reviews.keys() - pages.keys() or verdicts.keys() - claims.keys():
        raise ValueError("OCR verification or audit verdict references a missing record")
    for identifier, review in excerpts.items():
        if identifier not in claims or page_key(review) != page_key(claims[identifier]):
            raise ValueError(f"Scan excerpt references a different or missing claim page: {identifier}")
        required_text(review, "claim_sha256")
        if review["status"] == "verified":
            required_text(review, "transcript")
    for review in verifications:
        required_text(review, "reviewer")
        required_text(review, "revision")
        if review["status"] not in ("verified", "rejected"):
            raise ValueError("Invalid OCR verification status")
    sources = {row["id"]: row["pdf_page_count"] for row in core["sources"]}
    queue = []
    verified = {}
    revisions = {}
    for (source, number), readings in pages.items():
        if source not in sources or type(number) is not int or not 1 <= number <= sources[source]:
            raise ValueError(f"Invalid OCR page: {source}/{number}")
        revision = digest(encode(sorted(readings)))
        revisions[source, number] = revision
        review = reviews.get((source, number))
        if review and review["revision"] == revision and review["status"] == "verified":
            transcript = review["transcript"]
            if not isinstance(transcript, str):
                raise ValueError("Expected a string transcript")
            verified[(source, number)] = transcript
            continue
        conflict = len({ocr_key(row["text"]) for row in readings.values()}) > 1
        queue.append({"source_id": source, "pdf_page": number, "revision": revision,
                      "readings": sorted(readings),
                      "reason": "conflicting_ocr" if conflict else "ocr_review_required"})

    graph = dict(core)
    graph["claims"] = [row for row in core["claims"]
                       if row.get("graph_policy") == "audited" and row["status"] == "verified"]
    findings = list(core.get("scientific_findings", []))
    graph["relationships"] = [row for row in core["relationships"]
                              if row["visibility"] == row["scientific_status"] == "verified"]
    reserved = {row["id"]: row for row in [*core["claims"], *findings]}
    edge_ids = {row["id"] for row in core["relationships"]}
    # Keep Core's existing defer-until-review decisions as graph constraints.
    deferred_pairs = {tuple(pair) for pair in core.get("deferred_relationships", [])}
    deferred_pairs.update((row["subject"], row.get("related")) for row in core["claims"]
                          if row.get("graph_policy") == "exclude_until_review")
    for identifier, claim in claims.items():
        claim_hash = digest(encode(claim))
        if identifier in reserved:
            if reserved[identifier].get("claim_sha256") == claim_hash:
                continue
            raise ValueError(f"Claim ID already in Core: {identifier}")
        if page_key(claim) not in pages:
            raise ValueError(f"Missing OCR page: {identifier}")
        quote = required_text(claim, "quote")
        statement = required_text(claim, "statement")
        locator = required_text(claim, "locator")
        subject = concept_id(core, claim["subject"])
        related = concept_id(core, claim["related"]) if claim.get("related") else None
        verdict = verdicts.get(identifier)
        page = page_key(claim)
        excerpt = excerpts.get(identifier)
        quote_verified = normalized(quote) in normalized(verified.get(page, ""))
        if (excerpt and excerpt["claim_sha256"] == claim_hash
                and excerpt["revision"] == revisions[page]):
            quote_verified = (excerpt["status"] == "verified"
                              and normalized(quote) == normalized(excerpt["transcript"]))
        if verdict:
            required_text(verdict, "reviewer")
            required_text(verdict, "rationale")
            if verdict["status"] not in ("approved", "rejected", "corrected"):
                raise ValueError(f"Invalid audit status: {identifier}")
        if verdict and verdict["status"] == "rejected" and verdict["claim_sha256"] == claim_hash:
            continue
        reason = None
        if not subject or (claim.get("related") and not related):
            reason = "unresolved_alias"
        elif not quote_verified:
            reason = "quote_requires_scan_verification"
        elif not verdict or verdict["claim_sha256"] != claim_hash:
            reason = "scientific_audit_required"
        if reason:
            queue.append({"claim_id": identifier, "claim_sha256": claim_hash, "reason": reason,
                          "source_id": page[0], "pdf_page": page[1], "revision": revisions[page],
                          "candidates": {role: candidates(core, claim[role].get("label", ""))
                                         for role in ("subject", "related") if claim.get(role)}})
            continue
        evidence = [{"source_id": claim["source_id"], "pdf_page": claim["pdf_page"],
                     "locator": locator, "printed_page": claim.get("printed_page"),
                     "method": "visual_scan"}]
        audit = claim.get("audit_handoff", {})
        original_verdict = audit.get("record", {}).get("verdict")
        if verdict["status"] == "approved" and original_verdict not in (None, "supported"):
            raise ValueError(f"Audit correction cannot be approved as the original claim: {identifier}")
        if verdict["status"] == "corrected":
            finding = {"id": identifier, "subject": subject, "related": related,
                       "statement": required_text(verdict, "finding"), "evidence": evidence,
                       "source_excerpt_sha256": digest(normalized(quote).encode("utf-8")),
                       "claim_sha256": claim_hash, "scientific_sources": verdict["scientific_sources"]}
            findings.append(finding)
        else:
            scope = audit.get("scan_packet", {}).get("record", {})
            graph["claims"].append({"id": identifier, "subject": subject, "related": related,
                                    "statement": statement, "quote": quote, "evidence": evidence,
                                    "claim_sha256": claim_hash, "status": "verified",
                                    "graph_policy": "audited",
                                    "reference_date": scope.get("reference_date"),
                                    "qualification": scope.get("qualification")})
        edge = verdict.get("relationship")
        if edge:
            edge_id = required_text(edge, "id")
            strength = edge["strength"]
            if (edge_id in edge_ids or related is None or type(strength) not in (int, float)
                    or not 0 <= strength <= 1):
                raise ValueError(f"Invalid assessed relationship: {edge_id}")
            edge_ids.add(edge_id)
            graph["relationships"].append({
                "id": edge_id, "from": subject, "to": related, "type": edge["type"],
                "evidence": evidence, "origin": "supplemental" if verdict["status"] == "corrected" else "source",
                "strength": strength,
                "visibility": "verified", "scientific_status": "verified",
            })
    if deferred_pairs:
        graph["deferred_relationships"] = [list(pair) for pair in sorted(deferred_pairs, key=encode)]
    if findings:
        graph["scientific_findings"] = findings
    validate_release(graph)
    return graph, queue


def validate_release(graph):
    validate(graph)
    validate_findings(graph)
    deferred = {frozenset(pair) for pair in graph.get("deferred_relationships", [])}
    if any(row["visibility"] == "verified" and frozenset((row["from"], row["to"])) in deferred
           for row in graph["relationships"]):
        raise ValueError("A deferred source relationship is exposed as verified")


def validate_findings(graph):
    ids = {row["id"] for row in graph["concepts"]}
    known_sources = {row["id"]: row["pdf_page_count"] for row in graph["sources"]}
    findings = unique(graph.get("scientific_findings", []), lambda row: required_text(row, "id"))
    if findings.keys() & {claim["id"] for claim in graph["claims"]}:
        raise ValueError("A correction duplicates a published source claim")
    for row in findings.values():
        required_text(row, "statement")
        required_text(row, "claim_sha256")
        if row["subject"] not in ids or (row.get("related") is not None and row["related"] not in ids):
            raise ValueError(f"Dangling corrected knowledge: {row['id']}")
        if not row["evidence"] or any(not 1 <= ref["pdf_page"] <= known_sources.get(ref["source_id"], 0)
                                      for ref in row["evidence"]):
            raise ValueError(f"Invalid correction page evidence: {row['id']}")
        if not row["scientific_sources"] or any(
            not required_text(ref, "url").startswith(("https://", "http://"))
            or not required_text(ref, "locator") for ref in row["scientific_sources"]
        ):
            raise ValueError(f"Missing correction evidence: {row['id']}")


def snapshot(directory, manifest, graph):
    manifest = {**manifest, "files": {key: f"{key}.json" for key in graph}}
    files = {manifest["files"][key]: encode(value) for key, value in graph.items()}
    files["manifest.json"] = encode(manifest)
    version = "v1-" + digest(encode({name: digest(data) for name, data in files.items()}))
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / version
    with tempfile.TemporaryDirectory(prefix=".atlas-", dir=directory) as temporary:
        stage = Path(temporary) / "snapshot"
        stage.mkdir()
        for name, content in files.items():
            with (stage / name).open("wb") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
        try:
            stage.rename(destination)
        except OSError:
            if not destination.is_dir() or any(
                not (destination / name).is_file() or (destination / name).read_bytes() != content
                for name, content in files.items()
            ):
                raise
    return destination


def main():
    from contextlib import closing
    from atlas_workflow import (apply_inventory, audit_pages, merge_audit, page_coverage,
                                screening_candidates, select_version)
    from stage_factual_audit import stage as stage_audit

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, default=ROOT / "03_Atlas_Core" / "data")
    parser.add_argument("--ocr", type=Path, default=ROOT / "02_OCR" / "outputs" / "ocr")
    parser.add_argument("--batch", type=Path, action="append", help="OCR checkpoint directory; repeatable")
    parser.add_argument("--state", type=Path, help="SQLite state; required for persistent imports")
    parser.add_argument("--verifications", type=Path)
    parser.add_argument("--claims", type=Path)
    parser.add_argument("--verdicts", type=Path)
    parser.add_argument("--audit-register", type=Path, help="Fact Audit schema-1 correction register")
    parser.add_argument("--audit-coverage", type=Path, help="Fact Audit page tracker")
    parser.add_argument("--screening", type=Path, help="Fact Audit local model checkpoint, candidate review only")
    parser.add_argument("--inventory", type=Path, help="Extraction worksheet for concepts and source material")
    parser.add_argument("--inventory-decisions", type=Path, help="Reviewed ontology assignments")
    parser.add_argument("--snapshot-dir", type=Path, help="Local snapshot destination")
    parser.add_argument("--activate", action="store_true", help="Select this validated snapshot locally")
    parser.add_argument("--select-version", help="Select an existing snapshot, including for rollback")
    parser.add_argument("--dry-run", action="store_true", help="Simulate import without file writes")
    args = parser.parse_args()
    if not args.dry_run and not args.state and not args.select_version:
        parser.error("--state is required unless --dry-run is set")
    if args.dry_run and args.snapshot_dir:
        parser.error("--dry-run cannot write a snapshot")
    if (args.activate or args.select_version) and not args.snapshot_dir:
        parser.error("Version selection requires --snapshot-dir")
    for target in (args.state, args.snapshot_dir):
        if target and any(target.resolve().is_relative_to((ROOT / name).resolve())
                          for name in ("02_OCR", "03_Atlas_Core", "04_Website", "05_Renderer", "06_GeoLab")):
            parser.error("Choose an output outside the OCR, Core, website, renderer and lab directories")
    if args.select_version:
        selected = select_version(args.snapshot_dir, args.select_version)
        print(encode({"active_snapshot": str(selected)}).decode("utf-8"))
        return
    manifest = read(args.core / "manifest.json")
    core = {key: read(args.core / name) for key, name in manifest["files"].items()}
    validate_release(core)
    source_registry = read(args.ocr / "sources.json")
    registry = source_pages(core, source_registry)
    audit = audit_pages(read(args.audit_coverage), registry) if args.audit_coverage else {}
    screening = screening_candidates(read(args.screening), registry) if args.screening else {}
    staged = stage_audit(read(args.audit_register), core, source_registry, args.ocr) if args.audit_register else []
    claims = merge_audit(staged, read(args.claims) if args.claims else [])
    verifications = read(args.verifications) if args.verifications else []
    verdicts = read(args.verdicts) if args.verdicts else []
    inventory = read(args.inventory) if args.inventory else []
    decisions = read(args.inventory_decisions) if args.inventory_decisions else []
    with closing(sqlite3.connect(":memory:" if args.dry_run else args.state)) as database:
        if args.dry_run and args.state:
            with closing(sqlite3.connect(args.state.resolve().as_uri() + "?mode=ro", uri=True)) as existing:
                existing.backup(database)
        initialize(database)
        for folder in args.batch or [args.ocr / "batch" / "300dpi"]:
            if not any((folder / f"results-{mode}.json").is_file() for mode in ("both", *ENGINES)):
                parser.error(f"No OCR checkpoints in {folder}")
            ingest(database, checkpoint_pages(folder, registry))
        pages = load_readings(database)
    available, pending = [], []
    for claim in claims:
        (available if page_key(claim) in pages else pending).append(claim)
    # An audit register may cover more pages than this incremental OCR import.
    curated_ids = {row["id"] for row in available}
    if any(row["claim_id"] not in curated_ids for row in verdicts):
        raise ValueError("Verdict references a claim outside the imported pages")
    graph, queue = reconcile(core, pages, verifications, available, verdicts)
    graph, inventory_queue = apply_inventory(graph, registry, inventory, decisions)
    queue.extend(inventory_queue)
    queue.extend({"claim_id": row["id"], "reason": "ocr_page_not_imported"} for row in pending)
    report = {"pages": len(pages), "graph": validate(graph), "review_queue": queue,
              "page_coverage": page_coverage(registry, pages, verifications, audit, claims, graph, inventory)}
    if screening:
        report["screening_candidates"] = screening
        for row in report["page_coverage"]:
            screened = screening.get(row["page_id"])
            row["screening_candidate_count"] = len(screened["candidates"]) if screened else None
    if args.snapshot_dir:
        selected = snapshot(args.snapshot_dir, manifest, graph)
        report["snapshot"] = str(selected)
        if args.activate:
            report["active_snapshot"] = str(select_version(args.snapshot_dir, selected.name))
    print(encode(report).decode("utf-8"))


if __name__ == "__main__":
    main()
