"""Filter mined and Wikipedia-redirect names into alias proposals, and optionally apply them to Core. $0.

Inputs (all optional): 03_Atlas_Core/proposals/aliases/mined.json (mine_aliases.py), redirects-raw.json (fetch_redirects.py).
Rules, in order. A name is dropped when it:
  - equals the concept's own label/alias, or the label/alias of a different concept (never take over a concept's name);
  - is claimed by two concepts at once (ambiguous);
  - is a section redirect, a list, a year, a disambiguation, contains "?" or "/", or is longer than 4 words or 40 chars;
  - differs from the label only by case, punctuation, or a trailing parenthetical qualifier;
  - is a plain plural or singular of the label.
At most 8 per concept (shortest first). Every kept name is status "provisional".
Output: 03_Atlas_Core/proposals/aliases/candidates.json.
--apply: appends kept names to concepts[].aliases (adds the label first when aliases is empty) and records provenance in
03_Atlas_Core/ingestion/aliases/alias-provenance.json. Idempotent: a second run adds nothing.
Usage: python -B -X utf8 08_Tools/aliases/build_aliases.py [--apply]
"""
import argparse, json, re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROP = ROOT / "03_Atlas_Core/proposals/aliases"
PROV = ROOT / "03_Atlas_Core/ingestion/aliases/alias-provenance.json"
CONCEPTS = ROOT / "03_Atlas_Core/data/concepts.json"
JUNK = re.compile(r"^(?:list of|lists of|index of|outline of|glossary of|timeline of)\b|\b(?:disambiguation|\d{3,4})\b|[?/:<>\[\]{}|]|^\W|\bwikipedia\b", re.I)


def fold(s):
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s.casefold())).strip()


def stem(f):
    return re.sub(r"(?:ies|es|s)$", "", f)


def nice(name):
    return name.strip()


def compute(cap=8, names_only_from=None):
    """Return (proposals, drops, concepts-by-id). cap=None keeps every filtered name."""
    concepts = json.loads(CONCEPTS.read_text(encoding="utf-8"))
    taken = defaultdict(set)  # folded name -> concepts that own it as label/alias
    for c in concepts:
        taken[fold(c["label"]["en"])].add(c["id"])
        for al in c.get("aliases", []): taken[fold(al)].add(c["id"])
    raw = defaultdict(list)  # concept -> [(name, source)]
    mined = PROP / "mined.json"
    if mined.exists() and names_only_from != "wikipedia_redirect":
        for p in json.loads(mined.read_text(encoding="utf-8"))["proposals"]: raw[p["concept"]].append((p["alias"], "own_description"))
    red = PROP / "redirects-raw.json"
    if red.exists():
        for cid, names in json.loads(red.read_text(encoding="utf-8"))["redirects"].items():
            for n in names: raw[cid].append((n, "wikipedia_redirect"))
    by = {c["id"]: c for c in concepts}
    claims = defaultdict(set)
    cand = defaultdict(dict)
    drops = defaultdict(int)
    for cid, items in raw.items():
        c = by.get(cid)
        if not c: continue
        label = c["label"]["en"]; fl = fold(label); base = fold(re.sub(r"\s*\([^)]*\)\s*$", "", label))
        own = {fold(x) for x in c.get("aliases", [])}
        if names_only_from:  # judge mode: names already applied from this source are not "already aliases"
            own = {f for f in own if f not in prov_names(cid)}
        for name, src in items:
            name = nice(name); f = fold(name)
            if not f or JUNK.search(name) or len(name) > 40 or len(name.split()) > 4: drops["shape"] += 1; continue
            if f in (fl, base) or stem(f) in (stem(fl), stem(base)): drops["same_as_label"] += 1; continue
            if f in own: drops["already_alias"] += 1; continue
            if taken.get(f, set()) - {cid}: drops["other_concept_name"] += 1; continue
            cand[cid].setdefault(f, (name, src)); claims[f].add(cid)
    out = []
    for cid, d in cand.items():
        kept = [(nm, s) for f, (nm, s) in d.items() if len(claims[f]) == 1]
        drops["ambiguous"] += len(d) - len(kept)
        kept.sort(key=lambda x: (len(x[0]), x[0]))
        lim = kept if cap is None else kept[:cap]
        for nm, s in lim:
            out.append({"concept": cid, "label": by[cid]["label"]["en"], "alias": nm, "source": s, "status": "provisional"})
        if cap is not None: drops["over_cap"] += max(0, len(kept) - cap)
    out.sort(key=lambda x: (x["concept"], x["alias"]))
    return out, dict(drops), by


_PROV = None


def prov_names(cid):
    """Folded names that earlier runs added to this concept from Wikipedia redirects (so a rerun can judge them again)."""
    global _PROV
    if _PROV is None:
        _PROV = defaultdict(set)
        if PROV.exists():
            for p in json.loads(PROV.read_text(encoding="utf-8"))["aliases"]:
                if p["source"] == "wikipedia_redirect": _PROV[p["concept"]].add(fold(p["alias"]))
    return _PROV[cid]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--apply", action="store_true"); a = ap.parse_args()
    out, drops, by = compute(8)
    n = len(out)
    PROP.mkdir(parents=True, exist_ok=True)
    (PROP / "candidates.json").write_text(json.dumps({"proposals": out, "dropped": drops}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(n, "candidates for", len({o['concept'] for o in out}), "concepts; dropped", drops)
    if a.apply:
        concepts = list(by.values())
        prov = json.loads(PROV.read_text(encoding="utf-8")) if PROV.exists() else {"status_note": "Provisional alias names for search; not reviewed.", "aliases": []}
        have = {(p["concept"], fold(p["alias"])) for p in prov["aliases"]}
        added = 0
        for o in out:
            c = by[o["concept"]]
            if (o["concept"], fold(o["alias"])) in have: continue
            if not c.get("aliases"): c["aliases"] = [c["label"]["en"]]
            c["aliases"].append(o["alias"]); prov["aliases"].append({k: o[k] for k in ("concept", "alias", "source", "status")}); added += 1
        if added:
            CONCEPTS.write_text(json.dumps(concepts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            PROV.parent.mkdir(parents=True, exist_ok=True)
            PROV.write_text(json.dumps(prov, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("applied", added)


if __name__ == "__main__":
    main()
