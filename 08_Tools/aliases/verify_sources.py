"""Accept a synonym only when an independent source names it for the same concept. $0, deterministic, idempotent.

Inputs: sources-raw.json (fetch_sources.py), the model suggestions (aliases-judge/suggestions.json, optional), concepts.json.
Evidence per name: "wikipedia_lead" (bold in the concept's article opening) or "wikidata" (also-known-as alias of the article's item).
A name is kept when it is evidenced AND it is not the label/alias of the concept, not another concept's label/alias, not claimed by
two concepts, passes the shape filter of build_aliases, and is not a short all-capital abbreviation (kept apart as "abbreviations").
Output: 03_Atlas_Core/proposals/aliases-sources/accepted.json  {accepted:[{concept,label,alias,evidence:[..],suggested_by_model}],
        unconfirmed_suggestions:[...], abbreviations:[...], stats:{}}.
--apply adds accepted names to concepts[].aliases and 03_Atlas_Core/ingestion/aliases/alias-provenance.json (source
"synonym_source_confirmed", status "provisional"), refreshes the 05_Renderer copy. Usage:
python -I -B -X utf8 08_Tools/aliases/verify_sources.py [--apply]
"""
import argparse, json, re, shutil, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_aliases as B  # noqa: E402

ROOT = B.ROOT
SRC = ROOT / "03_Atlas_Core/proposals/aliases-sources"
ABBR = re.compile(r"^[A-Z0-9][A-Za-z0-9.\-]{0,3}$")


