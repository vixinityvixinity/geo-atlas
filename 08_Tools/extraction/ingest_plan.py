#!/usr/bin/env python3
"""Stage 6 preparation: turn a reviewed ontology-enrichment run into an ingestion plan, a validated candidate Core
and a populated Atlas World preview, without writing Core.

    python -B -X utf8 08_Tools/extraction/ingest_plan.py plan    --run 03_Atlas_Core/enrichment/<run> [--candidate-core <dir>]
    python -B -X utf8 08_Tools/extraction/ingest_plan.py preview --run 03_Atlas_Core/enrichment/<run> --out <staged dir>
    python -B -X utf8 08_Tools/extraction/ingest_plan.py backlog --out 03_Atlas_Core/ingestion/BACKLOG.md

`plan` gates every node and edge of the reviewed projection (enrich.py dry-run) and records why it may or may not
enter Core now. Gates are facts read from the inputs, never judgments:

  self_review_only          accepted only by a reviewer who proposed it (Claude, provisional); needs independent review
  flagged                   the self-review itself left it for the independent reviewer
  relevance_unconfirmed     the edge's layout strength rests on a relevance judgment that has not been confirmed
  needs_evidence_claim      a new concept needs an admitted claim at its locator (03_Atlas_Core/INGESTION.md);
                            approved inventory items are not admitted claims
  other_scope               a concept from another scope that this run only references; it enters with its own scope
  endpoint_not_admitted     an edge endpoint is not admitted under the same mode

`--admit independent` (production) admits only records with no gate. `--admit preview` also admits records whose
gates are review-only (self_review_only, flagged, relevance_unconfirmed, needs_evidence_claim, other_scope) so that
the reviewer can see the full projection; the preview is never an ingestion input.

Permanent IDs: the plan reserves G and R numbers above the current Core maximum, deterministically and append-only
(an existing reservation file is kept). A reservation is not an allocation: nothing is written to Core until the owner
authorizes ingestion. Output is byte-stable for the same inputs.
"""
import argparse
import json
from collections import Counter
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "03_Atlas_Core"))
import enrich  # noqa: E402
from validate import validate  # noqa: E402

SCHEMA = 1
RACIAL = re.compile(r"negroid|mongoloid|caucasoid|australoid|capoid|\brace(s)?\b", re.I)  # same guard as atlas_world/stage_dataset.py
REVIEW_ONLY = {"self_review_only", "flagged", "relevance_unconfirmed", "needs_evidence_claim", "claim_unverified", "other_scope"}
GATE_TEXT = {
    "self_review_only": "accepted only by Claude's provisional self-review; needs independent (ChatGPT or owner) review",
    "flagged": "the self-review left this for the independent reviewer",
    "relevance_unconfirmed": "layout strength rests on an unconfirmed relevance judgment",
    "needs_evidence_claim": "new concept needs an admitted evidence claim at its locator (approved inventory items are not admitted claims)",
    "claim_unverified": "a draft claim with a scan transcript exists (claims-manifest.json) but has no independent scientific verdict, so it is not admitted",
    "other_scope": "belongs to another scope; enters with that scope's ingestion",
    "endpoint_not_admitted": "an endpoint is not admitted in this mode",
}


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def num(prefix, ids):
    return max((int(i[1:]) for i in ids if re.fullmatch(prefix + r"\d{6}", i)), default=0)


def int_or_none(v):
    return int(v) if isinstance(v, str) and v.isdigit() else v if isinstance(v, int) else None


def context(run, core_dir, website_dir):
    run = Path(run)
    data, cand, ledger = load(run / "scope-input.json"), load(run / "candidates.json"), load(run / "review-decisions.json")
    ctx, problems, _, _ = enrich.build(data, cand, core_dir, ledger)
    if problems:
        raise SystemExit("enrichment run does not validate:\n" + "\n".join(problems))
    sa = load(run / "strength-assessment.json")
    strengths = {e["id"]: e for e in sa["edges"]}
    dr = enrich.integration_dry_run(ctx, website_dir, strengths={k: v["layout_strength"] for k, v in strengths.items()})
    return ctx, ledger, strengths, dr


def gates(ctx, ledger, strengths, dr, drafted=()):
    independent = bool((ledger.get("reviewer") or {}).get("independent"))
    flagged = {c["ref"] for c in ledger.get("confirmations", []) if c["level"] == "flagged"}
    status = {c["id"]: c["review_status"] for c in ctx.cand["classes"]}
    status.update({c["id"]: c["review_status"] for c in ctx.cand["categories"]})
    status.update({r["id"]: r["review_status"] for r in ctx.cand["relationships"]})
    placement = {p["ref"]: p["review_status"] for p in ctx.cand["placements"]}

    def review(rid, st):
        g = []
        if st == "accepted_provisional" or (st == "accepted" and not independent):
            g.append("self_review_only")
        if rid in flagged:
            g.append("flagged")
        return g

    nodes = {}
    for n in dr["nodes"]:
        nid, kind = n["id"], n["kind"]
        if kind == "staged":
            g = ["claim_unverified" if nid in drafted else "needs_evidence_claim"] + (["self_review_only"] if not independent else [])  # type audit is part of the self-review
            if placement.get(nid) == "accepted_provisional" and "self_review_only" not in g:
                g.append("self_review_only")
        elif kind == "class":
            g = review(nid, status[nid])
        elif kind == "category_anchor":
            g = review(nid[len("anchor:"):], status[nid[len("anchor:"):]])
        elif kind == "context":
            g = ["other_scope"]
        else:
            g = ["endpoint_not_admitted"]
        nodes[nid] = sorted(set(g))
    edges = {}
    for e in dr["edges"]:
        g = review(e["id"], e["status"]) if e["status"] != "approved_editorial" else []
        s = strengths.get(e["id"])
        if s and s.get("judgment_review") != "confirmed":
            g.append("relevance_unconfirmed")
        if s and (s.get("evidence_confidence") or {}).get("flagged_for_independent_review"):
            g.append("flagged")
        edges[e["id"]] = sorted(set(g))
    return nodes, edges


def secondary_gates(ctx, gate_n, gate_e, dr, sec, claims):
    """Gates under the Claude secondary review (not independent). A record clears only when every decision that covers it
    is a confirm (or a change that is applied) with no uncertainty; otherwise it is quarantined with the reason. Returns
    (nodes, edges, quarantine) where quarantine maps id -> reasons."""
    applied = sec.get("applied", {})
    dec = {}
    for key, idk in (("flagged_cases", "ref"), ("nodes", "ref"), ("edges", "id")):
        for x in sec.get(key, []):
            dec.setdefault(x[idk], []).append(x)
    cl = {c["claim_id"]: c for c in sec.get("claims", [])}
    by_ref = {}
    for m in claims:
        by_ref.setdefault(m["provisional_ref"], []).append(m["claim_id"])
    why = {}

    def decided(ref, is_edge):
        reasons = []
        for x in dec.get(ref, []):
            if x.get("uncertain"):
                reasons.append("reviewer uncertain: " + (x.get("rationale") or ""))
            elif x["decision"] == "confirm":
                if is_edge and x.get("relevance_confirmed") is False and ref not in applied.get("edge_strength", {}):
                    reasons.append("relevance not confirmed")
            elif x["decision"] == "change":
                if not (ref in applied.get("nodes", {}) or ref in applied.get("edge_strength", {})):
                    reasons.append("change not applied: " + (x.get("rationale") or ""))
            else:
                reasons.append("rejected: " + (x.get("rationale") or ""))
        if not dec.get(ref):
            reasons.append("no secondary decision")
        return reasons

    nodes, edges = {}, {}
    for n in dr["nodes"]:
        nid = n["id"]
        g = list(gate_n[nid])
        if n["kind"] in ("context",) or "endpoint_not_admitted" in g:
            nodes[nid] = g
            continue
        reasons = decided(nid, False)
        if n["kind"] == "staged":
            cids = by_ref.get(nid, [])
            if not cids:
                reasons.append("no evidence claim")
            for cid in cids:
                c = cl.get(cid)
                if not c:
                    reasons.append(f"claim {cid} has no secondary verdict")
                elif c.get("uncertain"):
                    reasons.append(f"claim {cid} uncertain: " + (c.get("rationale") or ""))
                elif c["quote_matches_scan"] is not True:
                    reasons.append(f"claim {cid} quotation does not match the scan")
                elif c["verdict"] not in ("approved", "corrected"):
                    reasons.append(f"claim {cid} verdict {c['verdict']}")
                elif c["verdict"] == "corrected" and not (c.get("finding") and c.get("scientific_sources")):
                    reasons.append(f"claim {cid} corrected without finding and sources")
        if reasons:
            why[nid] = reasons
            nodes[nid] = ["secondary_quarantine"]
        else:
            nodes[nid] = ["secondary_review_only"]
    for e in dr["edges"]:
        reasons = decided(e["id"], True)
        if reasons:
            why[e["id"]] = reasons
            edges[e["id"]] = ["secondary_quarantine"]
        else:
            edges[e["id"]] = ["secondary_review_only"]
    return nodes, edges, why


