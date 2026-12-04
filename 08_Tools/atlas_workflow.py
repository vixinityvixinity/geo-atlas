"""Page coverage, reviewed ontology intake, and local Atlas version selection."""
from collections import Counter, defaultdict
from copy import deepcopy
import json
import math
import os
from pathlib import Path
import re
import tempfile

from atlas_ingest import (candidates, digest, encode, normalized, page_key, read,
                          required_text, unique, validate_release)

KINDS = {"concept", "terminology", "formula", "classification", "figure", "example"}


def audit_pages(document, registry):
    result = {}
    for row in document["pages"]:
        source, number, *_ = registry[row["page_id"]]
        key = source, number
        if key in result or number != row["pdf_page"]:
            raise ValueError(f"Invalid audit coverage row: {row['page_id']}")
        result[key] = {"status": row["status"], "claim_ids": row["claim_ids"]}
    return result


def merge_audit(staged, curated):
    result = unique(staged, lambda row: row["id"])
    for identifier, row in unique(curated, lambda row: row["id"]).items():
        previous = result.get(identifier)
        if previous and (
            page_key(previous) != page_key(row)
            or previous["audit_handoff"]["record_sha256"] != row.get("audit_handoff", {}).get("record_sha256")
        ):
            raise ValueError(f"Review input is based on a different audit record: {identifier}")
        result[identifier] = row
    return [result[key] for key in sorted(result)]


def screening_candidates(checkpoint, registry):
    """Preserve the audit model's candidates outside the admission inputs."""
    results = {}
    for page_id, row in sorted(checkpoint.items()):
        source, number, *_ = registry[page_id]
        if row["metadata"]["key"] != page_id:
            raise ValueError(f"Screening checkpoint key mismatch: {page_id}")
        response = row["response"]["candidates"][0]
        if response["finishReason"] != "STOP":
            raise ValueError(f"Incomplete screening response: {page_id}")
        payload = json.loads(response["content"]["parts"][0]["text"])
        candidates_by_id = {}
        for item in payload["claims"]:
            fingerprint = digest(encode([page_id, item]))
            candidates_by_id[fingerprint] = {"candidate_id": f"{page_id}-model-{fingerprint}",
                                               "record": item}
        results[page_id] = {"source_id": source, "pdf_page": number,
                            "candidates": list(candidates_by_id.values()),
                            "review_notes": payload["review_notes"]}
    return results


def page_coverage(registry, pages, verifications, audit, claims, graph, inventory):
    by_page = defaultdict(list)
    objects = defaultdict(list)
    indexed_claims = {row["id"]: row for row in claims}
    for row in indexed_claims.values():
        by_page[page_key(row)].append(row["id"])
    for row in inventory:
        objects[page_key(row)].append(row["id"])
    admitted = {row["id"] for row in [*graph["claims"], *graph.get("scientific_findings", [])]}
    verified_pages, verified_claims = set(), defaultdict(list)
    for row in verifications:
        key = page_key(row)
        if row["status"] != "verified" or row["revision"] != digest(encode(sorted(pages[key]))):
            continue
        if "claim_id" in row:
            claim = indexed_claims.get(row["claim_id"])
            if claim and digest(encode(claim)) == row["claim_sha256"] and normalized(claim["quote"]) == normalized(row["transcript"]):
                verified_claims[key].append(row["claim_id"])
        else:
            verified_pages.add(key)
    return [
        {"page_id": page_id, "source_id": source, "pdf_page": number,
         "ocr_readings": len(pages.get(key, {})), "page_transcript_verified": key in verified_pages,
         "scan_verified_claim_ids": sorted(verified_claims[key]), "fact_audit": audit.get(key),
         "candidate_claim_ids": sorted(by_page[key]), "inventory_ids": sorted(objects[key]),
         "admitted_claim_ids": sorted(admitted.intersection(by_page[key]))}
        for page_id, (source, number, _, _) in sorted(registry.items())
        for key in [(source, number)]
    ]


def terms(row):
    return {normalized(text) for text in [*row["label"].values(), *row.get("aliases", [])] if text}


