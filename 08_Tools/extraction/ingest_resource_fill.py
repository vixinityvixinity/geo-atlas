"""Ingest resource-fill-01 (the owner-approved resource gaps) into Core as provisional, with the free fixes.

Deterministic, no network, no model calls.

  python -B -X utf8 08_Tools/extraction/ingest_resource_fill.py            # dry run: print the summary, write nothing
  python -B -X utf8 08_Tools/extraction/ingest_resource_fill.py --apply    # write Core and ingestion/resource-fill-ingest/

Concepts, findings, descriptions and taxonomy follow ingest_label_fill.py. Also applies the study-flag fixes that
need no model: aliases on existing concepts, reversed links, and missing links between existing concepts.
Refuses to run twice. Rollback: git revert the ingestion commit.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "resourcefill"))
import ingest_label_fill as lf  # noqa: E402
import resourcefill as rf  # noqa: E402

lf.CAND = lf.ATLAS / "proposals/resource-fill-01/candidate.json"
lf.OUT = lf.ATLAS / "ingestion" / "resource-fill-ingest"
lf.ORIGIN = ORIGIN = "resource_fill_01"
lf.BATCH = "resource-fill-01"
lf.TAX_ORIGIN = "resource_fill_ingestion"
lf.REVIEWER = "resource-fill producer check (Haiku on every claim and link, Sonnet on disputes), not independent"
lf.DROP = {"Green mining": "its claims are about mining and biodiversity, not green mining; no article of its own"}
lf.MERGE, lf.RENAME = {}, {}
# Verified links left out on review: wrong direction, too weak or a poor example.
SKIP_LINKS = {"Environmental policy --exemplifies", "Pleochroism --depends_on", "Oxide mineral --contrasts_with",
              "--exemplified_by (concept to example)--> Peat"}
# Which of a concept's claims form its description, where the plain rule finds none or a poor one.
DESCRIBE = {"Compressed natural gas": [0], "Oil refining": [0, 1], "Energy return on investment": [0, 2],
            "Chemical properties of minerals": [0, 1], "Soil resources": [1], "Open-access regime": [0, 1],
            "Tragedy of the commons": [0], "Integrated natural resource management": [0, 1],
            "Water erosion": [0, 1], "Conservation tillage": [2], "Integrated pest management": [0, 1, 3],
            "Coalbed methane": [2, 3], "Overconsumption": [1, 2, 3]}
HEADINGS = {
    "unconventional": ("Unconventional resources", "H:Petroleum systems"),
    "mineral_resources": ("Mineral resource types", "H:Geological resources"),
    "non_silicates": ("Non-silicate mineral groups", "H:Mineral chemistry"),
}

ALIASES = {"Rill": "Rill erosion", "Leaching (agriculture)": "Nutrient leaching", "Soil pollution": "Soil contamination"}
REMOVE = ["R003790", "R003799", "R004584"]
FLIP = ["R003810", "R000824", "R000825"]
WATER = "Water resources"
ADD = [(x, "is_type_of", WATER) for x in ("Surface water", "River", "Lake", "Reservoir", "Wetland")]
ADD += [(x, "associated_with", WATER) for x in ("Water scarcity", "Water pollution", "Water conflict",
                                                "Groundwater depletion")]
ADD += [("water cycle", "contributes_to", WATER), ("water cycle", "includes", "Groundwater"),
        ("Soil conservation", "associated_with", "Water conservation"), ("Land use", "associated_with", "Soil"),
        ("Dutch disease", "associated_with", "Resource curse"), ("Forest", "is_type_of", "Resources")]
ADD += [(x, "contributes_to", "Natural resource management") for x in (
    "Circular economy", "Resource efficiency", "Substitution principle (sustainability)", "Environmental policy")]


def place(candidate):
    """Placement for the concepts that actually got claims; a heading left with one child is an error upstream."""
    spec = {t["name"]: t for t in rf.table()}
    got = [c["label"]["en"] for c in candidate["concepts"] if c["label"]["en"] not in lf.DROP]
    lf.PLACE = {name: spec[name]["place"] for name in got}
    used = {p[2:] for p in lf.PLACE.values() if p.startswith("N:")}
    lf.NEW_HEADINGS = {k: v for k, v in HEADINGS.items() if k in used}
    return spec


def fixes(core):
    by = {}
    for c in core["concepts"]:
        by.setdefault(c["label"]["en"], []).append(c["id"])
    one = lambda label: lf.one(by, label, "concept")  # noqa: E731
    byid = {c["id"]: c for c in core["concepts"]}
    taken = {lf.norm(n): c["id"] for c in core["concepts"]
             for n in [c["label"]["en"], *[a for a in c["aliases"] if isinstance(a, str)]]}
    for label, alias in ALIASES.items():
        cid = one(label)
        if taken.get(lf.norm(alias), cid) != cid:
            raise SystemExit(f"alias {alias!r} already names {taken[lf.norm(alias)]}")
        if lf.norm(alias) not in taken:
            byid[cid]["aliases"].append(alias)
    rels = {r["id"]: r for r in core["relationships"]}
    missing = [i for i in REMOVE + FLIP if i not in rels]
    if missing:
        raise SystemExit(f"links to fix are gone: {missing}")
    core["relationships"] = [r for r in core["relationships"] if r["id"] not in REMOVE]
    for i in FLIP:
        r = rels[i]
        r["from"], r["to"], r["record_origin_fix"] = r["to"], r["from"], ORIGIN
    seen = {(r["from"], r["to"], r["type"]) for r in core["relationships"]}
    n = max(int(r["id"][1:]) for r in core["relationships"])
    added = 0
    for a, kind, b in ADD:
        a, b = one(a), one(b)
        if (a, b, kind) in seen:
            continue
        n, added = n + 1, added + 1
        core["relationships"].append({"id": f"R{n:06d}", "from": a, "to": b, "type": kind, "evidence": [],
                                      "origin": "inferred", "scientific_status": "pending", "strength": 0.5,
                                      "visibility": "provisional", "review_level": lf.LEVEL, "provisional": True,
                                      "record_origin": ORIGIN})
    return {"aliases": len(ALIASES), "links_removed": len(REMOVE), "links_flipped": len(FLIP), "links_added": added}


def build():
    cand = lf.load(lf.CAND)
    spec = place(cand)
    load = lf.load
    cand["relationships"] = [r for r in cand["relationships"] if not any(k in r["reading"] for k in SKIP_LINKS)]
    lf.load = lambda path: cand if Path(path) == lf.CAND else load(path)
    try:
        core, mapping, stats = lf.build()
    finally:
        lf.load = load
    by_new = set(mapping["concepts"].values())
    for c in core["concepts"]:
        if c["id"] in by_new:
            name = c["label"]["en"]
            c["aliases"] += [a for a in spec[name]["aliases"] if a not in c["aliases"]]
            if name in DESCRIBE:
                c["description_findings"] = [c["findings"][i] for i in DESCRIBE[name]]
    bare = [c["label"]["en"] for c in core["concepts"] if c["id"] in by_new and not c.get("description_findings")]
    mapping["no_description_pick"] = [c["id"] for c in core["concepts"]
                                      if c["id"] in by_new and not c.get("description_findings")]
    stats["without_description_pick"] = bare
    stats["free_fixes"] = fixes(core)
    stats["not_added"] = sorted(set(spec) - set(lf.PLACE))
    return core, mapping, stats


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--apply", action="store_true")
    args = cli.parse_args(argv)
    core, mapping, stats = build()
    print(json.dumps(stats, ensure_ascii=False, indent=1))
    if stats["parents_over_10"]:
        raise SystemExit("parents with more than 10 children")
    if args.apply:
        lf.write(core, mapping, stats)
        print("written")


if __name__ == "__main__":
    main()
