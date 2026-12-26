#!/usr/bin/env python3
"""Where do diagrams help most and where are they missing? Deterministic, no network, no model.

  python3 coverage.py [--out 03_Atlas_Core/visuals/audit/COVERAGE.md]
Reads audit/ranked.json (need per concept), links/reverse_index.json (diagrams that list the concept) and
data/categories.json + memberships.json (primary category -> top-level branch). A concept counts as covered only
when a diagram lists it (subject role, as built by links.py). Output: per-branch table and the uncovered
high-need list, written to COVERAGE.md and coverage.json.
"""
import argparse, collections, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
V = ROOT / "03_Atlas_Core/visuals"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(V / "audit/COVERAGE.md")); a = ap.parse_args()
    rk = json.load(open(V / "audit/ranked.json", encoding="utf-8"))
    ri = json.load(open(V / "links/reverse_index.json", encoding="utf-8"))
    cats = {c["id"]: c for c in json.load(open(ROOT / "03_Atlas_Core/data/categories.json", encoding="utf-8"))}
    prim = {}
    for m in json.load(open(ROOT / "03_Atlas_Core/data/memberships.json", encoding="utf-8")):
        if m["role"] == "primary": prim.setdefault(m["concept_id"], m["category_id"])

    def top(cid):
        seen = set()
        while cid in cats and cats[cid]["parents"] and cid not in seen:
            seen.add(cid); cid = cats[cid]["parents"][0]
        return cats.get(cid, {}).get("label", "(no category)")

    rows = collections.defaultdict(lambda: collections.Counter()); gaps = collections.defaultdict(list)
    for r in rk:
        b = top(prim.get(r["id"]))
        for lvl in ("high", "medium"):
            if r["need"] == lvl:
                rows[b][lvl] += 1; rows[b][lvl + "_covered"] += r["id"] in ri
        if r["need"] == "high" and r["id"] not in ri:
            gaps[b].append((r["id"], r["label"], r["visual_type"], r["shows"]))
    L = ["# Diagram coverage by branch", "", "High/medium = need from the Haiku audit of the top 800 concepts. Covered = a diagram lists the concept.", "",
         "| Branch | High need | covered | Medium need | covered |", "|--|--|--|--|--|"]
    for b, c in sorted(rows.items(), key=lambda kv: -kv[1]["high"]):
        L.append(f"| {b} | {c['high']} | {c['high_covered']} | {c['medium']} | {c['medium_covered']} |")
    L += ["", "## Uncovered high-need concepts", ""]
    for b in sorted(gaps, key=lambda b: -len(gaps[b])):
        L.append(f"### {b} ({len(gaps[b])})")
        L += [f"- {i} {n}: {t}. {s}" for i, n, t, s in gaps[b]]
        L.append("")
    pathlib.Path(a.out).write_text("\n".join(L), encoding="utf-8")
    json.dump({b: dict(c) for b, c in rows.items()}, open(pathlib.Path(a.out).with_suffix(".json"), "w"), indent=1)
    print("\n".join(L[:14]))


if __name__ == "__main__":
    main()