def apply_secondary(dr, sec):
    """Copy of the dry-run projection with the applied secondary changes (labels, types, strengths, dropped evidence)."""
    dr = json.loads(json.dumps(dr))
    ap = sec.get("applied", {})
    for n in dr["nodes"]:
        a = ap.get("nodes", {}).get(n["id"])
        if a:
            if a.get("label_th"):
                n["label"]["th"] = a["label_th"]
            if a.get("label_en"):
                n["label"]["en"] = a["label_en"]
            if a.get("reparent"):
                dr.setdefault("reparent", {})[n["id"]] = a["reparent"]
                n["nav_parent"] = a["reparent"]
            if a.get("type"):
                n["type"] = a["type"]
            n["aliases_add"] = a.get("aliases_add", [])
    for e in dr["edges"]:
        if e["id"] in ap.get("edge_strength", {}):
            e["strength"] = ap["edge_strength"][e["id"]]
        if e["id"] in ap.get("edge_drop_evidence", {}):
            e["drop_items"] = ap["edge_drop_evidence"][e["id"]]
    return dr


def admitted(nodes, edges, dr, mode):
    ok = (lambda g: not g) if mode == "independent" else (lambda g: set(g) <= {"secondary_review_only"}) if mode == "secondary" else (lambda g: set(g) <= REVIEW_ONLY)
    an = {k for k, g in nodes.items() if ok(g)}
    ae = set()
    for e in dr["edges"]:
        ends_ok = all(x in an or x.startswith("G") for x in (e["from"], e["to"]))
        if not ends_ok:
            edges[e["id"]] = sorted(set(edges[e["id"]]) | {"endpoint_not_admitted"})
        if ends_ok and ok(edges[e["id"]]):
            ae.add(e["id"])
    return an, ae


def reserve(path, core, node_ids, edge_ids, floors=()):
    """Append-only reservations of permanent numbers above the Core maximum and above other runs' reservation files (floors)."""
    res = load(path) if path and Path(path).exists() else {"schema": SCHEMA, "status": "reserved_not_allocated", "concepts": {}, "relationships": {}}
    others = [load(f) for f in floors if Path(f).exists() and Path(f).resolve() != Path(path).resolve()]
    g = max([num("G", [c["id"] for c in core["concepts"]]), num("G", res["concepts"].values())] + [num("G", o["concepts"].values()) for o in others])
    r = max([num("R", [x["id"] for x in core["relationships"]]), num("R", res["relationships"].values())] + [num("R", o["relationships"].values()) for o in others])
    order = {"category_anchor": 0, "class": 1, "staged": 2, "context": 3}
    for kind, nid in sorted(node_ids, key=lambda x: (order.get(x[0], 9), x[1])):
        if nid not in res["concepts"]:
            g += 1
            res["concepts"][nid] = f"G{g:06d}"
    for eid in sorted(edge_ids):
        if eid not in res["relationships"]:
            r += 1
            res["relationships"][eid] = f"R{r:06d}"
    res["note"] = ("Reserved, not allocated: no permanent ID is written to Core until the owner authorizes ingestion. "
                   "Another branch that allocates IDs first takes precedence; re-run the plan to re-reserve above it.")
    return res


def evidence_of(ctx, item_ids):
    out = []
    for iid in sorted(set(item_ids)):
        it = ctx.items.get(iid)
        if it:
            out.append({"source_id": it["source_id"], "pdf_page": it["pdf_page"], "printed_page": int_or_none(it.get("printed_page")),
                        "locator": it.get("locator") or iid, "method": "editorial_inventory", "item_id": iid})
    return out


def node_items(ctx, nid):
    if nid in ctx.concepts:
        return ctx.concepts[nid].get("items", [])
    if nid in ctx.classes:
        return ctx.classes[nid].get("evidence", {}).get("items", [])
    return []


def candidate_core(ctx, core, dr, res, an, ae, gate_n, gate_e, strengths, sec_claims=None):
    """Apply the admitted records to a copy of Core. Classes and the category anchor are navigation-level concepts."""
    d = json.loads(json.dumps(core))
    gid = lambda x: x if x.startswith("G") else res["concepts"].get(x)
    by = {n["id"]: n for n in dr["nodes"]}
    parents = enrich.parents_after(ctx, False)
    parents.update(dr.get("reparent", {}))
    cat_anchor = {c["id"]: c["anchor"] for c in d["categories"]}
    for cid in ctx.proposed_categories:
        if "anchor:" + cid in an:
            cat_anchor[cid] = gid("anchor:" + cid)
    clusters = {c["category_hint"]: c["id"] for c in d["clusters"] if c.get("category_hint")}

    def nav_parent(nid):
        p = parents.get(nid)
        if p in ctx.proposed_categories or p in cat_anchor:
            return cat_anchor.get(p)
        return gid(p) if p and (p.startswith("G") or p in an) else None

    def category(nid, hops=0):
        n = by.get(nid)
        if n and n.get("category") and n["kind"] != "category_anchor":
            return n["category"]
        if n and n["kind"] == "category_anchor":
            return n["category"]
        p = parents.get(nid)
        if p in ctx.proposed_categories or p in cat_anchor:
            return p
        if p and p.startswith("G"):
            return next((m["category_id"] for m in d["memberships"] if m["concept_id"] == p and m["role"] == "primary"), None)
        return category(p, hops + 1) if p and hops < 12 else None

    for cid, c in sorted(ctx.proposed_categories.items()):
        if "anchor:" + cid not in an:
            continue
        d["categories"].append({"id": cid, "label": c["label"]["en"], "parents": c["parents"], "anchor": gid("anchor:" + cid),
                                "label_th": c["label"]["th"], "origin": "enrichment", "provisional_id": cid})
        for child in c.get("children", []):
            for x in d["categories"]:
                if x["id"] == child and cid not in x["parents"]:
                    x["parents"] = x["parents"] + [cid]
        clusters.setdefault(cid, clusters.get(c["parents"][0]))
    new = sorted((n for n in dr["nodes"] if n["id"] in an), key=lambda n: gid(n["id"]))
    for n in new:
        g, nid = gid(n["id"]), n["id"]
        items = node_items(ctx, nid)
        aliases = []
        c = ctx.concepts.get(nid) or {}
        for m in c.get("consolidated_from", []):
            if m != nid:
                lab = (ctx.concepts.get(m) or {}).get("label", {}).get("en")
                if lab and lab.lower() != n["label"]["en"].lower():
                    aliases.append(lab)
        aliases += n.get("aliases_add", [])
        d["concepts"].append({
            "id": g, "label": n["label"], "type": n["type"], "aliases": sorted(set(aliases)),
            "origin": "source" if n["kind"] in ("staged", "context") else "context",
            "label_status": "editorial_normalization", "record_origin": "enrichment_ingestion_plan",
            "provisional_id": nid, "node_kind": n["kind"], "evidence": [{k: v for k, v in e.items() if k != "item_id"} for e in evidence_of(ctx, items)],
            "review": ({"transcription": "editorial_approved" if items else "not_applicable",
                        "scientific": "claude_secondary:" + "+".join(sorted({c["verdict"] for c in sec_claims.get(nid, [])})) if sec_claims and sec_claims.get(nid) else "pending",
                        "ontology": "claude_secondary_review", "independent": False}
                       if sec_claims is not None else
                       {"transcription": "editorial_approved" if items else "not_applicable", "scientific": "pending",
                        "ontology": "provisional_self_review" if "self_review_only" in gate_n[nid] else "independent"}),
            **({"claims": [c["claim_id"] for c in sec_claims.get(nid, [])]} if sec_claims and sec_claims.get(nid) else {}),
            "ingestion_gates": gate_n[nid]})
        cat = category(nid)
        d["memberships"].append({"concept_id": g, "category_id": cat, "role": "primary"})
        p = nav_parent(nid)
        if p and p != g:
            d["navigation"].append({"parent": p, "child": g, "origin": "enrichment"})
        cl = n.get("cluster") or clusters.get(cat) or n.get("branch")
        d["spatial_memberships"].append({"concept_id": g, "cluster_id": cl, "placement": "provisional"})
    for pl in ctx.cand["placements"]:  # secondary navigation homes
        if pl.get("secondary") and pl["ref"] in an and (pl["parent"] in an or pl["parent"].startswith("G")):
            d["navigation"].append({"parent": gid(pl["parent"]), "child": gid(pl["ref"]), "origin": "enrichment_secondary"})
    for cid, c in sorted(ctx.proposed_categories.items()):  # the child category's anchor also browses under the new one
        if "anchor:" + cid in an:
            for child in c.get("children", []):
                a = next((x["anchor"] for x in d["categories"] if x["id"] == child), None)
                if a:
                    d["navigation"].append({"parent": gid("anchor:" + cid), "child": a, "origin": "enrichment_secondary"})
    rels = {r["id"]: r for r in ctx.cand["relationships"]}
    rels.update({r["id"]: dict(r, tier="textbook", evidence={"items": r.get("evidence_item_ids", [])}) for r in enrich.approved_relationships(ctx)})
    for e in sorted((e for e in dr["edges"] if e["id"] in ae), key=lambda e: res["relationships"][e["id"]]):
        r = rels[e["id"]]
        d["relationships"].append({
            "id": res["relationships"][e["id"]], "from": gid(e["from"]), "to": gid(e["to"]), "type": e["type"],
            "evidence": [{k: v for k, v in x.items() if k != "item_id"} for x in evidence_of(ctx, [i for i in (r.get("evidence") or {}).get("items", []) if i not in e.get("drop_items", [])])],
            "origin": "source" if r.get("tier") == "textbook" else r.get("tier"), "tier": r.get("tier"),
            "qualifier": r.get("qualifier"), "scientific_status": "pending", "visibility": "provisional",
            "strength": e.get("strength"), "strength_rubric": 1 if e["id"] in strengths else None,
            "provisional_id": e["id"], "ingestion_gates": gate_e[e["id"]],
            **({"review": {"strength": "claude_secondary_review", "independent": False}} if sec_claims is not None else {})})
    return d


