"""Ingest dev-fill-01 (owner-approved development concepts and the tourism, hazard and resource leftovers) into Core as
provisional, with the confirmed fixes to existing development entries (study flags 190-209, issue 164).

Deterministic, no network, no model calls.

  python -B -X utf8 08_Tools/extraction/ingest_dev_fill.py            # dry run: print the summary, write nothing
  python -B -X utf8 08_Tools/extraction/ingest_dev_fill.py --apply    # write Core and ingestion/dev-fill-ingest/

Concepts, findings and taxonomy follow ingest_label_fill.py. `builds_on` and `explains` need textbook evidence records
that these links do not have, so a lineage or explanation is recorded as associated_with. Refuses to run twice.
Rollback: git revert the ingestion commit.
"""
import argparse
import contextlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ingest_label_fill as lf  # noqa: E402

CAND = lf.ATLAS / "proposals/dev-fill-01/candidate.json"
PICKS = lf.ATLAS / "proposals/dev-fill-01/picks.json"  # reviewed: which claims enter and which describe
ORIGIN = "dev_fill_01"
# ingest_label_fill is shared with other ingestions, so its settings are changed only while this one runs.
SETTINGS = {"CAND": CAND, "OUT": lf.ATLAS / "ingestion" / "dev-fill-ingest", "ORIGIN": ORIGIN,
            "BATCH": "dev-fill-01", "TAX_ORIGIN": "dev_fill_ingestion", "ID_FLOOR": 0,
            "REVIEWER": "dev-fill producer check (Haiku on every claim and link, Sonnet on disputes), not independent",
            "DROP": {}, "MERGE": {}, "RENAME": {}}

