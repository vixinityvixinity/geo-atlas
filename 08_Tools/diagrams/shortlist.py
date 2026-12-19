#!/usr/bin/env python3
"""Deterministic shortlist of Core concepts most likely to need a visual.

Usage: python3 shortlist.py [--top 600] [--out 03_Atlas_Core/visuals/audit/shortlist.json]
No model calls. Score = centrality + branch-head + evidence + visual-affinity of type
+ syllabus proxy (concept appears in gapfill-01 syllabus audit candidate).
"""
import argparse, collections, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
D = ROOT / "03_Atlas_Core" / "data"
# types whose concepts are typically spatial/process/structural (diagram-friendly)
AFFINITY = {"process": 1.0, "mechanism": 1.0, "landform": 1.0, "system": 0.9, "phenomenon": 0.8,
            "model": 0.9, "theory": 0.6, "classification": 0.6, "deposit": 0.7, "material": 0.4,
            "property": 0.4, "environment": 0.5, "technique": 0.4, "region": 0.3, "variable": 0.3,
            "concept": 0.4, "event": 0.5, "index": 0.2, "entity": 0.2, "discipline": 0.0}


def load(n):
    return json.load(open(D / f"{n}.json", encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=600)
    ap.add_argument("--out", default=str(ROOT / "03_Atlas_Core" / "visuals" / "audit" / "shortlist.json"))
    a = ap.parse_args()
    concepts = load("concepts")
    rels = load("relationships")
    nav = load("navigation")
    findings = load("scientific_findings")
    assets = load("assets")
    label = {c["id"]: c["label"]["en"] for c in concepts}
    deg = collections.Counter()
    nb = collections.defaultdict(list)
    for r in rels:
        deg[r["from"]] += 1; deg[r["to"]] += 1
        nb[r["from"]].append((r["type"], r["to"])); nb[r["to"]].append((r["type"], r["from"]))
    kids = collections.Counter(n["parent"] for n in nav)
    parent = {n["child"]: n["parent"] for n in nav}
    fcount = collections.Counter()
    rows = findings if isinstance(findings, list) else findings.get("findings", [])
    for f in rows:
        for k in ("concept_id", "subject", "concept"):
            if isinstance(f, dict) and f.get(k):
                fcount[f[k]] += 1; break
    has_asset = {n for x in assets for n in x.get("nodes", [])}
    syl = set()
    try:
        g = json.load(open(ROOT / "03_Atlas_Core/proposals/gapfill-01/candidate.json", encoding="utf-8"))
        names = {(c.get("label", {}).get("en") if isinstance(c.get("label"), dict) else c.get("label") or c.get("name") or "").lower()
                 for c in g.get("concepts", [])}
        syl = {c["id"] for c in concepts if c["label"]["en"].lower() in names}
    except Exception as e:
        print("syllabus proxy unavailable:", e, file=sys.stderr)
    mx = max(deg.values()) or 1
    mk = max(kids.values()) or 1
    out = []
    for c in concepts:
        i = c["id"]
        s = (3.0 * deg[i] / mx + 2.0 * kids[i] / mk + 1.0 * min(fcount[i], 10) / 10
             + 2.0 * AFFINITY.get(c["type"], 0.3) + (1.5 if i in syl else 0))
        out.append((s, i, c))
    out.sort(key=lambda t: (-t[0], t[1]))
    res = []
    for s, i, c in out[: a.top]:
        d = (c.get("description") or {}).get("en") or c.get("summary") or ""
        res.append({"id": i, "label": label[i], "type": c["type"], "score": round(s, 3),
                    "degree": deg[i], "children": kids[i], "claims": fcount[i], "syllabus_proxy": i in syl,
                    "has_asset": i in has_asset, "parent": label.get(parent.get(i), None),
                    "summary": c.get("summary"), "description": d[:500],
                    "neighbors": [f"{t}:{label.get(o, o)}" for t, o in nb[i][:8]]})
    p = pathlib.Path(a.out); p.parent.mkdir(parents=True, exist_ok=True)
    json.dump({"schema": "tgeo-diagram-shortlist-0.1", "core_concepts": len(concepts), "items": res}, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"wrote {len(res)} of {len(concepts)} to {p}; syllabus proxy hits {len(syl)}")
    for r in res[:25]:
        print(r["score"], r["id"], r["type"], r["label"])


main()