def plan(args):
    run = Path(args.run)
    core_dir, website = Path(args.core), Path(args.website_data)
    core = validate_load(core_dir)
    ctx, ledger, strengths, dr = context(run, core_dir, website)
    mpath = Path(args.out_dir or ROOT / "03_Atlas_Core/ingestion" / run.name) / "claims-manifest.json"
    drafted = {c["provisional_ref"] for c in load(mpath)["claims"] if c.get("claim_sha256")} if mpath.exists() else set()
    gate_n, gate_e = gates(ctx, ledger, strengths, dr, drafted)
    racial = [n["id"] for n in dr["nodes"] if RACIAL.search(n["label"]["en"] or "")]
    if racial:  # obsolete racial categories are index-only historical source records, never concepts
        raise SystemExit("refused: racial classification proposed as a concept: " + ", ".join(racial))
    out_dir = Path(args.out_dir or ROOT / "03_Atlas_Core/ingestion" / run.name)
    res = reserve(out_dir / "id-reservations.json", core,
                  [(n["kind"], n["id"]) for n in dr["nodes"] if n["kind"] in ("staged", "class", "category_anchor", "context")],
                  [e["id"] for e in dr["edges"]], floors=getattr(args, "after_reservations", None) or ())
    result = {}
    for mode in ("independent", "preview"):
        gn, ge = {k: list(v) for k, v in gate_n.items()}, {k: list(v) for k, v in gate_e.items()}
        an, ae = admitted(gn, ge, dr, mode)
        cc = candidate_core(ctx, core, dr, res, an, ae, gn, ge, strengths)
        stats = validate(cc)
        result[mode] = {"nodes": sorted(an), "edges": sorted(ae), "core_after": stats, "gates_nodes": gn, "gates_edges": ge}
        if args.candidate_core and mode == "preview":
            write_core(Path(args.candidate_core), cc, core_dir)
    sec_out = None
    sec_path = out_dir / "secondary-review.json"
    if sec_path.exists() and mpath.exists():
        sec_out = secondary_mode(ctx, core, dr, res, gate_n, gate_e, strengths, load(sec_path), load(mpath)["claims"], args.candidate_core_secondary, core_dir, result)
    excluded = exclusions(ctx)
    rows = inventory_rows(ctx, dr, res)
    p = {"schema": SCHEMA, "run": run.name, "stage": "ingestion-plan",
         "core_before": validate(core), "reviewer": ledger.get("reviewer"),
         "modes": {m: {k: v for k, v in r.items() if not k.startswith("gates")} for m, r in result.items()},
         "nodes": [dict(n, permanent_id_reserved=res["concepts"].get(n["id"]), gates=result["preview"]["gates_nodes"][n["id"]],
                        evidence=evidence_of(ctx, node_items(ctx, n["id"])))
                   for n in sorted(dr["nodes"], key=lambda n: n["id"])],
         "edges": [dict(e, permanent_id_reserved=res["relationships"].get(e["id"]), gates=result["preview"]["gates_edges"][e["id"]],
                        relevance=(strengths.get(e["id"]) or {}).get("relevance", {}).get("name"),
                        evidence_confidence=(strengths.get(e["id"]) or {}).get("evidence_confidence", {}).get("level"))
                   for e in sorted(dr["edges"], key=lambda e: e["id"])],
         "excluded": excluded, "inventory_rows": rows, "contract_checks": dr["checks"]}
    if sec_out:
        for n in p["nodes"]:
            n["secondary"] = "admitted" if n["id"] in set(result["secondary"]["nodes"]) else "quarantined"
        for e in p["edges"]:
            e["secondary"] = "admitted" if e["id"] in set(result["secondary"]["edges"]) else "quarantined"
        p["secondary_quarantine"] = sec_out["quarantine"]
    out_dir.mkdir(parents=True, exist_ok=True)
    if sec_out:
        for name in ("id-mapping-secondary.json", "candidate-delta-secondary.json", "verdicts-secondary.json", "quarantine-secondary.json"):
            enrich.dump(out_dir / name, sec_out[name])
    enrich.dump(out_dir / "id-reservations.json", res)
    enrich.dump(out_dir / "ingestion-plan.json", p)
    enrich.write(out_dir / "INGESTION_PLAN.md", plan_md(p, ctx))
    s = {m: {"nodes": len(r["nodes"]), "edges": len(r["edges"]), "core_after": r["core_after"]} for m, r in result.items()}
    print(json.dumps(s, sort_keys=True))
    return 0


def secondary_admit(ctx, dr, gate_n, gate_e, sec, claims):
    dr_s = apply_secondary(dr, sec)
    sn, se, why = secondary_gates(ctx, gate_n, gate_e, dr, sec, claims)
    parents = enrich.parents_after(ctx, False)
    parents.update(dr_s.get("reparent", {}))
    while True:  # a node whose navigation parent is a non-Core node that is not admitted cannot be placed: cascade
        an, ae = admitted(sn, se, dr_s, "secondary")
        bad = []
        for n in sorted(an):
            q = parents.get(n)
            q = "anchor:" + q if q in ctx.proposed_categories else q
            if q and not q.startswith("G") and q not in an and q in sn:
                bad.append((n, q))
        if not bad:
            break
        for n, q in bad:
            sn[n] = ["secondary_quarantine"]
            why.setdefault(n, []).append("parent not admitted: " + q)
    for e in dr["edges"]:
        if e["id"] not in ae and "endpoint_not_admitted" in se[e["id"]] and "secondary_quarantine" not in se[e["id"]]:
            why.setdefault(e["id"], []).append("an endpoint is not admitted")
    return dr_s, an, ae, sn, se, why