def inflection(f):
    """Plural/singular and -es/-ies variants of a folded name, so 'loesses' or 'landslides' count as the label itself."""
    out = {f}
    if f.endswith("ies"): out.add(f[:-3] + "y")
    if f.endswith("es"): out.add(f[:-2])
    if f.endswith("s"): out.add(f[:-1])
    out |= {f + "s", f + "es"}
    if f.endswith("y"): out.add(f[:-1] + "ies")
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--apply", action="store_true"); a = ap.parse_args()
    raw = json.loads((SRC / "sources-raw.json").read_text(encoding="utf-8"))
    concepts = json.loads(B.CONCEPTS.read_text(encoding="utf-8")); by = {c["id"]: c for c in concepts}
    sug_f = ROOT / "03_Atlas_Core/proposals/aliases-judge/suggestions.json"
    sugg = defaultdict(list)
    if sug_f.exists():
        for s in json.loads(sug_f.read_text(encoding="utf-8")): sugg[s["concept"]] += s["suggest"]
    taken = defaultdict(set)
    for c in concepts:
        taken[B.fold(c["label"]["en"])].add(c["id"])
        for al in c.get("aliases", []): taken[B.fold(al)].add(c["id"])
    taken_sq = defaultdict(set)  # names with spaces removed ('wind rose' ~ 'windrose', 'geo id' ~ 'geoid')
    for f, ids in taken.items(): taken_sq[f.replace(" ", "")] |= ids
    ev = defaultdict(lambda: defaultdict(set))  # concept -> folded name -> {display:set, evidence:set}
    disp = defaultdict(dict)
    for cid, title in raw["by_concept"].items():
        r = raw["pages"].get(title)
        if not r or cid not in by: continue
        for kind, names in (("wikipedia_lead", r["bold"][1:]), ("wikidata", r.get("wikidata") or [])):
            for n in names:
                f = B.fold(n)
                if f: ev[cid][f].add(kind); disp[cid].setdefault(f, n)
    stats = defaultdict(int); cand = defaultdict(dict); claims = defaultdict(set); abbrs = []
    for cid, d in ev.items():
        c = by[cid]; label = c["label"]["en"]; fl = B.fold(label); base = B.fold(re.sub(r"\s*\([^)]*\)\s*$", "", label))
        have = {B.fold(x) for x in c.get("aliases", [])}
        for f, kinds in d.items():
            name = disp[cid][f]
            if not name[:1].isupper() and not name.islower(): pass
            if len(name) > 40 or len(name.split()) > 4 or "," in name or B.JUNK.search(name): stats["shape"] += 1; continue
            if f in (fl, base) or B.stem(f) in (B.stem(fl), B.stem(base)) or inflection(f) & inflection(fl) or inflection(f) & inflection(base):
                stats["same_as_label"] += 1; continue
            if f in have: stats["already_alias"] += 1; continue
            if taken.get(f, set()) - {cid} or taken_sq.get(f.replace(" ", ""), set()) - {cid}: stats["other_concept_name"] += 1; continue
            if ABBR.match(name) and name.upper() == name: abbrs.append({"concept": cid, "label": label, "alias": name, "evidence": sorted(kinds)}); stats["abbreviation"] += 1; continue
            cand[cid][f] = (name, sorted(kinds)); claims[f.replace(" ", "")].add(cid)
    acc, seen_sug = [], set()
    for cid, d in cand.items():
        sf = {B.fold(x) for x in sugg.get(cid, [])}
        for f, (name, kinds) in d.items():
            if len(claims[f.replace(" ", "")]) != 1: stats["ambiguous"] += 1; continue
            acc.append({"concept": cid, "label": by[cid]["label"]["en"], "alias": name, "evidence": kinds, "suggested_by_model": f in sf})
            if f in sf: seen_sug.add((cid, f))
    unconf = [{"concept": cid, "label": by[cid]["label"]["en"], "alias": x} for cid, xs in sugg.items() if cid in by
              for x in xs if (cid, B.fold(x)) not in seen_sug]
    mf = SRC / "manual-sources.json"  # hand-added names backed by a named reference page
    if mf.exists():
        for m in json.loads(mf.read_text(encoding="utf-8"))["names"]:
            cid, f = m["concept"], B.fold(m["alias"])
            if cid in by and not (taken.get(f, set()) - {cid}) and not any(B.fold(x["alias"]) == f and x["concept"] == cid for x in acc):
                acc.append({"concept": cid, "label": by[cid]["label"]["en"], "alias": m["alias"], "evidence": ["reference:" + m["support"]],
                            "suggested_by_model": f in {B.fold(x) for x in sugg.get(cid, [])}, "reference": m["source"]})
    acc.sort(key=lambda x: (x["concept"], x["alias"].casefold()))
    stats.update(accepted=len(acc), concepts=len({x["concept"] for x in acc}), model_suggestions_confirmed=len(seen_sug),
                 model_suggestions_total=sum(len(v) for v in sugg.values()), model_suggestions_unconfirmed=len(unconf),
                 new_names_nobody_suggested=sum(1 for x in acc if not x["suggested_by_model"]))
    (SRC / "accepted.json").write_text(json.dumps({"accepted": acc, "unconfirmed_suggestions": unconf, "abbreviations": abbrs, "stats": dict(stats)},
                                                  indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(dict(stats), indent=1))
    if a.apply:
        prov = json.loads(B.PROV.read_text(encoding="utf-8"))
        have = {(p["concept"], B.fold(p["alias"])) for p in prov["aliases"]}; added = 0
        for o in acc:
            c = by[o["concept"]]
            if (o["concept"], B.fold(o["alias"])) in have or B.fold(o["alias"]) in {B.fold(x) for x in c.get("aliases", [])}: continue
            if not c.get("aliases"): c["aliases"] = [c["label"]["en"]]
            c["aliases"].append(o["alias"])
            prov["aliases"].append({"concept": o["concept"], "alias": o["alias"], "source": "synonym_source_confirmed:" + "+".join(o["evidence"]), "status": "provisional"}); added += 1
        if added:
            B.CONCEPTS.write_text(json.dumps(concepts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            B.PROV.write_text(json.dumps(prov, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            r = ROOT / "05_Renderer/data/concepts.json"
            if r.parent.exists(): shutil.copyfile(B.CONCEPTS, r)
        print("applied", added)


if __name__ == "__main__":
    main()
