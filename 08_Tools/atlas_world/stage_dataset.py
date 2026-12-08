#!/usr/bin/env python3
"""Stage the editorially approved extraction records for the Atlas preview.

Deterministic and read-only on every input. Nothing here writes to 03_Atlas_Core.
Output goes to --out (default: the preview's src/data/staged).

Classification (see 04_Website/RENDERER.md "Data integration"):
  * Core concept (G...)            production node, unchanged.
  * Proposed concept (TGP-...)     staged node, only when the editorial review
                                   classified it as a new concept or a reuse of a
                                   proposal AND at least one approved item cites it.
                                   Permanent IDs are allocated by the controller, so
                                   the provisional TGP id is preserved as is.
  * Approved item (definition,     attached knowledge on its concept. Never a node.
    example, figure, term, ...)
  * Index-only item without a      counted, not attached anywhere.
    concept
  * Unresolved ontology review,    written to editorial_queue.json. Never a node,
    held or withdrawn records      never an edge.
Obsolete racial categories are index-only historical source records and are
refused as concepts by an explicit guard.
"""
import argparse, hashlib, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EDITORIAL = ROOT / "08_Tools/extraction/controller-runs/editorial-decisions-HUM-02"
CORE = ROOT / "03_Atlas_Core/data"
PROPOSALS = ROOT / "08_Tools/extraction/registry/proposals.json"
NODE_RESULTS = {"gap_proposed", "reuse_proposal"}
RACIAL = re.compile(r"negroid|mongoloid|caucasoid|australoid|capoid|\brace(s)?\b", re.I)
NORM = lambda s: re.sub(r"[^a-z0-9ก-๙ ]", "", (s or "").lower()).strip()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "07_Visual_Assets/Previews/atlas-world-v2/src/data/staged"))
    ap.add_argument("--fixture-out", default=str(ROOT / "07_Visual_Assets/Previews/atlas-world-v2/src/fixtures"))
    ap.add_argument("--core", default=str(CORE), help="Core data directory (use a checkout of main when the workspace lags)")
    args = ap.parse_args(argv)
    core_dir = Path(args.core)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)

    approved = load(EDITORIAL / "approved-inventory.json")
    classes = {k["ref"]: k for k in load(EDITORIAL / "classification-decisions.json")}
    approved_rels = load(EDITORIAL / "approved-relationships.json")
    rel_decisions = load(EDITORIAL / "relationship-decisions.json")
    item_decisions = load(EDITORIAL / "item-decisions.json")
    ontology = load(EDITORIAL / "ontology-review.json")
    vt = load(EDITORIAL / "staged-von-thunen.json")
    registry = {e["pid"]: e for e in load(PROPOSALS)["entries"]}
    core = load(core_dir / "concepts.json")
    categories = {c["id"]: c for c in load(core_dir / "categories.json")}
    core_ids = {c["id"] for c in core}
    core_labels = {NORM(c["label"]["en"]): c["id"] for c in core}
    for c in core:
        for a in c.get("aliases", []):
            core_labels.setdefault(NORM(a), c["id"])

    report = {"inputs": {p.name: sha(p) for p in [
        EDITORIAL / "approved-inventory.json", EDITORIAL / "classification-decisions.json",
        EDITORIAL / "approved-relationships.json", EDITORIAL / "ontology-review.json",
        EDITORIAL / "staged-von-thunen.json", PROPOSALS]}}

    # ---- 1. Which proposed concepts become staged nodes -------------------
    cited = Counter((a.get("concept_mapping") or {}).get("ref") for a in approved)
    node_refs, rejected_labels, merged = {}, [], []
    seen_norm = {}
    for ref, k in sorted(classes.items()):
        if not ref.startswith("TGP-") or k["result"] not in NODE_RESULTS or not cited.get(ref):
            continue
        label = k["label"]
        if RACIAL.search(label["en"] or ""):
            rejected_labels.append(ref); continue
        n = NORM(label["en"])
        if n in core_labels:
            merged.append({"ref": ref, "into": core_labels[n], "reason": "label equals a Core concept"}); continue
        if n in seen_norm:
            merged.append({"ref": ref, "into": seen_norm[n], "reason": "duplicate proposed label"}); continue
        seen_norm[n] = ref
        reg = registry.get(ref, {})
        parent = k.get("parent_core_concept") or (categories.get(k.get("category")) or {}).get("anchor")
        node_refs[ref] = {
            "id": ref, "label": label, "type": reg.get("type") or "concept",
            "status": "proposed", "category": k.get("category"), "parent": parent,
            "aliases": sorted({a["label"] for a in reg.get("aliases", [])}),
            "origin": "extraction_rollout_pr31", "rationale": k.get("rationale"),
        }
    # Von Thunen: staged by the owner's instruction. Once Core admits it (main: G000073)
    # the staged node is dropped and its items and relationship re-point to the Core concept.
    vp = vt["proposal"]
    vt_items = {i["id"] for i in vt["items"]}
    vt_core = next((c for c in core if NORM(c["label"]["en"]) == NORM(vp["en"]) or c.get("inventory_id") in vt_items), None)
    alias = {vp["pid"]: vt_core["id"]} if vt_core else {}
    if vt_core:
        if not any(m["ref"] == vp["pid"] for m in merged):
            merged.append({"ref": vp["pid"], "into": vt_core["id"], "reason": "admitted to Core"})
    else:
      node_refs[vp["pid"]] = {
          "id": vp["pid"], "label": {"en": vp["en"], "th": vp["th"]}, "type": vp.get("type", "model"),
          "status": "proposed", "category": vp["category"], "parent": vp["parent_core_concept"],
          "aliases": [], "origin": "extraction_rollout_pr31_staged", "rationale": vp.get("why")}
    report["merged_or_refused"] = merged
    report["refused_racial_labels"] = rejected_labels

    # ---- 2. Item routing ---------------------------------------------------
    approved_all = list(approved) + [i for i in vt["items"] if i["id"] not in {a["id"] for a in approved}]
    knowledge, routed, queue_items = [], Counter(), []
    held_ids = {d["record_id"] for d in item_decisions if d.get("decision") == "hold"}
    for a in approved_all:
        if a["id"] in held_ids:  # a hold wins over any approval elsewhere
            routed["held: editorial hold"] += 1; continue
        ref = (a.get("concept_mapping") or {}).get("ref")
        ref = alias.get(ref, ref)
        target = None
        if ref in node_refs or ref in core_ids:
            target = ref; routed["attached to concept"] += 1
        elif ref in classes and classes[ref]["result"] == "ontology_decided":
            target = classes[ref].get("parent_core_concept")
            routed["attached to parent core concept (decided index-only)"] += 1
        elif ref in classes and classes[ref]["result"] == "ontology_review":
            queue_items.append(a["id"]); routed["held: ontology review open"] += 1; continue
        elif ref in classes and classes[ref]["result"] == "reuse_core":
            target = ref; routed["attached to concept"] += 1
        else:
            routed["index-only, no concept"] += 1; continue
        if target is None:
            routed["index-only, no concept"] += 1; continue
        corrected = [x for x in a.get("audit", []) if x.get("state") == "admitted_correction"]
        knowledge.append({
            "id": a["id"], "concept": target, "kind": a["kind"], "item_type": a["item_type"],
            "label": a["label"], "gloss": a.get("gloss_en"), "volume": a["volume_id"],
            "pdf_page": a["pdf_page"], "printed_page": a.get("printed_page"), "page_id": a["page_id"],
            "review": a.get("review_status"), "ingest": "index_only",
            "correction": corrected[0]["reviewed_correction"] if corrected else None,
        })
    knowledge.sort(key=lambda r: r["id"])

    # ---- 3. Relationships --------------------------------------------------
    endpoints = set(node_refs) | core_ids
    seen_pair, edges, skipped = {}, [], Counter()
    for r in sorted(approved_rels + ([vt["relationship"]] if vt.get("relationship") else []), key=lambda r: r["id"]):
        r = dict(r, **{"from": alias.get(r["from"], r["from"]), "to": alias.get(r["to"], r["to"])})
        if r["from"] == r["to"]:
            skipped["self after merge"] += 1; continue
        if r["from"] not in endpoints or r["to"] not in endpoints:
            skipped["endpoint not a node"] += 1; continue
        pair = tuple(sorted([r["from"], r["to"]]) + [r["type"]])
        if pair in seen_pair:
            skipped["duplicate"] += 1; continue
        seen_pair[pair] = r["id"]
        edges.append({"id": r["id"], "from": r["from"], "to": r["to"], "type": r["type"],
                      "visibility": "provisional", "scientific_status": "pending",
                      "review": r["review_status"], "basis": r.get("basis"),
                      "evidence": r.get("evidence_item_ids", []), "strength": None})
    report["relationships"] = {"admitted_to_preview": len(edges), "skipped": dict(skipped)}

    # ---- 4. Editorial queue (kept apart from the graph) --------------------
    held_items = [d for d in item_decisions if d.get("decision") == "hold"]
    held_rels = [d for d in rel_decisions if d.get("decision") == "hold"]
    queue = {
        "note": "Unresolved editorial decisions. Not part of the graph; shown only in the Editorial queue panel.",
        "ontology_questions": [{"ref": o["ref"], "label": o["label"], "question": o.get("question"),
                                 "parent": o.get("parent_core_concept"), "items": o["items"]}
                                for o in ontology if o["result"] == "ontology_review"],
        "held_items": [{"id": d["record_id"], "batch": d.get("batch"), "reason": d.get("reason")} for d in held_items],
        "held_relationships": [{"id": d["record_id"], "batch": d.get("batch"), "reason": d.get("reason")} for d in held_rels],
        "withdrawn": {"items": sum(1 for d in item_decisions if d.get("decision") == "withdraw"),
                      "relationships": sum(1 for d in rel_decisions if d.get("decision") == "withdraw")},
        "items_waiting_on_ontology": sorted(queue_items),
    }

    per_node = Counter(k["concept"] for k in knowledge)
    for n in node_refs.values():
        n["knowledge_count"] = per_node.get(n["id"], 0)
    staged = {
        "schema": "tgeo-staged/0.1",
        "policy": "Staged preview layer. Every concept and relationship here is pending editorial approval and is not in Atlas Core.",
        "concepts": sorted(node_refs.values(), key=lambda c: c["id"]),
        "knowledge": knowledge, "relationships": edges,
    }
    report["counts"] = {
        "core_concepts": len(core_ids), "staged_proposed_concepts": len(node_refs),
        "approved_items_total": len(approved_all), "attached_knowledge": len(knowledge),
        "routing": dict(routed), "queue": {k: (len(v) if isinstance(v, list) else v) for k, v in queue.items() if k != "note"},
        "proposed_by_category": dict(Counter(n["category"] for n in node_refs.values()).most_common()),
        "item_kinds": dict(Counter(k["kind"] for k in knowledge)),
    }
    (out / "staged.json").write_text(json.dumps(staged, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    (out / "editorial_queue.json").write_text(json.dumps(queue, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    (out / "stage_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")

    # ---- 5. Record-level fixture (all approved items as nodes; NOT production) ----
    fx = Path(args.fixture_out); fx.mkdir(parents=True, exist_ok=True)
    fnodes = []
    for a in approved_all:
        ref = (a.get("concept_mapping") or {}).get("ref")
        k = classes.get(ref, {})
        core_parent = ref if ref in core_ids else (k.get("parent_core_concept") or "G000038")
        fnodes.append({"id": a["id"], "label": a["label"], "kind": a["kind"], "parent": core_parent, "volume": a["volume_id"]})
    fixture = {"name": "records-664", "synthetic": False, "note": "Every approved extracted record as a node. Real extracted data, not a production admission.",
               "nodes": fnodes}
    (fx / "records-664.js").write_text("window.ATLAS_FIXTURES=window.ATLAS_FIXTURES||{};window.ATLAS_FIXTURES['records-664']="
                                       + json.dumps(fixture, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")
    print(json.dumps(report["counts"], ensure_ascii=False, indent=1))
    print("relationships", report["relationships"], "merged", len(merged))


if __name__ == "__main__":
    sys.exit(main())