def secondary_mode(ctx, core, dr, res, gate_n, gate_e, strengths, sec, claims, dest, core_dir, result):
    """Mode `secondary`: what the Claude secondary review admits. Not independent confirmation; never an ingestion input
    for production until the owner authorizes it. Returns the extra output files."""
    dr_s, an, ae, sn, se, why = secondary_admit(ctx, dr, gate_n, gate_e, sec, claims)
    cl = {c["claim_id"]: c for c in sec["claims"]}
    sec_claims = {}
    for m in claims:
        if m["claim_id"] in cl:
            sec_claims.setdefault(m["provisional_ref"], []).append(cl[m["claim_id"]])
    cc = candidate_core(ctx, core, dr_s, res, an, ae, sn, se, strengths, sec_claims)
    stats = validate(cc)
    result["secondary"] = {"nodes": sorted(an), "edges": sorted(ae), "core_after": stats, "gates_nodes": sn, "gates_edges": se}
    if dest:
        write_core(Path(dest), cc, core_dir)
    kind = {n["id"]: n["kind"] for n in dr["nodes"]}
    before = {k: {x["id"] for x in core[k]} for k in ("concepts", "relationships")}
    delta = {"schema": SCHEMA, "run": sec["run"], "reviewer": sec["reviewer"], "status": "candidate_not_ingested",
             "concepts": [c for c in cc["concepts"] if c["id"] not in before["concepts"]],
             "relationships": [r for r in cc["relationships"] if r["id"] not in before["relationships"]],
             "categories": [c for c in cc["categories"] if c["id"] not in {x["id"] for x in core["categories"]}],
             "navigation": [x for x in cc["navigation"] if x not in core["navigation"]],
             "memberships": [x for x in cc["memberships"] if x not in core["memberships"]],
             "spatial_memberships": [x for x in cc["spatial_memberships"] if x not in core["spatial_memberships"]]}
    mapping = {"schema": SCHEMA, "run": sec["run"], "status": "reserved_not_allocated",
               "note": "Reversible: remove the listed permanent IDs (and the navigation, membership and spatial rows that name them) to roll the candidate back; provisional IDs remain the stable handles in the enrichment run.",
               "concepts": [{"provisional": n, "permanent": res["concepts"][n], "kind": kind[n]} for n in sorted(an, key=lambda x: res["concepts"][x])],
               "relationships": [{"provisional": e, "permanent": res["relationships"][e]} for e in sorted(ae, key=lambda x: res["relationships"][x])]}
    ver = [{"claim_id": c["claim_id"], "claim_sha256": c["claim_sha256"], "status": c["verdict"],
            "reviewer": sec["reviewer"]["name"] + " (not independent)", "rationale": c["rationale"],
            **({"finding": c["finding"], "scientific_sources": c["scientific_sources"]} if c["verdict"] == "corrected" else {})}
           for c in sec["claims"] if c["quote_matches_scan"] is True and not c.get("uncertain") and c["verdict"] in ("approved", "corrected")
           and any(m["claim_id"] == c["claim_id"] and m["provisional_ref"] in an for m in claims)]
    quarantine = {"schema": SCHEMA, "run": sec["run"], "note": "Held out of the secondary candidate. Each needs a human or ChatGPT decision or a fix; none was weakened to pass.",
                  "records": [{"id": k, "reasons": v} for k, v in sorted(why.items())]}
    return {"quarantine": quarantine["records"], "id-mapping-secondary.json": mapping, "candidate-delta-secondary.json": delta,
            "verdicts-secondary.json": {"schema": SCHEMA, "format": "atlas_ingest --verdicts (revision and OCR queue ids fill on the workspace)", "verdicts": ver},
            "quarantine-secondary.json": quarantine}


def validate_load(core_dir):
    manifest = load(core_dir / "manifest.json")
    return {k: load(core_dir / v) for k, v in manifest["files"].items()}


def write_core(dest, d, core_dir):
    dest.mkdir(parents=True, exist_ok=True)
    manifest = load(core_dir / "manifest.json")
    for k, v in manifest["files"].items():
        enrich.dump(dest / v, d[k])
    enrich.dump(dest / "manifest.json", dict(manifest, dataset_id=manifest.get("dataset_id", "core") + "+ingestion-preview"))


def exclusions(ctx):
    out = []
    for m, s in sorted(ctx.merged.items()):
        out.append({"ref": m, "label": ctx.concepts[m]["label"], "disposition": "consolidated", "into": s,
                    "detail": "source records kept on the surviving node; label kept as alias"})
    for r, x in sorted(ctx.index_only.items()):
        out.append({"ref": r, "label": ctx.concepts[r]["label"], "disposition": "index_only", "detail": x["rationale"]})
    for r, n in sorted(ctx.not_staged.items()):
        out.append({"ref": r, "label": n["label"], "disposition": "not_staged", "detail": n.get("disposition") or n.get("result")})
    for r in sorted(ctx.cand["relationships"], key=lambda r: r["id"]):
        if r["review_status"] in ("held", "rejected"):
            out.append({"ref": r["id"], "label": {"en": f'{ctx.label(r["from"])} {r["type"]} {ctx.label(r["to"])}'},
                        "disposition": r["review_status"], "detail": r["rationale"]})
    for r in enrich.dangling_approved(ctx):
        out.append({"ref": r["id"], "label": {"en": f'{ctx.label(r["from"])} {r["type"]} {ctx.label(r["to"])}'},
                    "disposition": "held_index_only_endpoint", "detail": "approved link whose endpoint became index-only; statement kept as evidence"})
    return out


def inventory_rows(ctx, dr, res):
    """Draft --inventory-decisions rows (03_Atlas_Core/INGESTION.md). One new_concept per new node (its first concept-kind
    item), duplicate for every further mention, the survivor's id for consolidated headings, index_only otherwise.
    inventory_sha256 is filled on the workspace from the editorial ingestion decisions."""
    rows, staged = [], {n["id"] for n in dr["nodes"] if n["kind"] == "staged"}
    for iid, it in sorted(ctx.items.items()):
        ref = it.get("ref")
        if ref in staged:
            items = sorted(ctx.concepts[ref]["items"], key=lambda i: (ctx.items.get(i, {}).get("kind") != "concept", i))
            status = "new_concept" if items and items[0] == iid else "duplicate"
            rows.append({"inventory_id": iid, "status": status, "concept_id_reserved": res["concepts"].get(ref), "provisional_ref": ref,
                         "evidence_claim_id": None, "inventory_sha256": None})
        else:
            rows.append({"inventory_id": iid, "status": "index_only", "provisional_ref": ref,
                         "reason": "index-only heading" if ref in ctx.index_only else "outside this run's admitted nodes"})
    return rows


def count(rows, key):
    return dict(sorted(Counter(key(r) for r in rows).items()))


def plan_md(p, ctx):
    L = [f"# Ingestion plan: {p['run']}", "",
         "Generated by `08_Tools/extraction/ingest_plan.py plan`. Nothing here is written to Core; permanent numbers are reserved, not allocated.", "",
         "## Result", "",
         "| Mode | Nodes admitted | Edges admitted | Core concepts after | Core relationships after | Candidate Core validates |",
         "|---|---|---|---|---|---|"]
    for m, r in p["modes"].items():
        L.append(f"| {m} | {len(r['nodes'])} | {len(r['edges'])} | {r['core_after']['concepts']} | {r['core_after']['relationships']} | yes |")
    L += ["", f"Core before: {p['core_before']['concepts']} concepts, {p['core_before']['relationships']} relationships, "
          f"{p['core_before']['categories']} categories.", "",
          "`independent` is what may enter production Core now. `preview` adds records that wait only on review; it feeds the website preview. "
          "`secondary` (when `secondary-review.json` exists) is what the Claude secondary review admits: a fresh Claude reviewer, not independent ChatGPT confirmation, and not a production input until the owner authorizes it.", "",
          "## Gates", "", "| Gate | Nodes | Edges | Meaning |", "|---|---|---|---|"]
    gn = Counter(g for n in p["nodes"] for g in n["gates"])
    ge = Counter(g for e in p["edges"] for g in e["gates"])
    for g in sorted(set(gn) | set(ge)):
        L.append(f"| `{g}` | {gn.get(g, 0)} | {ge.get(g, 0)} | {GATE_TEXT[g]} |")
    L += ["", "## Nodes", "", "| Provisional id | Reserved | Kind | Type | English | Thai | Gates | Secondary |", "|---|---|---|---|---|---|---|---|"]
    for n in p["nodes"]:
        L.append(f"| {n['id']} | {n['permanent_id_reserved'] or ''} | {n['kind']} | {n['type']} | {n['label']['en']} | {n['label'].get('th') or ''} | {', '.join(n['gates']) or 'none'} | {n.get('secondary', '')} |")
    L += ["", "## Edges", "", "| Provisional id | Reserved | From | Type | To | Strength | Relevance | Gates | Secondary |", "|---|---|---|---|---|---|---|---|---|"]
    for e in p["edges"]:
        L.append(f"| {e['id']} | {e['permanent_id_reserved']} | {ctx.label(e['from'])} | {e['type']} | {ctx.label(e['to'])} | {e['strength']} | {e['relevance'] or ''} | {', '.join(e['gates']) or 'none'} | {e.get('secondary', '')} |")
    if p.get("secondary_quarantine"):
        L += ["", "## Quarantined by the secondary review", "", "Held out of the secondary candidate; each needs a decision or a fix. Nothing was weakened to pass.", ""]
        for x in p["secondary_quarantine"]:
            L.append(f"- {x['id']}: " + "; ".join(r.replace("\n", " ")[:160] for r in x["reasons"]))
    L += ["", "## Deduplicated and excluded records", "", "| Ref | Label | Disposition | Detail |", "|---|---|---|---|"]
    for x in p["excluded"]:
        L.append(f"| {x['ref']} | {x['label'].get('en')} | {x['disposition']} | {x['detail']} |")
    L += ["", "## Inventory rows (draft `--inventory-decisions`)", "",
          "Counts by status: " + ", ".join(f"{k} {v}" for k, v in count(p["inventory_rows"], lambda r: r["status"]).items()) + ".", "",
          "`new_concept` rows still need `evidence_claim_id` (an admitted claim at the item's locator) and `inventory_sha256` from the workspace.", "",
          "## Contract checks (enrich.py dry-run)", ""]
    for c in p["contract_checks"]:
        L.append(f"- {c['check']}: {'pass' if c['pass'] else 'FAIL'} ({c['severity']})")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- website preview data