def position(identifier, cluster, graph, links):
    seeds = {row["concept_id"]: row for row in graph["layout"]}
    anchor = next(row["anchor"] for row in graph["clusters"] if row["id"] == cluster)
    placement = {row["concept_id"]: row["cluster_id"] for row in graph["spatial_memberships"]}
    datum = seeds.get(anchor)
    if not datum:
        cluster_row = next(row for row in graph["clusters"] if row["id"] == cluster)
        parent = cluster_row["parent_cluster"]
        while parent and not datum:
            cluster_row = next(row for row in graph["clusters"] if row["id"] == parent)
            datum = seeds.get(cluster_row["anchor"])
            parent = cluster_row["parent_cluster"]
    if not datum:
        return None
    nearby = [(seeds[row["target"]], row["strength"]) for row in links
              if row["target"] in seeds and placement.get(row["target"]) == cluster and row["strength"] > 0]
    scale = sum(weight for _, weight in nearby)
    x, y = datum["x"], datum["y"]
    if scale:
        x = .65*x + .35*sum(seed["x"]*weight for seed, weight in nearby)/scale
        y = .65*y + .35*sum(seed["y"]*weight for seed, weight in nearby)/scale
    heading = int(digest(identifier.encode())[:8], 16) / 2**32 * math.tau
    for step in range(len(seeds) + 1):
        radius = 30 + 7*step
        px = x + radius*math.cos(heading + step*2.399963)
        py = y + radius*math.sin(heading + step*2.399963)
        if all(math.hypot(px-seed["x"], py-seed["y"]) >= 18 for seed in seeds.values()):
            return {"concept_id": identifier, "x": round(px, 3), "y": round(py, 3),
                    "origin": "ingestion_semantic", "pinned": False}
    return None


