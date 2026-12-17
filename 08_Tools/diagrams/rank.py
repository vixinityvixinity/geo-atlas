#!/usr/bin/env python3
"""Merge shortlist + classified.jsonl into the ranked audit (audit/ranked.json, audit/RANKED.md). No model calls."""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]; AUD = ROOT / "03_Atlas_Core" / "visuals" / "audit"
sl = {i["id"]: i for i in json.load(open(AUD / "shortlist.json", encoding="utf-8"))["items"]}
cl = {}
for l in open(AUD / "classified.jsonl", encoding="utf-8"):
    r = json.loads(l); cl[r["id"]] = r
W = {"high": 3, "medium": 2, "low": 1, "none": 0}
rows = []
for i, c in cl.items():
    if i not in sl: continue
    s = sl[i]; v = W.get(c.get("need"), 0)
    rank = v * 10 + int(c.get("priority", 0)) * 2 + s["score"] - 0.5 * int(c.get("difficulty", 3))
    rows.append({**{k: s[k] for k in ("id", "label", "type", "score", "degree", "has_asset")}, **c, "rank": round(rank, 2)})
rows.sort(key=lambda r: -r["rank"])
json.dump(rows, open(AUD / "ranked.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
import collections
cnt = collections.Counter(r["need"] for r in rows); vt = collections.Counter(r["visual_type"] for r in rows if r["need"] in ("high", "medium"))
md = ["# Diagram need audit", "", f"Classified {len(rows)} of {len(sl)} shortlisted. Need: {dict(cnt)}.", f"Visual types (high+medium): {dict(vt)}.", "",
      "| # | ID | Concept | Need | Type | Pri | Diff | Shows |", "|--|--|--|--|--|--|--|--|"]
for n, r in enumerate(rows[:150], 1):
    md.append(f"| {n} | {r['id']} | {r['label']} | {r['need']} | {r['visual_type']} | {r['priority']} | {r['difficulty']} | {r['shows']} |")
open(AUD / "RANKED.md", "w", encoding="utf-8").write("\n".join(md) + "\n"); print("\n".join(md[:8]))
