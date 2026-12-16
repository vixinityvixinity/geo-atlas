"""Ingest the fill candidates (gapfill-01, core-concepts-01, full-concepts-01) into Core as provisional.

Deterministic, no network, no model calls. Reads the same projection as fill_preview.py (identity audit,
claim verdicts, fixes, reviewed taxonomy) and writes 03_Atlas_Core/data in place.

  python -B -X utf8 08_Tools/extraction/ingest_fill.py            # dry run: print the summary, write nothing
  python -B -X utf8 08_Tools/extraction/ingest_fill.py --apply    # write Core and 03_Atlas_Core/ingestion/fill-ingest/

Every new concept, finding and relationship carries review_level "single-model" and provisional true.
Web-sourced statements go to scientific_findings.json (claims.json stays textbook-only). Quotes are not
copied into Core: each finding keeps the URL and the SHA-256 of the checked quote.
Refuses to run twice. Rollback: git revert the ingestion commit.
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fill_preview as fp  # noqa: E402
sys.path.insert(0, str(fp.ROOT / "08_Tools/verification"))
from tgeo_tools.core_checks import normalize_label  # noqa: E402

ROOT, ATLAS, tax = fp.ROOT, fp.ATLAS, fp.tax
DATA = ATLAS / "data"
OUT = ATLAS / "ingestion" / "fill-ingest"
LEVEL = "single-model"
RECORD_ORIGIN = "fill_provisional_01"
FULL = ATLAS / "proposals" / "full-concepts-01"
FAMILY = {"gapfill-01": "PR 78 producer check (Haiku and Sonnet), not independent",
          "core-concepts-01": "PR 82 producer check (Haiku and Sonnet), not independent"}
REVIEWED = "PR 86 excerpt review (claude-sonnet-5-5), not independent; sample error 4.5% (95% CI 2.4-8.3%)"
sha = lambda text: hashlib.sha256(text.encode("utf8")).hexdigest()  # noqa: E731


def next_numbers(core):
    first = lambda ids, p: max([int(i[len(p):]) for i in ids if re.fullmatch(p + r"\d{6}", i)] + [0]) + 1  # noqa: E731
    reserved = [0]
    for path in (ATLAS / "ingestion").glob("*/id-reservations.json"):
        reserved += [int(v[1:]) for v in tax.load(path).get("concepts", {}).values()]
    return (max(first([c["id"] for c in core["concepts"]], "G"), max(reserved) + 1),
            first([r["id"] for r in core["relationships"]], "R"))


def build(S):
    """Pure. Return (new core, id mapping, report counters)."""
    core = json.loads(json.dumps(S["core"]))
    core.pop("manifest", None)
    existing, new, targets, parents = S["existing"], S["new"], S["targets"], S["parents"]
    if any(c.get("record_origin") == RECORD_ORIGIN for c in core["concepts"]):
        raise SystemExit("fill concepts are already in Core")
    g, r = next_numbers(core)
    ids = {}
    for ref in new:  # candidate order: gapfill, core-concepts, batches 01-07, file order within each
        ids[ref] = f"G{g:06d}"
        g += 1
    gid = lambda x: x if x in existing else ids[targets.get(x, x)]  # noqa: E731
    byid = {c["id"]: c for c in core["concepts"]}
    cand = S["candidates"]

    # concepts
    merged_names = {}
    for ref, t in targets.items():
        if t and t != ref and cand.get(ref):
            merged_names.setdefault(gid(t) if (t in existing or t in ids) else None, []).append(cand[ref])
    for ref, c in new.items():
        label = dict(en=c["label"]["en"], th=c["label"].get("th") or None)
        rec = {"id": ids[ref], "label": label, "type": c["type"], "aliases": list(c.get("aliases", [])),
               "origin": "supplemental", "label_status": "model_proposed",
               "evidence": [], "findings": [],
               "review": {"transcription": "not_applicable_external_source", "scientific": "claude_single_model",
                          "independent": False},
               "review_level": LEVEL, "provisional": True, "record_origin": RECORD_ORIGIN,
               "provisional_id": ref, "source_batch": c["batch"]}
        if label["th"]:
            rec["label_th_status"] = "unverified"
        core["concepts"].append(rec)
        byid[rec["id"]] = rec
    for target, rows in merged_names.items():
        rec = byid.get(target)
        if not rec:
            continue
        have = {fp.norm(x) for x in [rec["label"]["en"], rec["label"].get("th"), *map(str, rec["aliases"])]}
        for c in rows:
            for name in (c["label"]["en"], c["label"].get("th")):
                if name and fp.norm(name) not in have:
                    rec["aliases"].append(name)
                    have.add(fp.norm(name))

    # A machine-proposed Thai name that another concept already uses is withheld, not guessed again.
    owners = {}
    for c in core["concepts"]:
        for name in (c["label"]["en"], c["label"].get("th"), *[a for a in c["aliases"] if isinstance(a, str)]):
            if name:
                owners.setdefault(normalize_label(name), set()).add(c["id"])
    withheld = []
    for ref in new:
        rec = byid[ids[ref]]
        th = rec["label"]["th"]
        if th and len(owners.get(normalize_label(th), ())) > 1:
            rec["label"]["th"] = None
            rec["label_th_status"] = "withheld_duplicate_name"
            withheld.append(rec["id"])

    # findings (web-sourced statements)
    findings, per_family = [], Counter()
    for batch, d in S["batches"].items():
        for c in d["claims"]:
            ref = c["provisional_id"]
            if ref not in S["claims"]:
                continue
            subject = gid(S["claims"][ref])
            reviewed = batch.startswith("batch-")
            sources = []
            for e in c["evidence"]:
                s = d["sources"][e["source_id"]]
                sources.append({"url": e["url"], "title": (s.get("citation") or s["url"])[:300], "kind": s["kind"],
                                "locator": e.get("part") or "excerpt", "quote_sha256": sha(e["quote"]),
                                "check": "quote verbatim in source text (producer script)"})
            fid = "FND-" + ref
            rec = {"id": fid, "provisional_id": ref, "subject": subject, "related": None, "statement": c["statement"],
                   "evidence": [], "scientific_sources": sources, "review_level": LEVEL, "provisional": True,
                   "record_origin": RECORD_ORIGIN, "source_batch": batch,
                   "scientific_review": {"reviewer": REVIEWED if reviewed else FAMILY[batch], "scope": "excerpt_support",
                                         "verdict": c.get("review_verdict", "producer_checked"),
                                         "independent": False}}
            if c.get("original_statement"):
                rec["original_statement"] = c["original_statement"]
            findings.append(rec)
            byid[subject].setdefault("findings", []).append(fid)
            per_family[("PR 86 reviewed" if reviewed else batch)] += 1
    core["scientific_findings"].extend(findings)
    for rec in byid.values():
        if rec.get("record_origin") == RECORD_ORIGIN and "TGN" in rec.get("provisional_id", "") and not rec["findings"]:
            raise SystemExit(f"{rec['id']} has no admitted finding")

    # relationships
    rels, held_links = [], []
    semantics = tax.load(DATA / "vocabulary.json").get("relationship_semantics", {})
    types = {c["id"]: c["type"] for c in core["concepts"]}
    seen = {(x["from"], x["to"], x["type"]) for x in core["relationships"]}
    vocab = tax.load(DATA / "vocabulary.json")
    symmetric = {t for t, v in vocab["relationship_types"].items() if isinstance(v, str) and v.lower().startswith("symmetric")}
    symmetric |= {t for t, v in semantics.items() if v.get("symmetric")}
    for batch, d in S["batches"].items():
        for rel in d["relationships"]:
            ref = rel["provisional_id"]
            if ref not in S["links"]:
                continue
            a, b, kind = S["links"][ref]
            spec = semantics.get(kind)
            ta, tb = types[gid(a)], types[gid(b)]
            why = None
            if spec:
                ok = ta in spec["domain"] and tb in spec["range"] or (
                    spec.get("symmetric") and tb in spec["domain"] and ta in spec["range"])
                why = ("relationship-domain-range" if not ok else
                       "relationship-evidence-required" if spec.get("requires_evidence") else None)
            if not why and ((gid(a), gid(b), kind) in seen or (kind in symmetric and (gid(b), gid(a), kind) in seen)):
                why = "duplicate-relationship"
            if why:
                held_links.append({"ref": ref, "from": gid(a), "to": gid(b), "type": kind, "reason": why})
                continue
            seen.add((gid(a), gid(b), kind))
            rec = {"id": f"R{r:06d}", "provisional_id": ref, "from": gid(a), "to": gid(b), "type": kind, "evidence": [],
                   "origin": "supplemental", "scientific_status": "pending", "strength": None,
                   "visibility": "provisional", "justification": rel.get("reading", ""),
                   "external_evidence": [{"url": e["url"], "quote_sha256": sha(e["quote"]),
                                          "kind": d["sources"][e["source_id"]]["kind"]} for e in rel["evidence"]],
                   "review_level": LEVEL, "provisional": True, "record_origin": RECORD_ORIGIN, "source_batch": batch}
            r += 1
            rels.append(rec)
    core["relationships"].extend(rels)

    # taxonomy: navigation, headings, memberships, spatial placement
    def home(x):
        while x.startswith("NAV-"):
            x = parents[x]
        return x
    final = lambda x: gid(x) if not x.startswith("NAV-") else x  # noqa: E731
    pm = {final(k): final(v) for k, v in parents.items() if k in existing or k in ids or k.startswith("NAV-")
          or k in targets}
    pm = {k: v for k, v in pm.items() if k not in tax.BRANCH_ROOTS}
    # a candidate merged into another candidate is not a node: parents only has targets already
    old_nav = {n["child"]: n for n in core["navigation"]}
    nav, moved = [], []
    for child in sorted(pm, key=lambda x: (x.startswith("NAV-"), x)):
        if child.startswith("NAV-"):
            continue
        parent = home(pm[child]) if pm[child].startswith("NAV-") else pm[child]
        # resolve through pm for headings
        h = pm[child]
        while h.startswith("NAV-"):
            h = pm[h]
        old = old_nav.get(child)
        if old and old["parent"] == h:
            nav.append(old)
        else:
            nav.append({"parent": h, "child": child, "origin": "fill_ingestion" if child not in existing
                        else "fill_ingestion_reparent"})
            if child in existing:
                moved.append({"concept": child, "from": old["parent"] if old else None, "to": h})
    core["navigation"] = nav
    old_h = {h["id"]: h for h in core["headings"]}
    members = {}
    for child, p in pm.items():
        if p.startswith("NAV-") and not child.startswith("NAV-"):
            members.setdefault(p, []).append(child)
    kids = Counter(p for c, p in pm.items() if p.startswith("NAV-"))
    headings, dropped = [], []
    for hid in sorted(k for k in pm if k.startswith("NAV-")):
        node = S["nodes"][hid]
        if hid in old_h:
            rec = dict(old_h[hid])
        else:
            rec = {"id": hid, "label": {"en": node["label"]["en"], "th": node["label"].get("th")},
                   "origin": "fill_ingestion", "status": "provisional",
                   "label_th_status": "unverified" if node["label"].get("th") else "missing"}
        rec["parent"] = pm[hid]
        rec["members"] = sorted(members.get(hid, []), key=lambda x: (x.split("G")[-1] if x.startswith("G") else x))
        if kids[hid] < 2:
            dropped.append(hid)
            continue
        headings.append(rec)
    if dropped:
        raise SystemExit(f"headings with fewer than two children: {dropped}")
    core["headings"] = headings
    # a heading's parent in Core is its nearest concept or another heading id (see headings.json)

    primary = {m["concept_id"]: m["category_id"] for m in core["memberships"] if m["role"] == "primary"}
    clusters = {x["concept_id"]: x["cluster_id"] for x in core["spatial_memberships"]}
    byparent = {n["child"]: n["parent"] for n in nav}
    def anchor(c, table):
        x = c
        while x not in table:
            x = byparent[x]
        return table[x]
    for ref in new:
        c = ids[ref]
        cat = anchor(c, primary)
        core["memberships"].append({"concept_id": c, "category_id": cat, "role": "primary", "origin": "fill_ingestion"})
        primary[c] = cat
        core["spatial_memberships"].append({"concept_id": c, "cluster_id": anchor(byparent[c], clusters),
                                            "placement": "provisional"})
        clusters[c] = core["spatial_memberships"][-1]["cluster_id"]
    mapping = {"concepts": {ref: ids[ref] for ref in new},
               "relationships": {x["provisional_id"]: x["id"] for x in rels},
               "findings": {x["provisional_id"]: x["id"] for x in findings},
               "held_links": held_links, "withheld_thai_names": withheld,
               "merged_into": {ref: gid(t) for ref, t in targets.items() if t and t != ref and ref in cand},
               "held_candidates": sorted(ref for ref, t in targets.items() if t is None)}
    stats = {"concepts": len(new), "findings": len(findings), "relationships": len(rels),
             "findings_by_origin": dict(per_family), "withheld_thai_names": len(withheld), "held_links": dict(Counter(x["reason"] for x in held_links)), "headings_total": len(headings),
             "headings_new": sum(h["id"] not in old_h for h in headings),
             "headings_removed": sorted(set(old_h) - {h["id"] for h in headings}),
             "existing_reparented": len(moved), "first_id": ids[next(iter(ids))], "last_id": ids[list(ids)[-1]]}
    return core, mapping, stats, moved


def write(core, mapping, stats, moved):
    manifest = tax.load(DATA / "manifest.json")
    for key, name in manifest["files"].items():
        (DATA / name).write_text(json.dumps(core[key], ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "id-reservations.json").write_text(json.dumps({"concepts": mapping["concepts"]}, indent=1) + "\n")
    (OUT / "id-mapping.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    (OUT / "reparented.json").write_text(json.dumps(moved, indent=1) + "\n")
    (OUT / "summary.json").write_text(json.dumps(stats, indent=1) + "\n")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--apply", action="store_true")
    cli.add_argument("--full", type=Path, default=FULL)
    args = cli.parse_args(argv)
    S = fp.project(args.full)
    core, mapping, stats, moved = build(S)
    print(json.dumps(stats, indent=1))
    if args.apply:
        write(core, mapping, stats, moved)
        print("written")


if __name__ == "__main__":
    main()