def node_evidence(ctx, nid):
    src = ctx.classes.get(nid) or {}
    ev = src.get("evidence") or {}
    return {"tier": src.get("tier", "textbook"), "items": sorted(ev.get("items", [])), "citations": ev.get("citations", [])}


def placement_evidence(ctx, ref):
    """Evidence of the reviewed navigation placement of a staged concept, when it has one."""
    pl = next((p for p in ctx.cand["placements"] if p["ref"] == ref and not p.get("secondary")), None)
    ev = (pl or {}).get("evidence") or {}
    return {"tier": (pl or {}).get("tier", "textbook"), "items": sorted(ev.get("items", [])), "citations": ev.get("citations", [])}

def preview(args):
    """Overlay the reviewed enrichment onto the Atlas World staged layer (04_Website/world/data/staged) for review."""
    run = Path(args.run)
    ctx, ledger, strengths, dr = context(run, Path(args.core), Path(args.website_data))
    mpath = ROOT / "03_Atlas_Core/ingestion" / run.name / "claims-manifest.json"
    drafted = {c["provisional_ref"] for c in load(mpath)["claims"] if c.get("claim_sha256")} if mpath.exists() else set()
    gate_n, gate_e = gates(ctx, ledger, strengths, dr, drafted)
    review = "self_review"
    if args.mode == "secondary":
        sec = load(ROOT / "03_Atlas_Core/ingestion" / run.name / "secondary-review.json")
        dr, an, ae, gate_n, gate_e, _ = secondary_admit(ctx, dr, gate_n, gate_e, sec, load(mpath)["claims"])
        review = "claude_secondary"
    else:
        an, ae = admitted(gate_n, gate_e, dr, "preview")
    src = Path(args.staged)
    staged, queue, report = load(src / "staged.json"), load(src / "editorial_queue.json"), load(src / "stage_report.json")
    parents = enrich.parents_after(ctx, False)
    parents.update(dr.get("reparent", {}))
    anchor_id = lambda c: "ENR-" + c  # category anchors become preview nodes
    by = {n["id"]: n for n in dr["nodes"]}
    gone = set(ctx.merged) | set(ctx.index_only)

    def preview_parent(nid):
        p = parents.get(nid)
        return anchor_id(p) if p in ctx.proposed_categories else p

    concepts = []
    for c in staged["concepts"]:
        if c["id"] in gone:
            continue
        c = dict(c)
        n = by.get(c["id"])
        if n and c["id"] in an and n["kind"] == "staged":
            c.update(label=n["label"], type=n["type"], status="enrichment_provisional", parent=preview_parent(c["id"]) or c.get("parent"),
                     enrichment={"run": run.name, "kind": "staged", "gates": gate_n[c["id"]], "review": review, "evidence": placement_evidence(ctx, c["id"])})
            if ctx.concepts[c["id"]].get("consolidated_from"):
                c["aliases"] = sorted(set(c.get("aliases", [])) | {ctx.concepts[m]["label"]["en"] for m in ctx.merged if ctx.merged[m] == c["id"]})
        concepts.append(c)
    have = {c["id"] for c in concepts}
    for n in sorted(dr["nodes"], key=lambda n: n["id"]):  # classes, the category anchor and scan-extracted concepts
        nid = anchor_id(n["id"][len("anchor:"):]) if n["kind"] == "category_anchor" else n["id"]
        if n["id"] in an and nid not in have and n["kind"] != "context":
            concepts.append({"id": nid, "label": n["label"], "type": n["type"], "category": n.get("category") or "cat-human",
                             "parent": preview_parent(n["id"]) if n["kind"] != "category_anchor" else ctx.proposed_categories[n["id"][7:]]["navigation_parent"],
                             "status": "enrichment_provisional", "aliases": [], "knowledge_count": 0,
                             "origin": "ontology_enrichment", "rationale": (ctx.classes.get(n["id"]) or ctx.proposed_categories.get(n["id"][7:]) or {}).get("rationale", ""),
                             "enrichment": {"run": run.name, "kind": n["kind"], "gates": gate_n[n["id"]], "review": review, "evidence": node_evidence(ctx, n["id"])}})
            have.add(nid)
    remap = lambda x: ctx.merged.get(x, x)
    knowledge = []
    for k in staged["knowledge"]:
        k = dict(k, concept=remap(k["concept"]) if k["concept"] not in ctx.index_only else None)
        knowledge.append(k)
    have_k = {k["id"] for k in knowledge}
    for iid, it in sorted(ctx.items.items()):  # bounded scan-extraction items (p.90) are not in the staged layer yet
        if iid not in have_k and it.get("ref") in have:
            knowledge.append({"concept": it["ref"], "correction": None, "gloss": it.get("gloss_en"), "id": iid, "ingest": "index_only",
                              "item_type": it.get("item_type"), "kind": it.get("kind"), "label": it.get("label"), "page_id": it["page_id"],
                              "pdf_page": it["pdf_page"], "printed_page": it.get("printed_page"), "review": "pending_editorial", "volume": it["page_id"].split("-p")[0]})
    rels, seen = [], set()
    for r in staged["relationships"]:
        f, t = remap(r["from"]), remap(r["to"])
        if r["from"] in ctx.index_only or r["to"] in ctx.index_only or f == t:
            continue
        s = (strengths.get(r["id"]) or {}).get("layout_strength")
        if review == "claude_secondary" and r["id"] in ae:
            s = next((e["strength"] for e in dr["edges"] if e["id"] == r["id"]), s)
        rels.append(dict(r, **{"from": f, "to": t, "strength": s if s is not None else r.get("strength")}))
        seen.add(r["id"])
    for e in sorted(dr["edges"], key=lambda e: e["id"]):
        if e["id"] in ae and e["id"] not in seen:
            r = next((x for x in ctx.cand["relationships"] if x["id"] == e["id"]), {})
            rels.append({"basis": r.get("tier", "textbook"), "evidence": (r.get("evidence") or {}).get("items", []), "from": e["from"], "to": e["to"],
                         "id": e["id"], "review": "accepted_provisional", "scientific_status": "pending", "strength": e["strength"], "type": e["type"],
                         "visibility": "provisional", "qualifier": r.get("qualifier"), "rationale": r.get("rationale")})
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    staged_out = dict(staged, concepts=sorted(concepts, key=lambda c: c["id"]), knowledge=knowledge, relationships=rels,
                      policy=staged["policy"] + " Preview overlay: reviewed ontology enrichment (" + run.name + "), " + ("accepted by Claude secondary review, not independent; not Core." if review == "claude_secondary" else "provisional pending independent review; not Core."))
    enrich.dump(out / "staged.json", staged_out)
    enrich.dump(out / "editorial_queue.json", queue)
    enrich.dump(out / "stage_report.json", dict(report, enrichment_preview={"run": run.name, "nodes": len(an), "edges": len(ae)}))
    print(json.dumps({"concepts": len(staged_out["concepts"]), "relationships": len(rels), "enrichment_nodes": len(an), "enrichment_edges": len(ae)}))
    return 0


# ---------------------------------------------------------------- backlog across all reviewed batches

