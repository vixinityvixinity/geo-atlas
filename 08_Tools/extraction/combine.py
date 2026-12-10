"""Combine the Claude-secondary-reviewed scopes into one candidate on top of production Core.

No model calls. Not an ingestion input: nothing is written to Core and every ID stays reserved, not allocated.
Cross-scope links that waited only for another scope's endpoint are admitted when that endpoint is admitted here;
links a reviewer doubted stay quarantined.

    python 08_Tools/extraction/combine.py [--out DIR] [--candidate-core DIR]
"""
import argparse
import json
from pathlib import Path

import enrich
import ingest_plan as ip

SCOPES = ["pilot-development-settlement"] + ["backlog-" + s for s in
          ("political", "population", "other", "economic", "agriculture", "tourism", "culture")]  # reservation order
CORE, ING = ip.ROOT / "03_Atlas_Core/data", ip.ROOT / "03_Atlas_Core/ingestion"
# A duplicate that the economic review approved but held so that it is admitted once, under the earlier reservation.
ADMIT_ONCE = {"TGP-c15fe3fbda": ("backlog-economic", "backlog-other")}  # Fishing: content scope, ID scope
# Relabels that a secondary review states explicitly.
RELABEL = {"TGP-89b53916c4": {"en": "nomadic herding", "aliases": ["pastoral nomadism", "primitive herding"]}}
# Passages that must not be used as evidence (CHECKPOINT.md, "Flagged passages").
FLAGGED = {
    "HUM-02-p0044-x002": "Oceania grouped with less-developed regions; machinery ranking conflicts with fig. 3.7",
    "HUM-02-p0008-x006": "jali screens attributed to a Hindu rule; normally described as Indo-Islamic",
    "HUM-01-p0082-x005": "animism passage continues on p83, which was not scan-checked",
    "HUM-01-p0082-x006": "animism passage continues on p83, which was not scan-checked",
    "HUM-03-p0068-x004": "fig. 6.6 caption says 2019; the data are 2018",
    "HUM-02-p0063-x006": "numeric fragment contradicted by the same page's map",
    "HUM-04-p0002-x005": "false figure: 2 C warming per decade",
}
TABLES = ("categories", "concepts", "relationships", "navigation", "memberships", "spatial_memberships")


def load_scope(name):
    run = ip.ROOT / "03_Atlas_Core/enrichment" / name
    ctx, ledger, strengths, dr = ip.context(run, CORE, ip.ROOT / "04_Website/src/data")
    claims = ip.load(ING / name / "claims-manifest.json")["claims"]
    sec = ip.load(ING / name / "secondary-review.json")
    gn, ge = ip.gates(ctx, ledger, strengths, dr, {c["provisional_ref"] for c in claims if c.get("claim_sha256")})
    dr_s, an, ae, sn, se, why = ip.secondary_admit(ctx, dr, gn, ge, sec, claims)
    return {"ctx": ctx, "strengths": strengths, "dr": dr_s, "an": an, "ae": ae, "sn": sn, "se": se, "why": why,
            "claims": claims, "sec": sec, "res": ip.load(ING / name / "id-reservations.json")}