POLITICAL = "H:Political economy of development"
GROWTH = "H:Growth and investment"
THEORIES = "H:Development theories and models"
WORLD = "H:World economic structure"
CRITIQUES = "H:Human development and critiques"
PLACE = {
    "Washington Consensus": POLITICAL, "Theories of imperialism": POLITICAL, "Beijing Consensus": POLITICAL,
    "Institutions hypothesis": POLITICAL, "Rostow's stages of growth": GROWTH, "Endogenous growth theory": GROWTH,
    "Convergence (economics)": GROWTH, "Classical economics": THEORIES, "Keynesian economics": THEORIES,
    "Terms of trade": WORLD, "Core countries": WORLD, "Friedmann's core–periphery model": "C:Regional development",
    "Growth pole": "C:Regional development", "Cumulative causation": "C:Regional development",
    "Growth diagnostics": "H:Development policy", "Brundtland Report": "N:sustainable",
    "Green growth": "N:sustainable", "Degrowth": CRITIQUES,
    "Gross National Happiness": "H:Development indicators and country groups",
    "Gender Development Index": "H:Gender indicators", "Poverty gap index": "H:Income and poverty",
    "Eastern Economic Corridor": "C:Special economic zone",
    "Creative tourism": "H:Culture and heritage", "Incentive travel": "H:Travel purposes",
    "Educational tourism": "H:Travel purposes", "Film tourism": "H:Special interests",
    "Event tourism": "H:Tourism interests", "Tourism demand and supply": "H:Tourism system and supply",
    "Festival marketplace": "H:Tourism by setting",
    "Hazard adjustment": "C:Disaster management", "Hazard intensity": "H:Hazard characteristics",
    "Pore water pressure": "C:Mass movement", "Wave action": "C:Hydrological hazard", "Rear-flank downdraft": "C:Supercell",
    "Forward-flank downdraft": "C:Supercell", "Green mining": "H:Resource extraction",
}
HEADINGS = {"sustainable": ("Sustainable development", "H:Economic and social development")}
# Existing concepts that move to another heading (study flags 194 and 195).
MOVES = {
    "Postdevelopment theory": CRITIQUES, "Poverty": "H:Income and poverty", "Dependency theory": WORLD,
    "Agenda 21": "N:sustainable", "Triple bottom line": "N:sustainable",
    "Substitution principle (sustainability)": "N:sustainable", "Sustainable Development Goals": "N:sustainable",
    "environmental geography and sustainable development": "N:sustainable",
}
ALIASES = {
    "Washington Consensus": [], "Rostow's stages of growth": ["Rostovian take-off model", "Rostow model"],
    "Core countries": ["core nations"], "Theories of imperialism": ["economic imperialism"],
    "Friedmann's core–periphery model": ["Friedmann model"], "Growth pole": ["growth pole theory", "growth centre"],
    "Cumulative causation": ["circular cumulative causation", "backwash effect", "spread effect"],
    "Convergence (economics)": ["catch-up effect"], "Beijing Consensus": ["China model"],
    "Brundtland Report": ["Our Common Future"], "Gross National Happiness": ["GNH"],
    "Gender Development Index": ["GDI", "Gender-related Development Index"], "Poverty gap index": ["poverty gap"],
    "Eastern Economic Corridor": ["EEC", "Eastern Special Development Zone"],
    "Institutions hypothesis": ["institutions versus geography", "inclusive and extractive institutions"],
    "Incentive travel": ["incentive tourism"], "Film tourism": ["film-induced tourism", "set-jetting"],
    "Pore water pressure": ["pore pressure"], "Rear-flank downdraft": ["RFD"], "Forward-flank downdraft": ["FFD"],
    # existing entries (flags 196, 228, 230)
    "Human Poverty Index": ["HPI-1", "HPI-2"],
    "Human Development Index": ["Inequality-adjusted Human Development Index", "IHDI"],
    "Free-trade zone": ["export processing zone", "EPZ"],
}
REMOVE_ALIASES = {"Human Poverty Index": ["World index of happiness"], "Developmental state": ["predatory state"]}
REMOVE_LINKS = [
    "R003765", "R003766", "R003768", "R003769",  # Development exemplifies its own models: reversed (190)
    "R003262", "R003541",  # Free trade contrasts_with Trade; Trade contrasts_with Protectionism (191)
    "R005544",  # ISI contrasts_with Trade (192)
    "R004678", "R005613", "R004619",  # Solow-Swan measures growth; needs human capital; population as a cause (193)
]
A = "associated_with"
ADD = [
    ("Dual-sector model", "exemplifies", "Development"), ("Big push model", "exemplifies", "Development"),
    ("People-centered development", "exemplifies", "Development"), ("Kuznets curve", A, "Development"),
    ("Free trade", "contrasts_with", "Protectionism"),
    ("Import substitution industrialization", "contrasts_with", "Export-oriented industrialization"),
    ("Solow–Swan model", A, "Economic growth"),
    ("World-systems theory", "includes", "Periphery countries"), ("World-systems theory", "includes", "Core countries"),
    ("Core countries", "contrasts_with", "Periphery countries"),
    ("Dependency theory", A, "Prebisch–Singer hypothesis"), ("World-systems theory", A, "Dependency theory"),
    ("Solow–Swan model", A, "Harrod–Domar model"), ("Harrod–Domar model", A, "Economic growth"),
    ("Lewis turning point", "part_of", "Dual-sector model"), ("Dual-sector model", "depends_on", "Dual economy"),
    ("Structural adjustment", A, "Neoliberalism"), ("Structural adjustment", A, "Washington Consensus"),
    ("Neocolonialism", A, "Colonialism"), ("Capability approach", A, "Basic needs"),
    ("development geography and spatial inequality", A, "Spatial inequality"),
    ("Rostow's stages of growth", "exemplifies", "Modernization theory"),
    ("Human Development Index", A, "Capability approach"),
    ("Gender Inequality Index", A, "Gender Empowerment Measure"),
    ("Import substitution industrialization", A, "Prebisch–Singer hypothesis"),
    ("Washington Consensus", A, "Neoliberalism"), ("Prebisch–Singer hypothesis", A, "Terms of trade"),
    ("Comparative advantage", A, "Classical economics"), ("Malthusian theory of population", A, "Classical economics"),
    ("Theories of imperialism", A, "Colonialism"), ("Theories of imperialism", A, "Neocolonialism"),
    ("Dependency theory", A, "Theories of imperialism"),
    ("Friedmann's core–periphery model", A, "Regional development"), ("Growth pole", A, "Regional development"),
    ("Growth pole", A, "Special economic zone"), ("Cumulative causation", A, "Friedmann's core–periphery model"),
    ("Cumulative causation", "contributes_to", "Spatial inequality"),
    ("Endogenous growth theory", A, "Solow–Swan model"), ("Human capital", "contributes_to", "Endogenous growth theory"),
    ("Solow–Swan model", A, "Convergence (economics)"), ("Beijing Consensus", "contrasts_with", "Washington Consensus"),
    ("Beijing Consensus", A, "Developmental state"), ("Growth diagnostics", "contrasts_with", "Washington Consensus"),
    ("Agenda 21", A, "Brundtland Report"),
    ("Brundtland Report", A, "environmental geography and sustainable development"),
    ("Degrowth", "contrasts_with", "Economic growth"), ("Degrowth", A, "Steady-state economy"),
    ("Degrowth", A, "Postdevelopment theory"), ("Green growth", "contrasts_with", "Degrowth"),
    ("Green growth", A, "Sustainable Development Goals"),
    ("Gross National Happiness", "contrasts_with", "Gross domestic product"),
    ("Gross National Happiness", A, "Genuine progress indicator"),
    ("Gender Development Index", A, "Human Development Index"),
    ("Gender Development Index", A, "Gender Inequality Index"),
    ("Poverty gap index", "depends_on", "Poverty line"), ("Poverty gap index", "measures", "Poverty"),
    ("Eastern Economic Corridor", "exemplifies", "Special economic zone"),
    ("Eastern Economic Corridor", "exemplifies", "Economic corridor"),
    ("Institutions hypothesis", A, "Environmental determinism"), ("Institutions hypothesis", A, "Good governance"),
    ("Harrod–Domar model", A, "Keynesian economics"),
    ("Creative tourism", "is_type_of", "Cultural tourism"), ("Incentive travel", "is_type_of", "Business tourism"),
    ("Film tourism", "is_type_of", "Tourism"), ("Educational tourism", "is_type_of", "Tourism"),
    ("Event tourism", "is_type_of", "Tourism"),
    ("Rear-flank downdraft", "part_of", "Supercell"), ("Forward-flank downdraft", "part_of", "Supercell"),
    ("Pore water pressure", "contributes_to", "Landslide"), ("Wave action", "is_type_of", "Hydrological hazard"), ("Hazard adjustment", A, "Disaster management"),
]


