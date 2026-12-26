"""Apply judge verdicts: keep only the Wikipedia redirect aliases the judge kept, list suggestions separately. $0, idempotent.

Reads 03_Atlas_Core/proposals/aliases-judge/verdicts.jsonl. Provisional aliases
with source "wikipedia_redirect" are all removed first (a name survives only if the judge kept it) from concepts.json (and from alias-provenance.json);
kept names are added (max 8 per concept) with source "wikipedia_redirect_judged". Model suggestions are NOT applied: they go to
03_Atlas_Core/proposals/aliases-judge/suggestions.json for review. Also refreshes the 05_Renderer copy of concepts.json.
Usage: python -B -X utf8 08_Tools/aliases/apply_judged.py
"""
import json, shutil
from pathlib import Path
import build_aliases as B

ROOT = B.ROOT


def main():
    vf = ROOT / "03_Atlas_Core/proposals/aliases-judge/verdicts.jsonl"
    verdicts = {}
    for l in vf.read_text(encoding="utf-8").splitlines():
        if l.strip(): v = json.loads(l); verdicts[v["concept"]] = v
    concepts = json.loads(B.CONCEPTS.read_text(encoding="utf-8")); by = {c["id"]: c for c in concepts}
    prov = json.loads(B.PROV.read_text(encoding="utf-8"))
    drop = {(p["concept"], B.fold(p["alias"])) for p in prov["aliases"] if p["source"] == "wikipedia_redirect"}
    removed = 0
    for cid, c in by.items():
        if not c.get("aliases"): continue
        keep = [a for a in c["aliases"] if (cid, B.fold(a)) not in drop]
        removed += len(c["aliases"]) - len(keep); c["aliases"] = keep
    prov["aliases"] = [p for p in prov["aliases"] if p["source"] != "wikipedia_redirect"]
    have = {(p["concept"], B.fold(p["alias"])) for p in prov["aliases"]}
    # names the judge may keep must still pass the filters (not another concept's name, not ambiguous)
    props, _, _ = B.compute(None, names_only_from="wikipedia_redirect")
    allowed = {(p["concept"], B.fold(p["alias"])): p["alias"] for p in props}
    added = 0
    claimed = {}
    for cid, v in verdicts.items():
        n = 0
        for k in v["keep"]:
            f = B.fold(k)
            if (cid, f) not in allowed or (cid, f) in have or n >= 8 or claimed.setdefault(f, cid) != cid: continue
            c = by[cid]
            if not c.get("aliases"): c["aliases"] = [c["label"]["en"]]
            c["aliases"].append(allowed[(cid, f)]); n += 1; added += 1
            prov["aliases"].append({"concept": cid, "alias": allowed[(cid, f)], "source": "wikipedia_redirect_judged", "status": "provisional"})
    B.CONCEPTS.write_text(json.dumps(concepts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    B.PROV.write_text(json.dumps(prov, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    shutil.copyfile(B.CONCEPTS, ROOT / "05_Renderer/data/concepts.json")
    sug = [{"concept": cid, "label": v["label"], "suggest": v["suggest"], "status": "model_suggested"} for cid, v in verdicts.items() if v["suggest"]]
    (vf.parent / "suggestions.json").write_text(json.dumps(sug, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"removed {removed} unjudged redirect aliases, added {added} kept, {len(sug)} concepts with suggestions")


if __name__ == "__main__":
    main()