def backlog(args):
    """Deterministic view of the reviewed backlog (batches 0003-0021 as staged for Atlas World): duplicate candidates across
    batches and against Core, and the scopes still waiting for enrichment."""
    staged = load(args.staged)
    core = load(Path(args.core) / "concepts.json")
    done, prepared = set(), {}
    for run in sorted((ROOT / "03_Atlas_Core/enrichment").iterdir()):
        if (run / "scope-input.json").exists():
            si = load(run / "scope-input.json")
            refs = {c["ref"] for c in si["concepts"] if c["scopes"]}
            if (run / "candidates.json").exists():  # discovery done: the run counts as enriched
                done |= refs
            else:  # collected and hinted deterministically; AI discovery not yet run
                prepared[run.name] = {"concepts": len(refs), "items": len(si["items"]), "relationships": len(si["relationships"]),
                                      "questions": sum(1 for c in si["concepts"] if c["scopes"] and c.get("question") and not c.get("decided_by")),
                                      "not_staged": len(si["not_staged"])}
    def key(lab):
        lab = unicodedata.normalize("NFC", re.sub(r"\([^)]*\)", " ", lab)).casefold()
        lab = re.sub(r"[^\w\u0E00-\u0E7F]+", " ", lab).strip()
        return re.sub(r"(?<=[a-z])s\b", "", lab) or None  # crude English plural fold

    names = {}
    for c in core:
        for lab in [c["label"].get("en"), c["label"].get("th")] + list(c.get("aliases", [])):
            if lab:
                if key(lab):
                    names.setdefault(key(lab), set()).add(c["id"])
    for c in staged["concepts"]:
        for lab in [c["label"].get("en"), c["label"].get("th")] + list(c.get("aliases", [])):
            if lab:
                if key(lab):
                    names.setdefault(key(lab), set()).add(c["id"])
    heads = {}
    for c in staged["concepts"]:
        if enrich.variant_key(c["label"]["en"]):
            heads.setdefault(enrich.variant_key(c["label"]["en"]), set()).add(c["id"])
    exact = sorted(sorted(v) for k, v in names.items() if len(v) > 1)
    variant = sorted(sorted(v) for k, v in heads.items() if len(v) > 1 and sorted(v) not in exact)
    by_id = {c["id"]: c for c in staged["concepts"]} | {c["id"]: c for c in core}
    toks = {c["id"]: frozenset(t for t in (key(c["label"]["en"]) or "").split() if t not in enrich.STOP) for c in by_id.values()}
    nested = sorted((a, b) for a in toks for b in toks if a != b and toks[a] and toks[a] < toks[b])  # "Urbanization" < "Urbanization in LEDC"
    vols = {}
    for k in staged["knowledge"]:
        if k.get("concept"):
            vols.setdefault(k["concept"], set()).add(k["volume"])
    multi = sorted(c for c, v in vols.items() if len(v) > 1)
    k_per = Counter(k["concept"] for k in staged["knowledge"] if k.get("concept"))
    pending = [c for c in staged["concepts"] if c["id"] not in done]
    by_cat = Counter(c["category"] for c in pending)
    L = ["# Reviewed backlog for ingestion", "",
         "Generated by `08_Tools/extraction/ingest_plan.py backlog` from the Atlas World staged layer (editorially reviewed batches 0003-0021) and Core.", "",
         f"- Staged concepts: {len(staged['concepts'])}; attached approved records: {len(staged['knowledge'])}; approved relationships: {len(staged['relationships'])}.",
         f"- In an enrichment run already: {len(staged['concepts']) - len(pending)}; waiting for enrichment: {len(pending)}.",
         f"- Duplicate candidates: {len(exact)} exact label or alias collisions, {len(variant)} variant pairs (MEDC/LEDC-style or head-noun forms). "
         "These are lexical: a reviewer decides each by meaning.",
         f"- Concepts whose approved records come from more than one textbook volume (already merged across textbooks): {len(multi)}.",
         f"- Nested labels (one label's words inside another's; candidate broader/narrower pairs, not duplicates): {len(nested)}.", "",
         "## Scopes waiting for enrichment (by primary category)", "", "| Category | Concepts | Approved records |", "|---|---|---|"]
    for cat, n in sorted(by_cat.items(), key=lambda x: (-x[1], x[0])):
        L.append(f"| {cat} | {n} | {sum(k_per[c['id']] for c in pending if c['category'] == cat)} |")
    if prepared:
        L += ["", "## Prepared scopes (collected and hinted; AI discovery not run)", "",
              "`enrich.py collect --scopes <id>` and `hints` ran deterministically. The next step is one AI discovery pass per scope, after the pilot clears independent review.", "",
              "| Run | Staged concepts | Context items | Approved relationships | Open ontology questions | Not staged |", "|---|---|---|---|---|---|"]
        for name, v in sorted(prepared.items()):
            L.append(f"| {name} | {v['concepts']} | {v['items']} | {v['relationships']} | {v['questions']} | {v['not_staged']} |")
    L += ["", "## Exact label or alias collisions", ""]
    for g in exact:
        L.append("- " + "; ".join(f"{i} {by_id[i]['label']['en']}" for i in g))
    L += ["", "## Variant pairs", ""]
    for g in variant:
        L.append("- " + "; ".join(f"{i} {by_id[i]['label']['en']}" for i in g))
    L += ["", "## Merged across textbook volumes", ""]
    for c in multi:
        L.append(f"- {c} {by_id[c]['label']['en']}: " + ", ".join(sorted(vols[c])))
    L += ["", "## Nested labels (broader -> narrower)", ""]
    for a, b in nested:
        L.append(f"- {a} {by_id[a]['label']['en']} -> {b} {by_id[b]['label']['en']}")
    enrich.write(args.out, "\n".join(L) + "\n")
    print(json.dumps({"staged": len(staged["concepts"]), "pending": len(pending), "exact": len(exact), "variant": len(variant), "multi_volume": len(multi), "nested": len(nested)}))
    return 0


# ---------------------------------------------------------------- evidence claims for new concepts (owner decision 2026-12-10)

