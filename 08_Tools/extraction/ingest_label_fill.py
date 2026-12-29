"""Ingest the diagram-label fill candidate (label-concepts-01) into Core as provisional.

Deterministic, no network, no model calls.

  python -B -X utf8 08_Tools/extraction/ingest_label_fill.py            # dry run: print the summary, write nothing
  python -B -X utf8 08_Tools/extraction/ingest_label_fill.py --apply    # write Core and 03_Atlas_Core/ingestion/label-fill-ingest/

Same contract as ingest_fill.py: every new concept, finding and relationship carries review_level "single-model" and
provisional true; web-sourced statements go to scientific_findings.json; quotes are not copied (URL and SHA-256 only).
Differences: the candidate has no taxonomy, so placement is the hand-reviewed table below (existing parent concept or
heading, or a new heading), and descriptions are picked by a plain rule (see pick_description), not by a model.
Refuses to run twice. Rollback: git revert the ingestion commit.
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ATLAS = ROOT / "03_Atlas_Core"
DATA = ATLAS / "data"
CAND = ATLAS / "proposals/label-concepts-01/batch-01/candidate.json"
OUT = ATLAS / "ingestion" / "label-fill-ingest"
LEVEL = "single-model"
ID_FLOOR = 0  # highest concept number another open change has already claimed
ORIGIN = "label_fill_provisional_01"
BATCH = "label-concepts-01"
TAX_ORIGIN = "label_fill_ingestion"
REVIEWER = "label-fill producer check (Haiku on every claim, Sonnet on 25), not independent"
sys.path.insert(0, str(ROOT / "08_Tools/verification"))
from tgeo_tools.core_checks import normalize_label  # noqa: E402

sha = lambda text: hashlib.sha256(text.encode("utf8")).hexdigest()  # noqa: E731
norm = lambda s: re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()  # noqa: E731

# Dropped after sanity check: the article text does not match the label.
DROP = {
    "South Indian Ocean": "one claim about Indian Ocean upwelling, not this region",
    "Snowmelt": "claims describe snow cover and Arctic warming, not snowmelt",
    "Methane release": "claims describe methane in general; Core has no matching process concept",
}
# Same subject as an existing Core concept: claims attach there, the label becomes an alias.
MERGE = {"Physical weathering": "Mechanical weathering", "Human migration": "Migration"}
# Naming: Core writes "Pacific plate"; the article for "Africa Plate" is "African plate".
RENAME = {"Africa Plate": "African plate"}

NEW_HEADINGS = {  # key: (label, parent spec)
    "time_units": ("Geological time units", "H:Geological periods"),
    "paleozoic": ("Palaeozoic periods", "H:Geological periods"),
    "meso_ceno": ("Mesozoic and Cenozoic units", "H:Geological periods"),
    "major_plates": ("Major plates", "C:Lithospheric plate"),
    "minor_plates": ("Minor plates", "C:Lithospheric plate"),
    "cur_wbc": ("Western boundary currents", "C:Ocean current"),
    "cur_cold": ("Cold currents", "C:Ocean current"),
    "cur_eq": ("Equatorial and circumpolar currents", "C:Ocean current"),
    "strat_units": ("Lithostratigraphic units", "H:Stratigraphic methods"),
    "rockmin": ("Rock-forming minerals", "C:Mineral"),
    "accmin": ("Accessory and gem minerals", "C:Mineral"),
    "elements": ("Chemical elements", "C:Mineral"),
    "compounds": ("Compounds and ions", "C:Mineral"),
    "ores": ("Ore minerals and critical elements", "H:Geological resources"),
    "space": ("Stars and the Universe", "H:Planetary geology and geophysics"),
    "vert": ("Vertebrate groups", "C:Biodiversity"),
    "invplant": ("Invertebrates and plants", "C:Biodiversity"),
}
PLACE = {}  # label (after rename) -> spec


def put(spec, *labels):
    for x in labels:
        PLACE[x] = spec


put("N:time_units", "Eon (geology)", "Era (geology)", "Geologic period", "Phanerozoic", "Archean", "Ediacaran", "Paleozoic")
put("N:paleozoic", "Cambrian", "Ordovician", "Silurian", "Devonian", "Carboniferous", "Permian")
put("N:meso_ceno", "Early Triassic", "Jurassic", "Cretaceous", "Upper Cretaceous", "Paleogene", "Paleocene", "Eocene",
    "Oligocene", "Miocene")
put("N:major_plates", "North American plate", "Eurasian plate", "African plate", "Antarctic plate", "Australian plate",
    "Indian plate", "South American plate")
put("N:minor_plates", "Juan de Fuca plate", "Arabian plate", "Caribbean plate", "Cocos plate", "Nazca plate",
    "Philippine Sea plate", "Scotia plate")
put("N:cur_wbc", "Gulf Stream", "Kuroshio Current", "Brazil Current", "Agulhas Current", "East Australian Current",
    "Mozambique Current")
put("N:cur_cold", "Canary Current", "Benguela Current", "West Australian Current", "Oyashio Current")
put("N:cur_eq", "North Equatorial Current", "South Equatorial Current", "Antarctic Circumpolar Current")
put("C:Terrane", "Cache Creek terrane", "Stikine terrane")
put("C:Orogenic belt", "Insular Belt", "Intermontane Belt", "Coast Plutonic Complex", "Innuitian orogen")
put("C:Mountain range", "Rocky Mountains")
put("C:Craton", "Canadian Shield")
put("C:Flood basalt", "Columbia River Basalt Group")
put("N:strat_units", "Nanaimo Group", "Table Mountain Group", "Malmesbury Group", "Supergroup (geology)")
put("C:Granite", "Cape Granite")
put("C:Continent", "North America")
put("N:rockmin", "Plagioclase", "Potassium feldspar", "Anorthite", "Muscovite", "Chlorite", "Talc", "Andalusite", "Sillimanite")
put("N:accmin", "Apatite", "Monazite", "Corundum", "Diamond", "Topaz", "Fluorite", "Gypsum")
put("C:Physical properties of minerals", "Mohs scale")
put("H:Igneous composition", "Komatiite", "Peridotite")
put("H:Metamorphic groups", "Phyllite")
put("H:Sedimentary rock types", "Diatomaceous earth")
put("H:Magmatism and igneous rocks", "Melting")
put("N:elements", "Carbon", "Aluminium", "Magnesium", "Potassium", "Sodium", "Silicon", "Oxygen", "Calcium")
put("N:compounds", "Silica", "Phosphate", "Anion", "Cation", "Oxidizing agent")
put("N:ores", "Ore", "Uranium", "Thorium", "Rare-earth element")
put("C:Hydrosphere", "Water")
put("N:space", "Sun", "Universe", "Planetary nebula", "Red giant", "White dwarf")
put("H:Geophysical observations", "Gravity")
put("C:Seismic wave", "Compression wave", "Shear wave")
put("H:Earth layers", "Inner core")
put("H:Crustal boundaries", "Core–mantle boundary")
put("C:Lithosphere", "Earth's surface")
put("H:Sediments and their properties", "Sediment")
put("N:vert", "Amphibian", "Bird", "Dinosaur", "Mammal", "Primate", "Reptile", "Homo")
put("N:invplant", "Insect", "Trilobite", "Flowering plant", "Land plant", "Tree")
put("C:Field crop", "Wheat")
put("C:Agricultural systems", "Farmland")
put("C:Extinction event", "Cretaceous–Paleogene extinction event", "Ecosystem collapse")
put("C:Aquifer", "Confined aquifer", "Unconfined aquifer", "Confining layer")
put("C:Water supply", "Drinking water")
put("H:Water treatment", "Reverse osmosis", "Sand filter")
put("C:River", "Columbia River")
put("C:Drainage pattern", "Dendritic drainage pattern", "Rectangular drainage pattern", "Trellis drainage pattern")
put("H:Stormwater design", "Ditch")
put("C:Ice sheet", "Antarctic ice sheet")
put("C:Glacier", "Glacier retreat")
put("C:Tide", "Low tide", "High tide")
put("C:Beach", "Beach face", "Berm", "Swash", "Swash zone")
put("H:Pelagic depths", "Epipelagic zone")
put("C:Ocean", "South Atlantic Ocean")
put("C:Climate change", "Global warming")
put("C:Adverse weather", "Extreme weather")
put("C:System", "Negative feedback")
put("C:Ecological restoration", "Land restoration")
put("C:Mining", "Mine shaft", "Skip (mining)", "Headframe", "Crusher", "Mine ventilation")
put("C:Wind power", "Wind lens")
put("C:Island", "Volcanic island")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def one(table, label, what):
    ids = table.get(label)
    if not ids or len(ids) != 1:
        raise SystemExit(f"{what} {label!r} matches {ids}")
    return ids[0]


def pick_description(label, statements):
    """No model: the first statement that opens by saying what the thing is, then up to two more that name it."""
    key = norm(re.sub(r"\(.*?\)", "", label))
    named = [i for i, s in enumerate(statements) if key and key in norm(s)]
    defining = [i for i in named if re.search(r"\b(is|are|was|were|refers to|comprises?|consists?)\b", " ".join(statements[i].split()[:14]))]
    if not defining:
        return []
    first = defining[0]
    return [first] + [i for i in named if i != first][:2]


def build():
    cand = load(CAND)
    core = {k: load(DATA / f) for k, f in load(DATA / "manifest.json")["files"].items()}
    if any(c.get("record_origin") == ORIGIN for c in core["concepts"]):
        raise SystemExit("label-fill concepts are already in Core")
    byid = {c["id"]: c for c in core["concepts"]}
    labels = defaultdict(list)
    for c in core["concepts"]:
        labels[c["label"]["en"]].append(c["id"])
    headings = {h["id"]: h for h in core["headings"]}
    hlabels = defaultdict(list)
    for h in core["headings"]:
        hlabels[h["label"]["en"]].append(h["id"])

    # --- which candidates enter
    ref_label, new, merged, dropped = {}, {}, {}, []
    for c in cand["concepts"]:
        label = c["label"]["en"]
        ref_label[c["provisional_id"]] = label
        if label in DROP:
            dropped.append(label)
        elif label in MERGE:
            merged[c["provisional_id"]] = one(labels, MERGE[label], "merge target")
        else:
            new[c["provisional_id"]] = c
    live = {norm(n) for c in core["concepts"] for n in [c["label"]["en"], *[a for a in c["aliases"] if isinstance(a, str)]]}
    for ref, c in new.items():
        final = RENAME.get(c["label"]["en"], c["label"]["en"])
        final = re.sub(r" Plate$", " plate", final)
        c["final"] = final
        if norm(final) in live:
            raise SystemExit(f"{final} already exists in Core")
        if final not in PLACE:
            raise SystemExit(f"no placement for {final}")
    unused = set(PLACE) - {c["final"] for c in new.values()}
    if unused:
        raise SystemExit(f"placement for unknown labels: {sorted(unused)}")

    # --- ids
    max_g = max(int(c["id"][1:]) for c in core["concepts"] if re.fullmatch(r"G\d{6}", c["id"]))
    max_g = max(max_g, ID_FLOOR)
    for path in (ATLAS / "ingestion").glob("*/id-reservations.json"):
        max_g = max([max_g] + [int(v[1:]) for v in load(path).get("concepts", {}).values()])
    max_r = max(int(r["id"][1:]) for r in core["relationships"] if re.fullmatch(r"R\d{6}", r["id"]))
    ids = {}
    for i, ref in enumerate(new, start=1):
        ids[ref] = f"G{max_g + i:06d}"
    gid = lambda x: ids.get(x) or merged.get(x) or (x if x in byid else None)  # noqa: E731

    # --- concepts
    claims_of = defaultdict(list)
    for k in cand["claims"]:
        if k["verification"]["ok"]:
            claims_of[k["subject"]].append(k)
    types = set(load(DATA / "vocabulary.json")["node_types"])
    for ref, c in new.items():
        if c["type"] not in types:
            raise SystemExit(f"unknown type {c['type']}")
        if not claims_of[ref]:
            raise SystemExit(f"{c['final']} has no admitted claim")
        rec = {"id": ids[ref], "label": {"en": c["final"], "th": c["label"].get("th") or None}, "type": c["type"],
               "aliases": [c["label"]["en"]] if c["final"] != c["label"]["en"] else [],
               "origin": "supplemental", "label_status": "model_proposed", "evidence": [], "findings": [],
               "review": {"transcription": "not_applicable_external_source", "scientific": "claude_single_model",
                          "independent": False},
               "review_level": LEVEL, "provisional": True, "record_origin": ORIGIN, "provisional_id": ref,
               "source_batch": BATCH}
        if rec["label"]["th"]:
            rec["label_th_status"] = "unverified"
        core["concepts"].append(rec)
        byid[rec["id"]] = rec
    for ref, target in merged.items():
        label = ref_label[ref]
        if norm(label) not in {norm(n) for n in [byid[target]["label"]["en"], *byid[target]["aliases"]]}:
            byid[target]["aliases"].append(label)
    owners = defaultdict(set)
    for c in core["concepts"]:
        for n in (c["label"]["en"], c["label"].get("th"), *[a for a in c["aliases"] if isinstance(a, str)]):
            if n:
                owners[normalize_label(n)].add(c["id"])
    withheld = []
    for ref in new:
        rec = byid[ids[ref]]
        if rec["label"]["th"] and len(owners.get(normalize_label(rec["label"]["th"]), ())) > 1:
            rec["label"]["th"] = None
            rec["label_th_status"] = "withheld_duplicate_name"
            withheld.append(rec["id"])

    # --- findings
    findings = []
    for ref, ks in claims_of.items():
        subject = gid(ref)
        if subject is None:
            continue
        for k in ks:
            srcs = []
            for e in k["evidence"]:
                s = cand["sources"][e["source_id"]]
                srcs.append({"url": e["url"], "title": (s.get("citation") or s["url"])[:300], "kind": s["kind"],
                             "locator": e.get("part") or "excerpt", "quote_sha256": sha(e["quote"]),
                             "check": "quote verbatim in source text (producer script)"})
            fid = "FND-" + k["provisional_id"]
            findings.append({"id": fid, "provisional_id": k["provisional_id"], "subject": subject, "related": None,
                             "statement": k["statement"], "evidence": [], "scientific_sources": srcs,
                             "review_level": LEVEL, "provisional": True, "record_origin": ORIGIN, "source_batch": BATCH,
                             "scientific_review": {"reviewer": REVIEWER, "scope": "excerpt_support",
                                                   "verdict": "producer_checked", "independent": False}})
            byid[subject].setdefault("findings", []).append(fid)
    core["scientific_findings"].extend(findings)
    stmt = {f["id"]: f["statement"] for f in findings}
    nodesc = []
    for ref in new:
        rec = byid[ids[ref]]
        picks = pick_description(rec["label"]["en"], [stmt[f] for f in rec["findings"]])
        if picks:
            rec["description_findings"] = [rec["findings"][i] for i in picks]
        else:
            nodesc.append(rec["id"])

    # --- relationships
    sem = load(DATA / "vocabulary.json").get("relationship_semantics", {})
    ctype = {c["id"]: c["type"] for c in core["concepts"]}
    sym = {t for t, v in sem.items() if v.get("symmetric")}
    seen = {(x["from"], x["to"], x["type"]) for x in core["relationships"]}
    rels, held = [], []
    for rel in cand["relationships"]:
        a, b = gid(rel["from"]), gid(rel["to"])
        why = None
        if not rel["verification"]["ok"]:
            why = "not-verified"
        elif a is None or b is None:
            why = "endpoint-dropped-or-missing"
        elif a == b:
            why = "self-link"
        else:
            spec = sem.get(rel["type"])
            if spec:
                ok = ctype[a] in spec["domain"] and ctype[b] in spec["range"] or (
                    spec.get("symmetric") and ctype[b] in spec["domain"] and ctype[a] in spec["range"])
                why = "relationship-domain-range" if not ok else "relationship-evidence-required" if spec.get("requires_evidence") else None
            if not why and ((a, b, rel["type"]) in seen or (rel["type"] in sym and (b, a, rel["type"]) in seen)):
                why = "duplicate-relationship"
        if why:
            held.append({"ref": rel["provisional_id"], "from": rel["from"], "to": rel["to"], "type": rel["type"], "reason": why})
            continue
        seen.add((a, b, rel["type"]))
        max_r += 1
        rels.append({"id": f"R{max_r:06d}", "provisional_id": rel["provisional_id"], "from": a, "to": b, "type": rel["type"],
                     "evidence": [], "origin": "supplemental", "scientific_status": "pending", "strength": None,
                     "visibility": "provisional", "justification": rel.get("reading", ""),
                     "external_evidence": [{"url": e["url"], "quote_sha256": sha(e["quote"]),
                                            "kind": cand["sources"][e["source_id"]]["kind"]} for e in rel["evidence"]],
                     "review_level": LEVEL, "provisional": True, "record_origin": ORIGIN, "source_batch": BATCH})
    core["relationships"].extend(rels)

    # --- taxonomy
    def resolve(spec, newh):
        kind, _, name = spec.partition(":")
        if kind == "C":
            return one(labels, name, "concept target")
        if kind == "H":
            return one(hlabels, name, "heading target")
        return newh[name]
    newh = {k: f"NAV-lbl-{k.replace('_', '-')}" for k in NEW_HEADINGS}
    for key, (label, parent) in NEW_HEADINGS.items():
        if label in hlabels or label in labels:
            raise SystemExit(f"heading label {label} already used")
        hid = newh[key]
        headings[hid] = {"id": hid, "label": {"en": label, "th": None}, "parent": resolve(parent, newh), "members": [],
                         "origin": TAX_ORIGIN, "status": "provisional", "label_th_status": "missing"}
    def concept_home(x):
        while x in headings:
            x = headings[x]["parent"]
        return x
    nav = core["navigation"]
    for ref, c in new.items():
        target = resolve(PLACE[c["final"]], newh)
        cid = ids[ref]
        nav.append({"parent": concept_home(target), "child": cid, "origin": TAX_ORIGIN})
        if target in headings:
            headings[target]["members"].append(cid)
    core["headings"] = list(headings.values())
    # a heading holding members must not leave them listed twice, and no heading may end up with under two children
    for h in headings.values():
        h["members"] = list(dict.fromkeys(h["members"]))
        if h["id"] in newh.values() and len(h["members"]) + sum(x["parent"] == h["id"] for x in headings.values()) < 2:
            raise SystemExit(f"{h['label']['en']} has fewer than two children")
    # Pacific plate joins the new Major plates heading (its navigation parent, Lithospheric plate, is unchanged)
    if "major_plates" in newh:
        headings[newh["major_plates"]]["members"].insert(0, one(labels, "Pacific plate", "concept"))

    primary = {m["concept_id"]: m["category_id"] for m in core["memberships"] if m["role"] == "primary"}
    clusters = {x["concept_id"]: x["cluster_id"] for x in core["spatial_memberships"]}
    up = {n["child"]: n["parent"] for n in nav}
    def anchor(c, table):
        x = c
        while x not in table:
            x = up[x]
        return table[x]
    for ref in new:
        c = ids[ref]
        core["memberships"].append({"concept_id": c, "category_id": anchor(c, primary), "role": "primary", "origin": TAX_ORIGIN})
        core["spatial_memberships"].append({"concept_id": c, "cluster_id": anchor(c, clusters), "placement": "provisional"})

    # --- the 10-children rule: members plus sub-headings of a heading, direct children plus headings of a concept
    in_heading = {m for h in headings.values() for m in h["members"]}
    sub = Counter(h["parent"] for h in headings.values())
    over = []
    for h in headings.values():
        if len(h["members"]) + sub[h["id"]] > 10:
            over.append((h["label"]["en"], len(h["members"]) + sub[h["id"]]))
    kids = Counter(n["parent"] for n in nav if n["child"] not in in_heading)
    for p in set(kids) | set(sub):
        if p not in headings and kids[p] + sub[p] > 10 and p not in {"G000027", "G000038", "G000048", "G000054", "G000062", "G000067"}:
            over.append((byid[p]["label"]["en"], kids[p] + sub[p]))
    stats = {"concepts": len(new), "first_id": ids[next(iter(ids))], "last_id": ids[list(ids)[-1]],
             "findings": len(findings), "relationships": len(rels), "held_links": dict(Counter(x["reason"] for x in held)),
             "dropped_labels": dropped, "merged": {ref_label[r]: t for r, t in merged.items()},
             "renamed": {k: v for k, v in RENAME.items()}, "new_headings": len(NEW_HEADINGS),
             "withheld_thai_names": len(withheld), "without_description_pick": len(nodesc),
             "parents_over_10": over}
    mapping = {"concepts": {r: ids[r] for r in new}, "relationships": {x["provisional_id"]: x["id"] for x in rels},
               "findings": {f["provisional_id"]: f["id"] for f in findings}, "held_links": held,
               "withheld_thai_names": withheld, "merged_into": {ref_label[r]: t for r, t in merged.items()},
               "dropped": DROP, "no_description_pick": nodesc}
    return core, mapping, stats


def write(core, mapping, stats):
    manifest = load(DATA / "manifest.json")
    for key, name in manifest["files"].items():
        (DATA / name).write_text(json.dumps(core[key], ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "id-reservations.json").write_text(json.dumps({"concepts": mapping["concepts"]}, indent=1) + "\n")
    (OUT / "id-mapping.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    (OUT / "summary.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1) + "\n", encoding="utf8")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--apply", action="store_true")
    args = cli.parse_args(argv)
    core, mapping, stats = build()
    print(json.dumps(stats, ensure_ascii=False, indent=1))
    if stats["parents_over_10"]:
        raise SystemExit("parents with more than 10 children")
    if args.apply:
        write(core, mapping, stats)
        print("written")


if __name__ == "__main__":
    main()
