"""Ingest tourism-fill-01 (owner-approved tourism gaps and weak entries) into Core as provisional, with the free fixes.

Deterministic, no network, no model calls.

  python -B -X utf8 08_Tools/extraction/ingest_tourism_fill.py            # dry run: print the summary, write nothing
  python -B -X utf8 08_Tools/extraction/ingest_tourism_fill.py --apply    # write Core and ingestion/tourism-fill-ingest/

Concepts, findings and taxonomy follow ingest_label_fill.py. Entries that existed but whose shown text did not define
the term are redrawn from their new findings. Refuses to run twice. Rollback: git revert the ingestion commit.
"""
import argparse
import contextlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "resourcefill"))
import ingest_label_fill as lf  # noqa: E402
import tourismfill as tf  # noqa: E402

CAND = lf.ATLAS / "proposals/tourism-fill-01/candidate.json"
ORIGIN = "tourism_fill_01"
# ingest_label_fill is shared with other ingestions, so its settings are changed only while this one runs.
SETTINGS = {"CAND": CAND, "OUT": lf.ATLAS / "ingestion" / "tourism-fill-ingest", "ORIGIN": ORIGIN,
            "BATCH": "tourism-fill-01", "TAX_ORIGIN": "tourism_fill_ingestion",
            "REVIEWER": "tourism-fill producer check (Haiku on every claim and link, Sonnet on disputes), not independent",
            "DROP": {}, "MERGE": {}, "RENAME": {}}
FIRST_ID = 4380  # block agreed with the hazard ingestion, which starts at G004399 and merged first
HEADINGS = {"tourism_impacts": ("Tourism impacts", "H:Tourism sustainability and impacts")}

# Which of a concept's claims form its description: positions among the claims kept for it.
DESCRIBE = {
    "Tourism": [0, 1], "Tourist": [0], "Excursionist": [0, 1], "Tourist destination": [0],
    "Leiper's tourism system": [0, 1, 3], "Tourist flow": [0, 1], "Tourism motivation": [0, 1],
    "Economic impacts of tourism": [0, 1], "Environmental impacts of tourism": [0, 1, 3],
    "Sociocultural impacts of tourism": [1, 2, 3], "Recreation": [0, 1], "Responsible tourism": [0, 1],
    "Community-based tourism": [0, 1], "Doxey's Irridex": [1, 2], "Limits of Acceptable Change": [0, 1],
    "Dark tourism": [0], "Wildlife tourism": [0], "Wellness tourism": [0], "Coastal and marine tourism": [0, 1],
    "Butler's tourist area life cycle model (TALC)": [1, 2], "Destination management": [0, 1],
    "Voluntourism": [0, 1], "Inbound tourism": [0, 1], "Outbound tourism": [0, 1], "Sustainable tourism": [0, 1],
    "Tourist attraction": [0], "Volcano tourism": [0, 1], "Recreational diving tourism": [0],
    "Backpacker": [0, 2], "Mass tourism": [0, 1],
}
# Verified links left out on review: too weak, or "includes" used for what a tourist looks at.
SKIP_LINKS = {"Sustainable tourism --part_of", "Recreation --depends_on", "Backpacker --occurs_in",
              "Volcano tourism --includes"}
# Claims left out on review (end of the provisional id): about another term, or wrong as worded.
SKIP_CLAIMS = ("a34d3f", "95a898")

REMOVE_ALIASES = {"Domestic tourism": ["Internal tourism", "resident tourism", "residential tourism"],
                  "Sustainable tourism": ["Responsible tourism", "influential tourism"],
                  "Medical tourism": ["health tourism"]}
REMOVE_LINKS = ["R005127"]  # Geotourism is_type_of Sustainable tourism: inferred, unsupported
ADD_ALIASES = {"Excursionist": ["same-day visitor"], "Tourist destination": ["destination area"],
               "Leiper's tourism system": ["Leiper's model"],
               "Tourism motivation": ["tourist motivation", "tourism push and pull factors"],
               "Sociocultural impacts of tourism": ["social and cultural impacts of tourism"],
               "Doxey's Irridex": ["Irritation index"], "Coastal and marine tourism": ["coastal tourism", "marine tourism"]}
ADD = [(x, "is_type_of", "Tourism") for x in (
    "Domestic tourism", "International tourism", "Inbound tourism", "Outbound tourism", "Dark tourism",
    "Wildlife tourism", "Wellness tourism", "Coastal and marine tourism", "Responsible tourism",
    "Community-based tourism")]
ADD += [("Excursionist", "contrasts_with", "Tourist"),
        ("Leiper's tourism system", "includes", "Tourist destination"),
        ("Leiper's tourism system", "includes", "Tourist flow")]