def claims(args):
    """Draft one textbook claim per new concept from its scan-checked approved item, in atlas_ingest's --claims shape, with
    an excerpt-verification draft and no scientific verdict (the independent reviewer gives it). Claims quote source text,
    so --out must be a workspace-only directory; --manifest (committable) records ids and hashes, never text."""
    sys.path.insert(0, str(ROOT / "08_Tools"))
    from atlas_ingest import digest, encode
    plan_ = load(args.plan)
    editorial = Path(args.editorial)
    items = {i["id"]: i for i in load(editorial / "approved-inventory.json")}
    decisions = {d["record_id"]: d for d in load(editorial / "item-decisions.json")}
    run = ROOT / "03_Atlas_Core/enrichment" / plan_["run"]
    ctx, _, _, dr = context(run, Path(args.core), Path(args.website_data))
    parents = enrich.parents_after(ctx, False)
    anchors = {c["id"]: c["anchor"] for c in load(Path(args.core) / "categories.json")}

    def core_subject(ref, hops=0):  # nearest Core concept above the new one (the C000072 precedent: claim about a model, subject its discipline)
        p = parents.get(ref)
        if p is None or hops > 12:
            return None
        if p.startswith("G"):
            return p
        if p in anchors:
            return anchors[p]
        if p in ctx.proposed_categories:
            return ctx.proposed_categories[p]["navigation_parent"]
        return core_subject(p, hops + 1)

    reviewer = next(iter({d["reviewer"] for d in decisions.values()}), None)
    transcripts = {t["claim_id"]: t for t in load(args.transcripts)} if args.transcripts else {}
    reader = args.transcript_reviewer
    overlay = {i["id"]: dict(i, source_id=x["source_id"], pdf_page=x["pdf_page"], printed_page=x["printed_page"])
               for x in (ctx.cand.get("editorial_overlay") or {}).get("scan_extractions", []) for i in x.get("items", [])}
    out_claims, verifications, manifest = [], [], []
    for row in sorted((r for r in plan_["inventory_rows"] if r["status"] == "new_concept"), key=lambda r: r["inventory_id"]):
        iid, ref = row["inventory_id"], row["provisional_ref"]
        it, dec = items.get(iid), decisions.get(iid) or {}
        flags = []
        label = ctx.concepts[ref]["label"]
        entry = {"claim_id": "ENRC-" + iid, "inventory_id": iid, "provisional_ref": ref, "concept_reserved": row["concept_id_reserved"],
                 "subject": core_subject(ref), "editorial_decision": dec.get("decision"), "scan_sha256": (dec.get("scan") or {}).get("sha256")}
        tr = transcripts.get(entry["claim_id"])
        usable = bool(tr and tr.get("transcript") and tr.get("status") in ("transcribed", "partial") and tr.get("supports_gloss"))
        if it is None:  # bounded scan extraction (HUM-01 p.90): gloss only, no stored source text
            if not usable:
                flags.append("needs_transcript")
                entry.update(flags=flags, quote_sha256=None, claim_sha256=None)
                manifest.append(entry)
                continue
            o = overlay[iid]
            it = {"source_id": o["source_id"], "pdf_page": o["pdf_page"], "printed_page": o["printed_page"], "locator": o.get("locator") or iid,
                  "source_text": None, "gloss_en": o.get("gloss_en") or o.get("gloss"), "audit": []}
        if any(a.get("state") == "admitted_correction" for a in it.get("audit", [])) or dec.get("decision") == "approve_source_record":
            flags.append("needs_correction_verdict")  # Fact Audit calls for a correction: an ordinary approval is refused
        quote, checked_by, basis = it["source_text"], reviewer, "editorial scan check: " + (dec.get("reason") or "")[:120]
        if usable:  # the reader pass transcribed the passage from the scan; the OCR text stays in provenance (its hash)
            quote, checked_by, basis = tr["transcript"], reader, "scan transcript (" + tr["status"] + ")"
            entry["ocr_quote_sha256"] = digest(it["source_text"].encode("utf-8")) if it["source_text"] else None
            if tr["status"] == "partial":
                flags.append("transcript_partial")
        elif "Matches the scan" not in (dec.get("reason") or ""):  # "gloss and citation match" checks meaning, not the transcription
            flags.append("quote_needs_scan_transcript")
        if not entry["subject"]:
            flags.append("no_core_subject")
        pp = it.get("printed_page")
        claim = {"id": entry["claim_id"], "source_id": it["source_id"], "pdf_page": it["pdf_page"], "locator": (tr or {}).get("locator") if usable and (tr or {}).get("locator") else it["locator"],
                 "printed_page": int(pp) if isinstance(pp, str) and pp.isdigit() else pp, "quote": quote,
                 "statement": f"The textbook presents {label['en']} ({label.get('th') or 'no Thai label'}): {it.get('gloss_en') or ''}".strip(),
                 "subject": {"id": entry["subject"], "namespace": "core"} if entry["subject"] else None, "related": None}
        h = digest(encode(claim))
        out_claims.append(claim)
        if "quote_needs_scan_transcript" not in flags:
            verifications.append({"source_id": it["source_id"], "pdf_page": it["pdf_page"], "revision": None, "reviewer": checked_by,
                                  "status": "verified", "transcript": quote, "claim_id": claim["id"], "claim_sha256": h, "basis": basis,
                                  "fill_on_workspace": "revision from the atlas_ingest review queue"})
        entry.update(flags=flags, quote_sha256=digest(quote.encode("utf-8")), claim_sha256=h, quote_checked_by=checked_by if "quote_needs_scan_transcript" not in flags else None)
        manifest.append(entry)
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        enrich.dump(out / "claims.json", out_claims)
        enrich.dump(out / "verifications-draft.json", verifications)
    summary = {"claims_drafted": len(out_claims), "new_concepts": len(manifest),
               "flags": dict(sorted(Counter(f for m in manifest for f in m["flags"]).items())),
               "ready_for_verdict": sum(1 for m in manifest if m["claim_sha256"] and not set(m["flags"]) - {"needs_correction_verdict"}),
               "excerpt_verifications_drafted": len(verifications)}
    enrich.dump(args.manifest, {"schema": SCHEMA, "run": plan_["run"], "stage": "evidence-claims",
                                "decision": "owner 2026-12-10: generate claims from approved items; verdicts by the independent reviewer",
                                "editorial_reviewer": reviewer, "summary": summary, "claims": manifest,
                                "note": "Claim text stays on the workspace (claims.json). Subjects follow the C000072 precedent: the nearest Core concept above the new one."})
    print(json.dumps(summary, sort_keys=True))
    return 0

# ---------------------------------------------------------------- consolidated independent review packet

def packet(args):
    """One packet for the independent reviewer: the 54 draft claims with scan transcripts and scan images, the flagged
    ontology decisions, every new node and the relationship strength judgments, plus a decisions template.
    Two outputs: --out (workspace or private project files: carries source quotes and scan images) and --public-out
    (repository: ids, glosses, judgments and hashes only, no source text)."""
    plan_ = load(args.plan)
    run = ROOT / "03_Atlas_Core/enrichment" / plan_["run"]
    ctx, ledger, strengths, dr = context(run, Path(args.core), Path(args.website_data))
    manifest = {c["claim_id"]: c for c in load(args.claims_manifest)["claims"]}
    claims = {c["id"]: c for c in load(Path(args.claims_dir) / "claims.json")}
    notes = {t["claim_id"]: t for t in load(Path(args.claims_dir) / "transcripts.json")}
    scans = Path(args.scans)
    conf = {c["ref"]: c for c in ledger.get("confirmations", [])}
    nodes = {n["id"]: n for n in plan_["nodes"]}
    gloss = {}
    for cid, m in manifest.items():
        it = ctx.items.get(m["inventory_id"]) or {}
        gloss[cid] = it.get("gloss_en") or it.get("gloss") or ""
    review_nodes = [n for n in plan_["nodes"] if "self_review_only" in n["gates"]]
    review_edges = plan_["edges"]
    flagged = [x["id"] for x in plan_["nodes"] + plan_["edges"] if "flagged" in x["gates"]]
    template = {"schema": SCHEMA, "run": plan_["run"], "instructions": "Fill every null. Claims: verdict approved | corrected | rejected (corrected needs a finding and scientific_sources with url and locator; "
                "quote_matches_scan false sends the claim back). Cases, nodes and edges: decision confirm | change | reject (change or reject needs a rationale).",
                "reviewer": {"name": None, "independent": None, "date": None},
                "claims": [{"claim_id": c, "claim_sha256": manifest[c]["claim_sha256"], "quote_matches_scan": None, "verdict": None, "rationale": None,
                            "finding": None, "scientific_sources": []} for c in sorted(manifest)],
                "flagged_cases": [{"ref": r, "decision": None, "rationale": None} for r in sorted(flagged)],
                "nodes": [{"ref": n["id"], "decision": None, "rationale": None} for n in review_nodes if n["id"] not in flagged],
                "edges": [{"id": e["id"], "relevance_confirmed": None, "layout_strength": e["strength"], "strength_override": None, "decision": None, "rationale": None}
                          for e in review_edges]}
    counts = {"claims": len(template["claims"]), "flagged_cases": len(flagged), "nodes": len(template["nodes"]), "edges": len(template["edges"])}

    def head(private):
        L = [f"# Independent review packet: {plan_['run']}", "",
             "Everything here was accepted or drafted by Claude acting as lead, as provisional self-review. Production ingestion admits none of it until an independent reviewer (ChatGPT or the owner) decides it. "
             "Nothing was written to Core, no permanent ID was allocated (reserved numbers are shown for reference) and the snapshot was not activated.", "",
             f"Decisions to give: {counts['claims']} claims, {counts['flagged_cases']} flagged cases, {counts['nodes']} further nodes, {counts['edges']} relationship strength judgments. "
             "Answer in `review-decisions-template.json` (same ids); `ingest_plan.py check-review` verifies it is complete.", ""]
        if not private:
            L += ["**Public copy.** Source quotations and scan images are not in the repository. The full packet (`REVIEW_PACKET.md` with quotes, transcripts and scan images) is in the project files and on the workspace under `controller-runs/ingestion-claims-pilot/review-packet/`.", ""]
        return L

    def claims_section(private):
        L = ["## 1. Draft evidence claims (54)", "",
             "One textbook claim per new concept. Question for each: does the quotation match the scan, does the statement say what the textbook says, and what is the scientific verdict (approved, corrected or rejected)? "
             "A claim whose item has an admitted Fact Audit correction cannot be approved as is.", ""]
        for cid in sorted(manifest):
            m, c = manifest[cid], claims.get(cid)
            n = nodes.get(m["provisional_ref"], {})
            L += [f"### {cid}", "",
                  f"- Concept: {n.get('label', {}).get('en', m['provisional_ref'])} / {n.get('label', {}).get('th') or 'no Thai label'} ({m['provisional_ref']}, reserved {m['concept_reserved']}, type {n.get('type')})",
                  f"- Subject (nearest Core concept): {m['subject']}; claim sha256 `{m['claim_sha256'][:16]}`",
                  f"- Textbook gloss: {gloss[cid]}"]
            if c:
                L.append(f"- Source: {c['source_id']} PDF p.{c['pdf_page']}, printed p.{c.get('printed_page')}; locator {c['locator']}")
            flags = [f for f in m["flags"]]
            if flags:
                L.append(f"- Flags: {', '.join(flags)}")
            if m.get("editorial_decision") == "approve_source_record":
                L.append("- Editorial status: source record only; Fact Audit admitted a correction, so the verdict must be `corrected` with a finding.")
            note = (notes.get(cid) or {}).get("note")
            if private and c:
                page = f"{c['source_id'].replace('-V', '-')}-p{c['pdf_page']:04d}"
                L.append(f"- Scan: `evidence/{page}.jpg`")
                L.append(f"- Scan transcript (reader pass, provisional): {c['quote']}")
                if note:
                    L.append(f"- Reader note: {note}")
            elif note and "unclear" in note.lower():
                L.append("- Reader flagged an uncertain reading; see the full packet.")
            L.append("")
        return L

    def ontology_section():
        L = ["## 2. Flagged ontology decisions (8)", "", "The self-review left these open. For each: confirm, change or reject.", ""]
        for r in sorted(flagged):
            x = nodes.get(r) or next((e for e in plan_["edges"] if e["id"] == r), None)
            if "label" in (x or {}):
                what = f"{x['label']['en']} / {x['label'].get('th') or 'no Thai label'} ({x['kind']}, {x['type']})"
            else:
                what = f"{ctx.label(x['from'])} **{x['type']}** {ctx.label(x['to'])}, relevance {x.get('relevance')} -> strength {x.get('strength')}"
            L += [f"### {r}", "", f"- {what}", f"- Self-review concern: {(conf.get(r) or {}).get('rationale', '')}",
                  f"- Evidence items: {', '.join(i['item_id'] for i in (x.get('evidence') or []))}", ""]
        L += ["## 3. New nodes (type, bilingual label, placement)", "", "| Id | Reserved | Kind | Type | English | Thai | Navigation parent |", "|---|---|---|---|---|---|---|"]
        for n in review_nodes:
            L.append(f"| {n['id']} | {n['permanent_id_reserved']} | {n['kind']} | {n['type']} | {n['label']['en']} | {n['label'].get('th') or ''} | {n.get('nav_parent') or ''} |")
        return L + [""]

    def strengths_section():
        L = ["## 4. Relationship strength judgments (45)", "",
             "Rubric 1 (`00_Master/STRENGTH_RUBRIC.md`): relevance sets the layout strength (definitional 0.80, explanatory 0.65, stated in context 0.50, cross-passage 0.35); low evidence confidence caps at 0.35; exam importance is unassessed for all. "
             "Confirm each relevance judgment or override it.", "",
             "| Edge | From | Type | To | Relevance (reason) | Confidence | Strength | Flag |", "|---|---|---|---|---|---|---|---|"]
        for e in review_edges:
            a = strengths[e["id"]]
            L.append(f"| {e['id']} | {ctx.label(e['from'])} | {e['type']} | {ctx.label(e['to'])} | {a['relevance']['name']}: {a['relevance']['reason']} | "
                     f"{a['evidence_confidence']['level']} | {a['layout_strength']} | {'FLAGGED' if e['id'] in flagged else ''} |")
        return L + [""]

    private_dir, public_dir = Path(args.out), Path(args.public_out)
    for private, d in ((True, private_dir), (False, public_dir)):
        d.mkdir(parents=True, exist_ok=True)
        body = head(private) + claims_section(private) + ontology_section() + strengths_section()
        enrich.write(d / ("REVIEW_PACKET.md" if private else "INDEPENDENT_REVIEW_PACKET.md"), "\n".join(body) + "\n")
        enrich.dump(d / "review-decisions-template.json", template)
    ev = private_dir / "evidence"
    ev.mkdir(exist_ok=True)
    pages = sorted({f"{c['source_id'].replace('-V', '-')}-p{c['pdf_page']:04d}" for c in claims.values()})
    pages += [x for x in ("HUM-03-p0012", "HUM-03-p0062") if x not in pages]
    missing = []
    for pg in pages:
        src = scans / f"{pg}.jpg"
        if src.exists():
            (ev / src.name).write_bytes(src.read_bytes())
        else:
            missing.append(pg)
    print(json.dumps({**counts, "scan_pages": len(pages) - len(missing), "missing_scans": missing}, sort_keys=True))
    return 1 if missing else 0