def combine():
    core = ip.validate_load(CORE)
    s = {n: load_scope(n) for n in SCOPES}
    gmap, owner = {}, {}  # provisional node id -> reserved G number, owning scope
    for name in SCOPES:
        for nid in sorted(s[name]["an"]):
            if nid not in gmap:
                gmap[nid], owner[nid] = s[name]["res"]["concepts"][nid], name
    for nid, (content, idscope) in ADMIT_ONCE.items():
        x = s[content]
        verdicts = {c["claim_id"]: c["verdict"] for c in x["sec"]["claims"]}
        mine = [m["claim_id"] for m in x["claims"] if m["provisional_ref"] == nid]
        if nid in gmap or not mine or any(verdicts.get(c) not in ("approved", "corrected") for c in mine):
            raise SystemExit("admit-once precondition failed: " + nid)
        gmap[nid], owner[nid] = s[idscope]["res"]["concepts"][nid], content
        x["an"].add(nid)
        x["sn"][nid] = ["secondary_review_only"]

    edges, edge_owner, cross = {}, {}, []  # provisional edge id -> scope
    for name in SCOPES:
        x = s[name]
        for e in x["dr"]["edges"]:
            own = e["id"] in x["ae"]
            waiting = x["why"].get(e["id"]) == ["an endpoint is not admitted"] and all(n in gmap or n.startswith("G") for n in (e["from"], e["to"]))
            if (own or waiting) and e["id"] not in edge_owner:
                edge_owner[e["id"]] = name
                edges.setdefault(name, set()).add(e["id"])
                if not own:
                    cross.append(e["id"])
                    x["se"][e["id"]] = ["secondary_review_only"]

    out = json.loads(json.dumps(core))
    flagged_loc = {}
    for x in s.values():
        for iid in FLAGGED:
            it = x["ctx"].items.get(iid)
            if it:
                flagged_loc[(it["source_id"], it.get("locator") or iid)] = iid
    stripped, triples = [], {}
    for name in SCOPES:
        x = s[name]
        an = {n for n in x["an"] if owner[n] == name}
        res = {"concepts": {**x["res"]["concepts"], **gmap}, "relationships": x["res"]["relationships"]}
        cl = {c["claim_id"]: c for c in x["sec"]["claims"]}
        sec_claims = {}
        for m in x["claims"]:
            if m["claim_id"] in cl:
                sec_claims.setdefault(m["provisional_ref"], []).append(cl[m["claim_id"]])
        cc = ip.candidate_core(x["ctx"], core, x["dr"], res, an, edges.get(name, set()), x["sn"], x["se"], x["strengths"], sec_claims)
        for table in TABLES:
            before = {json.dumps(r, sort_keys=True) for r in core[table]}
            for r in cc[table]:
                if json.dumps(r, sort_keys=True) in before:
                    continue
                if table == "categories" and any(c["id"] == r["id"] for c in out[table]):
                    out[table] = [r if c["id"] == r["id"] else c for c in out[table]]  # pilot adds a parent to a Core category
                    continue
                if table == "concepts":
                    fix = [{"claim_id": c["claim_id"], "finding": c["finding"], "scientific_sources": c["scientific_sources"]}
                           for c in sec_claims.get(r["provisional_id"], []) if c["verdict"] == "corrected"]
                    if fix:
                        r["corrections"] = fix  # the corrected wording replaces the textbook gloss at ingestion
                    new = RELABEL.get(r["provisional_id"])
                    if new:
                        r["aliases"] = sorted((set(r["aliases"]) | set(new["aliases"]) | {r["label"]["en"]}) - {new["en"]})
                        r["label"] = dict(r["label"], en=new["en"])
                if table in ("concepts", "relationships"):
                    keep = []
                    for ev in r.get("evidence", []):
                        iid = flagged_loc.get((ev["source_id"], ev["locator"]))
                        if iid:
                            stripped.append({"record": r["id"], "item": iid})
                        else:
                            keep.append(ev)
                    r["evidence"] = keep
                if table == "relationships":
                    key = (r["from"], r["to"], r["type"])
                    if key in triples:
                        raise SystemExit(f"duplicate link {key}: {triples[key]} and {r['id']}")
                    triples[key] = r["id"]
                if r not in out[table]:
                    out[table].append(r)

    for table in ("concepts", "relationships"):
        ids = [r["id"] for r in out[table]]
        if len(ids) != len(set(ids)):
            raise SystemExit("ID collision in " + table)
    have = {c["id"] for c in out["concepts"]}
    dangling = [r["id"] for r in out["relationships"] if r["from"] not in have or r["to"] not in have]
    dangling += [f"{n['parent']}>{n['child']}" for n in out["navigation"] if n["parent"] not in have or n["child"] not in have]
    if dangling:
        raise SystemExit("dangling references: " + ", ".join(dangling))

    names = {}
    for c in out["concepts"]:
        for lab in [c["label"].get("en"), c["label"].get("th")] + c.get("aliases", []):
            if lab:
                names.setdefault(" ".join(lab.lower().split()), set()).add(c["id"])
    collisions = {k: sorted(v) for k, v in sorted(names.items()) if len(v) > 1}
    legacy = ip.load(CORE / "id_aliases.json")
    rows = legacy.get("aliases", legacy) if isinstance(legacy, dict) else legacy

    # quarantine: what no scope admitted
    held = {}
    for name in SCOPES:
        x = s[name]
        ends = {e["id"]: e for e in x["dr"]["edges"]}
        label = {n["id"]: n["label"]["en"] for n in x["dr"]["nodes"]}
        for rid, reasons in x["why"].items():
            if rid in gmap or rid in edge_owner:
                continue
            e = ends.get(rid)
            row = held.setdefault(rid, {"id": rid, "kind": "link" if e else "concept", "scopes": [], "reasons": []})
            row["scopes"].append(name)
            row["reasons"] += [r for r in reasons if r not in row["reasons"]]
            if e:
                row["link"] = f"{label.get(e['from'], e['from'])} {e['type']} {label.get(e['to'], e['to'])}"
            else:
                row["label"] = label.get(rid, rid)

    core_c, core_r = {c["id"] for c in core["concepts"]}, {r["id"] for r in core["relationships"]}
    delta = {"schema": ip.SCHEMA, "run": "combined", "status": "candidate_not_ingested", "independent_review": False,
             **{t: [r for r in out[t] if r not in core[t]] for t in TABLES}}
    mapping = {"schema": ip.SCHEMA, "status": "reserved_not_allocated",
               "concepts": [{"provisional": n, "permanent": g, "scope": owner[n]} for n, g in sorted(gmap.items(), key=lambda p: p[1])],
               "relationships": [{"provisional": r["provisional_id"], "permanent": r["id"], "scope": edge_owner[r["provisional_id"]]}
                                 for r in sorted(out["relationships"], key=lambda r: r["id"]) if r["id"] not in core_r]}
    report = {"counts": {"core_concepts": len(core_c), "core_relationships": len(core_r),
                         "added_concepts": len(out["concepts"]) - len(core_c), "added_relationships": len(out["relationships"]) - len(core_r),
                         "concepts": len(out["concepts"]), "relationships": len(out["relationships"]),
                         "cross_scope_links": len(cross), "corrected_concepts": sum(1 for c in delta["concepts"] if c.get("corrections")),
                         "held_concepts": sum(1 for h in held.values() if h["kind"] == "concept"),
                         "held_links": sum(1 for h in held.values() if h["kind"] == "link")},
              "validation": ip.validate(out), "cross_scope_links": sorted(cross), "stripped_evidence": stripped,
              "label_collisions": collisions, "held": sorted(held.values(), key=lambda h: (h["kind"], h["id"])),
              "legacy_agriculture_alias": [r for r in (rows if isinstance(rows, list) else [rows]) if "agriculture" in json.dumps(r).lower()][:5]}
    return core, out, delta, mapping, report