ADD += [("Tourism", "contributes_to", x) for x in (
    "Economic impacts of tourism", "Environmental impacts of tourism", "Sociocultural impacts of tourism")]


def stripped(concepts):
    for c in concepts:
        gone = {lf.norm(a) for a in REMOVE_ALIASES.get(c["label"]["en"], [])}
        c["aliases"] = [a for a in c["aliases"] if not isinstance(a, str) or lf.norm(a) not in gone]
    return concepts


@contextlib.contextmanager
def settings(**extra):
    old = {k: getattr(lf, k) for k in [*SETTINGS, "PLACE", "NEW_HEADINGS", "load"]}
    try:
        for k, v in {**SETTINGS, **extra}.items():
            setattr(lf, k, v)
        yield
    finally:
        for k, v in old.items():
            setattr(lf, k, v)


def own_block(*values):
    """Move the new concepts to the block this ingestion was given, whatever merged in front of it."""
    swap = {old: f"G{FIRST_ID + i:06d}" for i, old in enumerate(values[1]["concepts"].values())}
    taken = {c["id"] for c in values[0]["concepts"]} - set(swap)
    if taken & set(swap.values()):
        raise SystemExit(f"ids already used: {sorted(taken & set(swap.values()))}")
    text = re.sub(r"G\d{6}", lambda m: swap.get(m.group(), m.group()), json.dumps(values, ensure_ascii=False))
    core, mapping, stats = json.loads(text)
    return core, mapping, stats


def build():
    load = lf.load
    cand = load(CAND)
    cand["claims"] = [c for c in cand["claims"] if not c["provisional_id"].endswith(SKIP_CLAIMS)]
    cand["relationships"] = [r for r in cand["relationships"] if not any(k in r["reading"] for k in SKIP_LINKS)]
    subjects = {c["subject"] for c in cand["claims"]}
    cand["concepts"] = [c for c in cand["concepts"] if c["provisional_id"] in subjects]
    place = {name: where for name, own, where, *_ in tf.TOPICS if not own}
    got = [c["label"]["en"] for c in cand["concepts"]]
    places = {name: place[name] for name in got}
    used = {p[2:] for p in places.values() if p.startswith("N:")}

    def patched(path):
        if Path(path) == CAND:
            return cand
        value = load(path)
        return stripped(value) if Path(path) == lf.DATA / "concepts.json" else value

    with settings(PLACE=places, load=patched, NEW_HEADINGS={k: v for k, v in HEADINGS.items() if k in used}):
        core, mapping, stats = lf.build()

    core, mapping, stats = own_block(core, mapping, stats)
    new_ids = set(mapping["concepts"].values())
    byid = {c["id"]: c for c in core["concepts"]}
    label_of = {c["label"]["en"]: c["id"] for c in core["concepts"]}
    fresh = {}
    for f in core["scientific_findings"]:
        if f.get("record_origin") == ORIGIN:
            fresh.setdefault(f["subject"], []).append(f["id"])
    redrawn = []
    for cid, found in fresh.items():
        c = byid[cid]
        name = c["label"]["en"]
        c["description_findings"] = [found[i] for i in DESCRIBE[name]]
        if cid not in new_ids:
            c.pop("description", None)  # a stored description would hide the new findings
            redrawn.append(name)
    for cid in new_ids:
        name = byid[cid]["label"]["en"]
        byid[cid]["aliases"] += [a for a in ADD_ALIASES.get(name, []) if a not in byid[cid]["aliases"]]

    core["relationships"] = [r for r in core["relationships"] if r["id"] not in REMOVE_LINKS]
    seen = {(r["from"], r["to"], r["type"]) for r in core["relationships"]}
    n = max(int(r["id"][1:]) for r in core["relationships"])
    added = 0
    for a, kind, b in ADD:
        if a not in label_of or b not in label_of or (label_of[a], label_of[b], kind) in seen:
            continue
        n, added = n + 1, added + 1
        core["relationships"].append({"id": f"R{n:06d}", "from": label_of[a], "to": label_of[b], "type": kind,
                                      "evidence": [], "origin": "inferred", "scientific_status": "pending",
                                      "strength": 0.5, "visibility": "provisional", "review_level": lf.LEVEL,
                                      "provisional": True, "record_origin": ORIGIN})
    mapping["no_description_pick"] = [i for i in new_ids if not byid[i].get("description_findings")]
    stats["without_description_pick"] = [byid[i]["label"]["en"] for i in mapping["no_description_pick"]]
    stats["redrawn"] = sorted(redrawn)
    stats["links_added_by_hand"] = added
    stats["not_added"] = sorted(set(place) - set(got))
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
        with settings():
            lf.write(core, mapping, stats)
        print("written")


if __name__ == "__main__":
    main()