def add_claims(cand, picks):
    """Concepts and definitions added on review. Their claim ids are the `A:` keys that `describe` names."""
    ref = {c["label"]["en"]: c["provisional_id"] for c in cand["concepts"]}
    for c in picks.get("new_concepts", []):
        if c["name"] not in ref:
            ref[c["name"]] = "TGN-added-" + c["name"].lower().replace(" ", "-")
            cand["concepts"].append({"provisional_id": ref[c["name"]], "label": {"en": c["name"], "th": None},
                                     "type": c["type"]})
    existing = {c["label"]["en"]: c["id"] for c in lf.load(lf.DATA / "concepts.json")}
    for a in picks.get("added", []):
        source = "SRC-added-" + a["key"][2:]
        cand["sources"][source] = {"url": a["url"], "citation": a["title"], "kind": a["kind"]}
        cand["claims"].append({"provisional_id": a["key"], "subject": ref.get(a["subject"]) or existing[a["subject"]],
                               "statement": a["statement"], "verification": {"ok": True},
                               "evidence": [{"source_id": source, "url": a["url"], "quote": a["quote"]}]})


def apply_picks(cand, picks):
    """`skip`: claim ids left out on review. `describe`: claim ids, in order, that form a concept's description."""
    cand["claims"] = [c for c in cand["claims"] if c["provisional_id"] not in set(picks.get("skip", []))]
    cand["relationships"] = [r for r in cand["relationships"] if r["reading"] not in set(picks.get("skip_links", []))]
    subjects = {c["subject"] for c in cand["claims"] if c["verification"]["ok"]}
    cand["concepts"] = [c for c in cand["concepts"] if c["provisional_id"] in subjects]
    gone = {c["label"]["en"] for c in cand["concepts"]}
    cand["relationships"] = [r for r in cand["relationships"]
                             if all(not str(x).startswith("TGN-") or x in subjects for x in (r["from"], r["to"]))]
    return gone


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


