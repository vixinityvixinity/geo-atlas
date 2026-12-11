"""Apply 03_Atlas_Core/taxonomy/fold-concepts.json. Idempotent; standard library only.

A folded child concept leaves concepts, navigation, memberships and spatial_memberships; its label (en, th), evidence and
claim ids move to the parent concept; the parent gets the spec summary; id_aliases keeps child id -> parent
(namespace "folded-concept"). Claim records are not edited. Writes 03_Atlas_Core/data and its copies in 04_Website/src/data
and 05_Renderer/data. Usage: fold_concepts.py [--check]
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "03_Atlas_Core" / "taxonomy" / "fold-concepts.json"
DIRS = [ROOT / "03_Atlas_Core" / "data", ROOT / "04_Website" / "src" / "data", ROOT / "05_Renderer" / "data"]
NS = "folded-concept"


def rd(p):
    return json.loads(p.read_text(encoding="utf-8"))


def fold(files, spec):
    """files: name -> list. Returns the changed copy."""
    f = {k: json.loads(json.dumps(v)) for k, v in files.items()}
    by = {c["id"]: c for c in f["concepts"]}
    aliased = {(a["namespace"], a["legacy_id"]) for a in f["id_aliases"]}
    for g in spec["folds"]:
        parent = by[g["parent"]]
        parent["summary"] = g["summary"]
        for cid in g["children"]:
            child = by.get(cid)
            if child is None:
                continue  # already folded
            for key in ("claims", "evidence"):
                for item in child.get(key, []):
                    if item not in parent.setdefault(key, []):
                        parent[key].append(item)
            for label in (child["label"]["en"], child["label"].get("th")):
                if label and label not in parent["aliases"] and label != parent["label"]["en"]:
                    parent["aliases"].append(label)
            if (NS, cid) not in aliased:
                f["id_aliases"].append({"namespace": NS, "legacy_id": cid, "concept_id": g["parent"]})
            f["concepts"] = [c for c in f["concepts"] if c["id"] != cid]
            f["navigation"] = [e for e in f["navigation"] if cid not in (e["parent"], e["child"])]
            for name in ("memberships", "spatial_memberships"):
                f[name] = [m for m in f[name] if m["concept_id"] != cid]
            for r in f["relationships"]:
                if cid in (r.get("from"), r.get("to")):
                    raise SystemExit(f"relationship still uses {cid}")
    return f


def main():
    spec = rd(SPEC)
    stale = False
    for d in DIRS:
        names = [p.stem for p in d.glob("*.json") if p.stem in ("concepts", "id_aliases", "navigation", "memberships", "spatial_memberships", "relationships")]
        if len(names) < 6:
            continue
        files = {n: rd(d / f"{n}.json") for n in names}
        out = fold(files, spec)
        for n in names:
            if out[n] != files[n]:
                stale = True
                if "--check" not in sys.argv:
                    (d / f"{n}.json").write_text(json.dumps(out[n], ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    if "--check" in sys.argv:
        if stale:
            raise SystemExit("stale: run fold_concepts.py")
        print("ok")
    else:
        print("written" if stale else "unchanged")


if __name__ == "__main__":
    main()