def review_md(report, out):
    label = {c["id"]: c["label"]["en"] for c in out["concepts"]}
    c = report["counts"]
    md = ["# Combined candidate: items for independent review", "",
          "Every acceptance so far is Claude review, not independent. Nothing is merged or ingested; all IDs are reserved only.", "",
          f"Combined: {c['concepts']} concepts and {c['relationships']} links ({c['added_concepts']} and {c['added_relationships']} new over production Core).", "",
          "## Flagged passages (not used as evidence)", ""]
    md += [f"- `{k}`: {v}" for k, v in sorted(FLAGGED.items())]
    md += ["", f"## Quarantined links ({c['held_links']})", ""]
    md += [f"- `{h['id']}` {h['link']} ({', '.join(h['scopes'])}): {' / '.join(h['reasons'])}" for h in report["held"] if h["kind"] == "link"]
    md += ["", f"## Quarantined concepts ({c['held_concepts']})", "",
           "A concept held in one scope as a duplicate of an admitted one is not listed.", ""]
    md += [f"- `{h['id']}` {h['label']} ({', '.join(h['scopes'])}): {' / '.join(h['reasons'])}" for h in report["held"] if h["kind"] == "concept"]
    md += ["", "## Shared labels or aliases (check for duplicates)", ""]
    md += [f"- \"{k}\": " + ", ".join(f"{i} {label[i]}" for i in v) for k, v in report["label_collisions"].items()] or ["- none"]
    md += ["", "## Open decisions", "",
           "- Node type for religions, activities and practices (currently `concept` or `phenomenon`), and the ontology placements.",
           "- Owner of Zionism / Jewish dispersal.",
           "- Retargets proposed but not applied: migration to urban growth; two herding links to subsistence livestock raising.",
           "- Relabel proposed but not applied: the sport event node (an urban development strategy).",
           "- Corrected wording is attached to each affected concept as `corrections`; the claim text itself stays on the workspace.", ""]
    return "\n".join(md)