def check_review(args):
    """Deterministic completeness check of a filled review-decisions file against the template."""
    t, d = load(args.template), load(args.decisions)
    problems = []
    if not (d.get("reviewer") or {}).get("name"):
        problems.append("reviewer name missing")
    elif (d.get("reviewer") or {}).get("independent") is not True and not args.secondary:
        problems.append("reviewer not independent (use --secondary to check a Claude secondary review for completeness only)")
    for key, idk, fields in (("claims", "claim_id", ("quote_matches_scan", "verdict")), ("flagged_cases", "ref", ("decision",)),
                             ("nodes", "ref", ("decision",)), ("edges", "id", ("relevance_confirmed", "decision"))):
        have = {r[idk]: r for r in d.get(key, [])}
        for r in t[key]:
            x = have.get(r[idk])
            if not x:
                problems.append(f"{key}: missing {r[idk]}")
                continue
            if any(x.get(f) is None for f in fields):
                problems.append(f"{key}: {r[idk]} incomplete")
            if key == "claims" and x.get("claim_sha256") != r["claim_sha256"]:
                problems.append(f"claims: {r[idk]} hash differs from the template")
            if key == "claims" and x.get("verdict") == "corrected" and not (x.get("finding") and x.get("scientific_sources")):
                problems.append(f"claims: {r[idk]} corrected without finding and sources")
            if key != "claims" and x.get("decision") in ("change", "reject") and not x.get("rationale"):
                problems.append(f"{key}: {r[idk]} needs a rationale")
    print("\n".join(problems) or "review complete")
    return 1 if problems else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "preview"):
        s = sub.add_parser(name)
        s.add_argument("--run", required=True)
        s.add_argument("--core", default=str(ROOT / "03_Atlas_Core/data"))
        s.add_argument("--website-data", default=str(ROOT / "04_Website/src/data"))
    sub.choices["plan"].add_argument("--out-dir")
    sub.choices["plan"].add_argument("--candidate-core", help="also write the preview-mode candidate Core here (not an ingestion input)")
    sub.choices["plan"].add_argument("--candidate-core-secondary", help="also write the secondary-review candidate Core here (not an ingestion input)")
    sub.choices["plan"].add_argument("--after-reservations", nargs="*", default=[], help="other runs' id-reservations.json files: new numbers start above their maximum, so scopes never share a reserved ID")
    sub.choices["preview"].add_argument("--staged", default=str(ROOT / "04_Website/world/data/staged"))
    sub.choices["preview"].add_argument("--out", required=True)
    sub.choices["preview"].add_argument("--mode", choices=("self_review", "secondary"), default="self_review", help="secondary overlays only what the Claude secondary review admitted")
    b = sub.add_parser("backlog")
    b.add_argument("--staged", default=str(ROOT / "04_Website/world/data/staged/staged.json"))
    b.add_argument("--core", default=str(ROOT / "03_Atlas_Core/data"))
    b.add_argument("--out", required=True)
    c = sub.add_parser("claims")
    c.add_argument("--plan", required=True)
    c.add_argument("--editorial", required=True, help="workspace editorial-decisions-HUM-02 directory")
    c.add_argument("--core", default=str(ROOT / "03_Atlas_Core/data"))
    c.add_argument("--website-data", default=str(ROOT / "04_Website/src/data"))
    c.add_argument("--out", help="workspace-only directory for claims.json and verifications-draft.json")
    c.add_argument("--manifest", required=True, help="committable ids-and-hashes manifest")
    c.add_argument("--transcripts", help="workspace-only scan transcripts from a reader pass (claim_id, status, transcript, supports_gloss)")
    c.add_argument("--transcript-reviewer", default="Claude Sonnet reader pass 2026-12-10 (provisional self-review, not independent)")
    k = sub.add_parser("packet")
    k.add_argument("--plan", required=True)
    k.add_argument("--claims-manifest", required=True)
    k.add_argument("--claims-dir", required=True, help="workspace directory with claims.json and transcripts.json")
    k.add_argument("--scans", required=True, help="directory of <page id>.jpg scan images")
    k.add_argument("--out", required=True, help="private packet directory (quotes and scans)")
    k.add_argument("--public-out", required=True, help="repository directory (no source text)")
    k.add_argument("--core", default=str(ROOT / "03_Atlas_Core/data"))
    k.add_argument("--website-data", default=str(ROOT / "04_Website/src/data"))
    r = sub.add_parser("check-review")
    r.add_argument("--template", required=True)
    r.add_argument("--decisions", required=True)
    r.add_argument("--secondary", action="store_true", help="accept a Claude secondary review (reviewer.independent false); completeness check only")
    a = ap.parse_args(argv)
    return {"plan": plan, "preview": preview, "backlog": backlog, "claims": claims, "packet": packet, "check-review": check_review}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