def apply_inventory(graph, registry, rows, decisions):
    items = unique(rows, lambda row: required_text(row, "id"))
    decisions = unique(decisions, lambda row: required_text(row, "inventory_id"))
    if decisions.keys() - items.keys():
        raise ValueError("Inventory decision references a missing item")
    output = deepcopy(graph)
    concepts = {row["id"]: row for row in output["concepts"]}
    issued = {row["inventory_id"]: row for row in concepts.values() if "inventory_id" in row}
    accepted = {row["id"]: row for row in [*output["claims"], *output.get("scientific_findings", [])]}
    page_keys = {(source, number) for source, number, *_ in registry.values()}
    categories = {row["id"]: row for row in output["categories"]}
    placement = {row["concept_id"]: row["cluster_id"] for row in output["spatial_memberships"]}
    edge_ids = {row["id"] for row in output["relationships"]}
    queue = []
    for identifier, item in sorted(items.items()):
        kind = item["kind"]
        if kind not in KINDS or page_key(item) not in page_keys:
            raise ValueError(f"Unknown inventory kind or page: {identifier}")
        required_text(item, "locator")
        required_text(item, "source_text")
        item_hash = digest(encode(item))
        if identifier in issued:
            if issued[identifier]["inventory_sha256"] != item_hash:
                raise ValueError(f"An issued concept has a changed inventory item: {identifier}")
            continue
        decision = decisions.get(identifier)
        if not decision or decision["inventory_sha256"] != item_hash:
            queue.append({"inventory_id": identifier, "inventory_sha256": item_hash,
                          "reason": "inventory_review_required",
                          "matches": candidates(output, item.get("label", ""))})
            continue
        required_text(decision, "reviewer")
        disposition = decision["status"]
        if disposition in ("index_only", "duplicate", "rejected"):
            if disposition == "duplicate" and decision["concept_id"] not in concepts:
                raise ValueError(f"Unknown duplicate target: {identifier}")
            continue
        if disposition != "new_concept" or kind not in {"concept", "terminology", "classification"}:
            raise ValueError(f"Invalid ontology disposition: {identifier}")
        evidence_record = accepted.get(decision["evidence_claim_id"], {})
        passage = normalized(item["source_text"])
        quote_matches = (
            passage in normalized(evidence_record.get("quote", ""))
            or digest(passage.encode("utf-8")) == evidence_record.get("source_excerpt_sha256")
        )
        evidence = [row for row in evidence_record.get("evidence", [])
                    if page_key(row) == page_key(item) and row["locator"] == item["locator"]]
        if not evidence or not quote_matches:
            queue.append({"inventory_id": identifier, "inventory_sha256": item_hash,
                          "reason": "approved_passage_evidence_required"})
            continue
        cid = decision["concept_id"]
        if not re.fullmatch(r"G[0-9]{6,}", cid) or cid in concepts:
            raise ValueError(f"Concept ID must be an unused permanent Core ID: {cid}")
        category = categories[decision["category_id"]]
        aliases = decision.get("aliases", [])
        if not isinstance(aliases, list) or any(not isinstance(alias, str) or not alias.strip() for alias in aliases):
            raise ValueError(f"Invalid bilingual alias list: {identifier}")
        concept = {"id": cid, "label": {lang: required_text(decision["label"], lang) for lang in ("en", "th")},
                   "type": decision["type"], "aliases": aliases, "origin": "source",
                   "label_status": "editorial_normalization", "inventory_id": identifier,
                   "inventory_sha256": item_hash, "evidence": evidence,
                   "review": {"transcription": "verified", "scientific": "verified"},
                   "record_origin": "reviewed_ingestion"}
        if any(terms(prior) & terms(concept) for prior in concepts.values()) and not decision.get("homonym_rationale", "").strip():
            queue.append({"inventory_id": identifier, "inventory_sha256": item_hash, "reason": "duplicate_term_review"})
            continue
        links = decision.get("relationships", [])
        cluster_scores = Counter()
        for relation in links:
            edge_id = required_text(relation, "id")
            required_text(relation, "rationale")
            target, strength = relation["target"], relation["strength"]
            if edge_id in edge_ids or target not in concepts or type(strength) not in (int, float) or not 0 <= strength <= 1:
                raise ValueError(f"Invalid reviewed relationship: {edge_id}")
            edge_ids.add(edge_id)
            if strength:
                cluster_scores[placement[target]] += strength
            output["relationships"].append({
                "id": edge_id, "from": cid, "to": target, "type": relation["type"],
                "strength": strength, "origin": "source", "evidence": evidence,
                "visibility": "verified", "scientific_status": "verified",
            })
        fallback = placement[category["anchor"]]
        cluster = min(cluster_scores, key=lambda key: (-cluster_scores[key], key != fallback, key)) if cluster_scores else fallback
        seed = position(cid, cluster, output, links)
        if seed:
            output["layout"].append(seed)
        output["concepts"].append(concept)
        concepts[cid] = concept
        placement[cid] = cluster
        output["memberships"].append({"concept_id": cid, "category_id": category["id"], "role": "primary"})
        output["spatial_memberships"].append({"concept_id": cid, "cluster_id": cluster, "placement": "primary"})
        output["navigation"].append({"parent": category["anchor"], "child": cid, "origin": "ingestion"})
    validate_release(output)
    return output, queue


def select_version(directory, version):
    if not re.fullmatch(r"v1-[0-9a-f]{64}", version):
        raise ValueError("Expected a content-addressed Atlas version")
    selected = directory / version
    manifest = read(selected / "manifest.json")
    files = manifest["files"]
    if any(name != f"{key}.json" or not re.fullmatch(r"[a-z_]+", key) for key, name in files.items()):
        raise ValueError("Invalid snapshot file mapping")
    names = [*files.values(), "manifest.json"]
    actual = digest(encode({name: digest((selected / name).read_bytes()) for name in names}))
    if "v1-" + actual != version:
        raise ValueError("Snapshot content does not match its version")
    graph = {key: read(selected / name) for key, name in files.items()}
    validate_release(graph)
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as handle:
        pointer = Path(handle.name)
        handle.write(encode({"version": version}))
        handle.flush()
        os.fsync(handle.fileno())
    try:
        pointer.replace(directory / "CURRENT.json")
    finally:
        pointer.unlink(missing_ok=True)
    return selected
