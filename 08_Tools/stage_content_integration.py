"""Stage the controller-approved audit content as a Core and website candidate."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

from atlas_ingest import concept_id, digest, encode, normalized, read, validate
from verification.check_pinned_inputs import expected_files

VERSION = "v1-6925f129da36307707bf0e9e969f867e6b372f5486c416f4485549e69cb7eb64"
HANDOFF = "08_Tools/content-integration-audit-handoff-2026-12-05.json"
HANDOFF_HASH = "5fba04edb42bca6030e4d125e1556dc64c4c1911b983f941923f9cb527b37415"
CORE = Path("03_Atlas_Core/data")
WEB = Path("04_Website/src/data")


class ContentConflict(ValueError):
    def __init__(self, dataset, existing, incoming):
        super().__init__(f"Conflicting {dataset} ID: {incoming['id']}")
        self.record = {"dataset": dataset, "id": incoming["id"],
                       "existing": existing, "incoming": incoming}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def indexed(rows, key):
    result = {row[key]: row for row in rows}
    require(len(result) == len(rows), f"Duplicate record key: {key}")
    return result


def graph(directory):
    manifest = read(directory / "manifest.json")
    return manifest, {key: read(directory / path) for key, path in manifest["files"].items()}


def preflight(root, version):
    require(version == VERSION, "Version is outside the approved integration batch")
    require(digest((root / HANDOFF).read_bytes()) == HANDOFF_HASH, "Handoff hash mismatch")
    handoff = read(root / HANDOFF)
    active = handoff["active_content_integration"]
    directory = root / "08_Tools/atlas-snapshots" / version
    require(root / active["snapshot_directory"] == directory, "Snapshot path mismatch")
    for group, name, expected in expected_files(handoff):
        if group != "pointer":
            require(digest((root / name).read_bytes()) == expected, f"Hash mismatch: {name}")
    hashes = {entry.name: digest(entry.read_bytes()) for entry in directory.iterdir()}
    require(hashes == active["snapshot_file_sha256"], "Snapshot contents mismatch")
    require(version == "v1-" + digest(encode(hashes)), "Snapshot content address mismatch")
    quarantine = handoff["quarantine"]["list"]
    qpath = root / quarantine["path"]
    require(digest(qpath.read_bytes()) == quarantine["file_sha256"], "Quarantine hash mismatch")
    excluded = set(read(qpath)["claims"])
    require(len(excluded) == 15, "Unexpected quarantine count")
    _, snapshot = graph(directory)
    return snapshot, excluded


def audited_records(inputs, snapshot, core, excluded):
    prefix = inputs / "08_Tools/factual-audit-claude-qc"
    def audit(suffix):
        return read(prefix.with_name(prefix.name + "-" + suffix + ".json"))
    claims = indexed(audit("eligible-claims"), "id")
    scans = indexed(audit("eligible-verifications"), "claim_id")
    verdicts = indexed(audit("eligible-verdicts"), "claim_id")
    chain = audit("hash-chain")
    supported = indexed(snapshot["claims"], "id")
    findings = indexed(snapshot["scientific_findings"], "id")
    require(len(supported) == 22 and len(findings) == 144 and not supported.keys() & findings.keys(),
            "Unexpected snapshot admission counts")
    require(supported.keys() | findings.keys() == claims.keys() == scans.keys() == verdicts.keys() == chain.keys(),
            "Admission and provenance IDs differ")
    require(not claims.keys() & excluded, "Quarantined claim in admitted set")
    originals = []
    sources = indexed(core["sources"], "id")
    for identifier, row in (supported | findings).items():
        claim, scan, verdict, entry = (table[identifier] for table in (claims, scans, verdicts, chain))
        fingerprint = digest(encode(claim))
        require(all(item["claim_sha256"] == fingerprint for item in (row, scan, verdict, entry)),
                f"Claim fingerprint mismatch: {identifier}")
        require(scan["status"] == "verified" and scan["revision"] == entry["revision"]
                and scan["reviewer"] == entry["transcript_reviewer"]
                and normalized(scan["transcript"]) == normalized(claim["quote"]),
                f"Scan verification mismatch: {identifier}")
        source = sources[claim["source_id"]]
        require(1 <= claim["pdf_page"] <= source["pdf_page_count"] and
                all(scan[key] == claim[key] for key in ("source_id", "pdf_page")),
                f"Source page mismatch: {identifier}")
        evidence = {key: claim.get(key) for key in ("source_id", "pdf_page", "printed_page", "locator")}
        require(row["evidence"] == [{**evidence, "method": "visual_scan"}],
                f"Exported evidence mismatch: {identifier}")
        for role in ("subject", "related"):
            reference = claim.get(role)
            resolved = concept_id(core, reference) if reference else None
            require(row.get(role) == resolved and (resolved or not reference),
                    f"Concept reference mismatch: {identifier}, {role}")
        if identifier in supported:
            require(verdict["status"] == "approved" and row["status"] == "verified"
                    and row["quote"] == claim["quote"] and row["statement"] == claim["statement"],
                    f"Supported claim mismatch: {identifier}")
        else:
            excerpt_hash = digest(normalized(claim["quote"]).encode("utf-8"))
            require(verdict["status"] == "corrected" and row["statement"] == verdict["finding"]
                    and row["source_excerpt_sha256"] == excerpt_hash
                    and row["scientific_sources"] == verdict["scientific_sources"]
                    and bool(row["scientific_sources"]),
                    f"Scientific finding mismatch: {identifier}")
            for citation in row["scientific_sources"]:
                url = urlsplit(citation["url"])
                require(url.scheme in {"https", "http"} and url.hostname and citation["locator"],
                        f"Invalid scientific citation: {identifier}")
            originals.append({"id": identifier, "claim_sha256": fingerprint, "quote": claim["quote"],
                              "statement": claim["statement"], "scan_status": scan["status"]})
    return list(supported.values()), list(findings.values()), originals


def merge(dataset, existing, incoming):
    rows = indexed(existing, "id")
    for row in incoming:
        identifier = row["id"]
        if identifier in rows and rows[identifier] != row:
            raise ContentConflict(dataset, rows[identifier], row)
        rows[identifier] = row
    return list(rows.values())


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def build_candidate(root, inputs, output, version, pilot):
    snapshot, excluded = preflight(inputs, version)
    _, core = graph(root / CORE)
    supported, findings, originals = audited_records(root, snapshot, core, excluded)
    require(not snapshot["relationships"], "Snapshot contains unexpected relationships")
    concepts = indexed(core["concepts"], "id")
    pairs = list(dict.fromkeys(map(tuple, snapshot["deferred_relationships"])))
    require(all(len(pair) == 2 and all(key in concepts for key in pair) for pair in pairs),
            "Invalid deferred relationship")
    require(not {row["id"] for row in core["claims"]} & {row["id"] for row in findings},
            "Finding conflicts with existing Core claim")
    if pilot:
        supported, findings, originals = supported[:2], findings[:2], originals[:2]

    output = output.resolve()
    require(not output.exists(), f"Candidate already exists: {output}")
    with tempfile.TemporaryDirectory(prefix=".tgeo-candidate-", dir=output.parent) as temp:
        candidate = Path(temp) / "candidate"
        for folder in ("03_Atlas_Core", "04_Website"):
            shutil.copytree(root / folder, candidate / folder)
        for directory in (CORE, WEB):
            path = candidate / directory
            dest_manifest, dest = graph(path)
            require(dest["claims"] == core["claims"], "Core and website claims differ")
            coverage_by_source = indexed(dest["coverage"], "source_id")
            excerpt_pages = {}
            for item in supported + findings:
                for evidence in item["evidence"]:
                    source, page = evidence["source_id"], evidence["pdf_page"]
                    excerpt_pages.setdefault(source, set()).add(page)
            for source, pages in sorted(excerpt_pages.items()):
                row = coverage_by_source.setdefault(source, {
                    "source_id": source, "pdf_pages": [], "state": "scan_verified_excerpts",
                    "scope": "Admitted audit excerpts only",
                })
                coverage_by_source[source] = {
                    **row, "audit_excerpt_pages": sorted(set(row.get("audit_excerpt_pages", [])) | pages)
                }
            coverage = list(coverage_by_source.values())
            additions = {"coverage": coverage,
                         "claims": merge("claims", dest["claims"], supported),
                         "scientific_findings": merge("scientific_findings", dest.get("scientific_findings", []), findings),
                         "finding_sources": merge("finding_sources", dest.get("finding_sources", []), originals)}
            for key, rows in additions.items():
                filename = dest_manifest["files"].setdefault(key, key + ".json")
                write(path / filename, rows)
            write(path / "manifest.json", dest_manifest)
            validate(graph(path)[1])
        write(candidate / "integration-report.json",
              {"snapshot": version, "pilot": pilot, "supported": len(supported), "corrected": len(findings),
               "excluded": sorted(excluded), "deferred_relationships": pairs,
               "preserved_relationships": len(core["relationships"])})
        subprocess.run([sys.executable, "-B", "-X", "utf8", "build.py"],
                       cwd=candidate / "04_Website", check=True)
        candidate.rename(output)


def stage(root, inputs, output, version, pilot):
    try:
        build_candidate(root, inputs, output, version, pilot)
    except ContentConflict as conflict:
        report = output.with_name(output.name + "-conflicts.json").resolve()
        if not report.exists():
            with tempfile.TemporaryDirectory(prefix=".tgeo-conflict-", dir=report.parent) as temp:
                staged = Path(temp) / "conflict.json"
                write(staged, {"snapshot": version, **conflict.record})
                staged.rename(report)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--inputs", type=Path, help="Unmodified pinned input checkout")
    parser.add_argument("--pilot", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    stage(root, args.inputs or root, args.output, args.version, args.pilot)
    print((args.output / "integration-report.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