def preview(report, delta, mapping, staged, out):
    """Atlas World staged layer with every scope's secondary overlay, plus the cross-scope links and relabels."""
    src, out = Path(staged), Path(out)
    for name in SCOPES:
        ip.preview(argparse.Namespace(run=str(ip.ROOT / "03_Atlas_Core/enrichment" / name), core=str(CORE), mode="secondary",
                                      website_data=str(ip.ROOT / "04_Website/src/data"), staged=str(src), out=str(out)))
        src = out
    data = ip.load(out / "staged.json")
    nodes = {c["id"]: c for c in data["concepts"]}
    for c in delta["concepts"]:
        n = nodes.get(c["provisional_id"])
        if n:
            n.update(label=c["label"], status="enrichment_provisional")
            n.setdefault("enrichment", {"run": "combined", "kind": c["node_kind"], "gates": c["ingestion_gates"], "review": "claude_secondary",
                                        "evidence": {"tier": "textbook", "items": [], "citations": []}})
    reserved = {c["permanent"]: c["provisional"] for c in mapping["concepts"]}
    have = {r["id"] for r in data["relationships"]}
    for r in delta["relationships"]:
        if r["provisional_id"] in report["cross_scope_links"] and r["provisional_id"] not in have:
            data["relationships"].append({"id": r["provisional_id"], "from": reserved.get(r["from"], r["from"]), "to": reserved.get(r["to"], r["to"]),
                                          "type": r["type"], "strength": r["strength"], "basis": r["tier"], "evidence": [], "qualifier": r["qualifier"],
                                          "review": "accepted_provisional", "scientific_status": "pending", "visibility": "provisional", "rationale": None})
    enrich.dump(out / "staged.json", data)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ING / "combined"))
    ap.add_argument("--candidate-core")
    ap.add_argument("--preview", help="write the combined Atlas World staged layer here")
    args = ap.parse_args(argv)
    core, out, delta, mapping, report = combine()
    dest = Path(args.out)
    dest.mkdir(parents=True, exist_ok=True)
    enrich.dump(dest / "candidate-delta.json", delta)
    enrich.dump(dest / "id-mapping.json", mapping)
    enrich.dump(dest / "report.json", report)
    enrich.write(dest / "REVIEW_ITEMS.md", review_md(report, out))
    if args.candidate_core:
        ip.write_core(Path(args.candidate_core), out, CORE)
    if args.preview:
        preview(report, delta, mapping, ip.ROOT / "04_Website/world/data/staged", args.preview)
    print(json.dumps({"counts": report["counts"], "validation": report["validation"], "stripped": report["stripped_evidence"],
                      "collisions": len(report["label_collisions"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
