#!/usr/bin/env python3
"""Link still-unlinked diagram labels to concepts added later (e.g. the provisional label-fill concepts). No model calls.

  python link_new.py propose    # exact name/alias match of unlinked labels (matches.jsonl) to Core concepts
                                #  -> annotate/new-concept-links.json (all diagrams)
                                #  -> status "proposed" parts appended to links/VIS-*.json of already accepted diagrams
                                #     (proposed parts are validated but not shown on the site)
  python link_new.py promote [--diagram VIS-A001 ...]   # proposed -> accepted (owner OK), then links.py build
  --since G004166   only concepts with id >= this (default: any concept)
Labels of diagrams the owner has not accepted yet are only listed in new-concept-links.json; review them on review.html.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import annotate as A  # noqa: E402
import links as L  # noqa: E402

OUT = A.VIS / "annotate"
PAD = 0.006


def propose(a):
    core = A.Core()
    accepted = A.read_json(OUT / "accepted.json")
    rows = {r["key"]: r for r in A.jsonl(OUT / "matches.jsonl") if not r.get("dry")}
    inputs = {i["key"]: i for i in A.read_json(OUT / "inputs.json")["items"]}
    report, added = [], 0
    for key, r in rows.items():
        hits = []
        for p in r["parts"]:
            if p["concept"]:
                continue
            cid = core.exact(p["meaning"]) or core.exact(p["text"])
            if cid and cid >= a.since:
                hits.append((p, cid))
        if not hits:
            continue
        vid = accepted.get(key)
        entry = {"key": key, "diagram": vid, "title": inputs[key]["title"],
                 "labels": [{"text": p["text"], "concept": c, "concept_name": core.name(c)} for p, c in hits]}
        if vid:
            path = L.LINKS / (vid + ".json")
            doc = json.loads(path.read_text("utf-8"))
            boxes = {tuple(map(lambda v: round(v, 3), (p["region"]["norm_polygon"][0] + p["region"]["norm_polygon"][2]))) for p in doc["parts"] if "norm_polygon" in p["region"]}
            taken = {p["part"] for p in doc["parts"]}
            n = 0
            for p, cid in hits:
                x0, y0, x1, y1 = p["box"]
                x0, y0, x1, y1 = max(0, x0 - PAD), max(0, y0 - PAD), min(1, x1 + PAD), min(1, y1 + PAD)
                if (round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)) in boxes:
                    continue
                if any(q.get("label_en") == p["meaning"][:80] and q.get("concept") == cid for q in doc["parts"]):
                    continue
                doc["parts"].append({"part": A.slug(p["meaning"], taken), "label_en": p["meaning"][:80],
                                     "region": {"norm_polygon": [[round(x0, 4), round(y0, 4)], [round(x1, 4), round(y0, 4)],
                                                                 [round(x1, 4), round(y1, 4)], [round(x0, 4), round(y1, 4)]]},
                                     "method": "label_match", "concept": cid, "caption_en": core.caption(cid), "status": "proposed"})
                n += 1
            if n:
                path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", "utf-8")
            added += n
            entry["added_as_proposed"] = n
        report.append(entry)
    (OUT / "new-concept-links.json").write_text(json.dumps(
        {"schema": "tgeo-new-concept-links-0.1", "status": "proposed_provisional", "since": a.since, "diagrams": report},
        indent=1, ensure_ascii=False) + "\n", "utf-8")
    tot = sum(len(e["labels"]) for e in report)
    on_acc = sum(len(e["labels"]) for e in report if e["diagram"])
    print("%d labels match a concept in %d diagrams; %d in accepted diagrams (%d new proposed parts written), %d in diagrams not yet accepted"
          % (tot, len(report), on_acc, added, tot - on_acc))


def promote(a):
    n = 0
    for path in sorted(L.LINKS.glob("VIS-*.json")):
        doc = json.loads(path.read_text("utf-8"))
        if a.diagram and doc["diagram"] not in a.diagram:
            continue
        for p in doc["parts"]:
            if p["status"] == "proposed":
                p["status"], n = "accepted", n + 1
        path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", "utf-8")
    print(n, "parts accepted")
    lists = L.load_lists()
    errors, _ = L.validate(lists, L.load_core())
    for e in errors:
        print("error", e)
    if errors:
        raise SystemExit(1)
    L.build(lists, L.load_core())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["propose", "promote"])
    ap.add_argument("--since", default="")
    ap.add_argument("--diagram", nargs="*")
    a = ap.parse_args()
    {"propose": propose, "promote": promote}[a.step](a)


if __name__ == "__main__":
    main()