def move(core, by, moves):
    heads = {h["label"]["en"]: h for h in core["headings"]}
    byh = {h["id"]: h for h in core["headings"]}
    nav = {n["child"]: n for n in core["navigation"]}
    for label, spec in moves.items():
        cid = by[label]
        target = heads[HEADINGS[spec[2:]][0] if spec.startswith("N:") else spec[2:]]
        for h in core["headings"]:
            h["members"] = [m for m in h["members"] if m != cid]
        target["members"].append(cid)
        home = target["id"]
        while home in byh:
            home = byh[home]["parent"]
        nav[cid]["parent"], nav[cid]["origin"] = home, "dev_fill_ingestion"


def over_ten(core, touched):
    heads = {h["id"]: h for h in core["headings"]}
    held = {m for h in heads.values() for m in h["members"]}
    count = {}
    for h in heads.values():
        count[h["parent"]] = count.get(h["parent"], 0) + 1
        count[h["id"]] = count.get(h["id"], 0) + len(h["members"])
    for n in core["navigation"]:
        if n["child"] not in held:
            count[n["parent"]] = count.get(n["parent"], 0) + 1
    label = {c["id"]: c["label"]["en"] for c in core["concepts"]}
    label.update({h["id"]: h["label"]["en"] for h in heads.values()})
    return sorted((label[i], n) for i, n in count.items() if n > 10 and label.get(i) in touched)


def build():
    load = lf.load
    cand, picks = load(CAND), load(PICKS)
    add_claims(cand, picks)
    got = apply_picks(cand, picks)
    unplaced = got - set(PLACE)
    if unplaced:
        raise SystemExit(f"no placement for {sorted(unplaced)}")
    places = {n: PLACE[n] for n in got}
    used = {p[2:] for p in [*places.values(), *MOVES.values()] if p.startswith("N:")}
    before = {r["id"]: r for r in load(lf.DATA / "relationships.json")}
    gone = [i for i in REMOVE_LINKS if i not in before]
    if gone:
        raise SystemExit(f"links to fix are gone: {gone}")

    def patched(path):
        return cand if Path(path) == CAND else load(path)

    with settings(PLACE=places, load=patched, NEW_HEADINGS={k: v for k, v in HEADINGS.items() if k in used}):
        core, mapping, stats = lf.build()

    rename = {f["id"]: "FND-TGC-added-dev-" + f["provisional_id"][2:] for f in core["scientific_findings"]
              if str(f.get("provisional_id", "")).startswith("A:")}
    for f in core["scientific_findings"]:
        f["id"] = rename.get(f["id"], f["id"])
    for c in core["concepts"]:
        if c.get("findings"):
            c["findings"] = [rename.get(i, i) for i in c["findings"]]
    mapping["findings"] = {k: rename.get(v, v) for k, v in mapping["findings"].items()}
    byid = {c["id"]: c for c in core["concepts"]}
    by = {c["label"]["en"]: c["id"] for c in core["concepts"]}
    new = set(mapping["concepts"].values())
    move(core, by, MOVES)

    taken = {lf.norm(n): c["id"] for c in core["concepts"]
             for n in [c["label"]["en"], *[a for a in c["aliases"] if isinstance(a, str)]]}
    for label, extra in REMOVE_ALIASES.items():
        c = byid[by[label]]
        c["aliases"] = [a for a in c["aliases"] if a not in extra]
    added_aliases = 0
    for label, extra in ALIASES.items():
        if label not in by:
            continue
        for alias in extra:
            if taken.get(lf.norm(alias), by[label]) != by[label]:
                raise SystemExit(f"alias {alias!r} already names {taken[lf.norm(alias)]}")
            if alias not in byid[by[label]]["aliases"]:
                byid[by[label]]["aliases"].append(alias)
                taken[lf.norm(alias)] = by[label]
                added_aliases += 1

    # descriptions: reviewed claim picks; `replace` drops a stored description, `append` adds sentences to it
    finding = {f["id"]: f for f in core["scientific_findings"]}
    for f in core["scientific_findings"]:
        if f.get("record_origin") != ORIGIN:
            continue
        finding[f["provisional_id"]] = f
        if f["provisional_id"].startswith("A:"):
            f["scientific_review"] = {"reviewer": "Claude, quote read with a web fetch, not independent",
                                      "scope": "excerpt_support", "verdict": "producer_checked", "independent": False}
            for src in f["scientific_sources"]:
                src["check"] = "quote read with a web fetch"
    for label, ids in picks.get("describe", {}).items():
        if label not in by:
            continue
        c = byid[by[label]]
        c["description_findings"] = [finding[i]["id"] for i in ids]
        if c["id"] not in new:
            c.pop("description", None)
    for label, ids in picks.get("append", {}).items():
        c = byid[by[label]]
        more = " ".join(finding[i]["statement"] for i in ids)
        if c.get("description"):
            c["description"]["en"] = c["description"]["en"].rstrip() + " " + more
        else:
            c["description_findings"] = c.get("description_findings", []) + [finding[i]["id"] for i in ids]
    for c in core["concepts"]:
        if c["id"] in new:
            c.pop("provisional_description", None)

    core["relationships"] = [r for r in core["relationships"] if r["id"] not in REMOVE_LINKS]
    seen = {(r["from"], r["to"], r["type"]) for r in core["relationships"]}
    seen |= {(r["to"], r["from"], r["type"]) for r in core["relationships"] if r["type"] in (A, "contrasts_with")}
    n = max(int(r["id"][1:]) for r in [*core["relationships"], *before.values()])
    added, skipped = 0, []
    for a, kind, b in ADD:
        if a not in by or b not in by:
            skipped.append(f"{a} {kind} {b}")
            continue
        if (by[a], by[b], kind) in seen:
            continue
        n, added = n + 1, added + 1
        seen.add((by[a], by[b], kind))
        core["relationships"].append({"id": f"R{n:06d}", "from": by[a], "to": by[b], "type": kind,
                                      "evidence": [], "origin": "inferred", "scientific_status": "pending",
                                      "strength": 0.5, "visibility": "provisional", "review_level": lf.LEVEL,
                                      "provisional": True, "record_origin": ORIGIN})
    touched = {h for h in by} | {h["label"]["en"] for h in core["headings"]}
    touched = {p[2:] for p in [*places.values(), *MOVES.values()] if p[0] != "N"} | \
        {v[0] for v in HEADINGS.values()} | {"Economic and social development", "Development theories and models"}
    stats["parents_over_10"] = over_ten(core, touched)
    mapping["no_description_pick"] = [i for i in new if not byid[i].get("description_findings")]
    stats["without_description_pick"] = [byid[i]["label"]["en"] for i in mapping["no_description_pick"]]
    stats.update(links_added_by_hand=added, links_removed=len(REMOVE_LINKS), aliases_added=added_aliases,
                 moved=len(MOVES), links_skipped=skipped, not_added=sorted(set(PLACE) - got))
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
