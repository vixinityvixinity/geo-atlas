"""Apply 03_Atlas_Core/taxonomy/split-headings.json. Idempotent; standard library only.

core_headings -> Core headings.json; the parent heading gives up its members.
overlay_categories -> taxonomy/overlay.json categories + primary moves.
reparent -> overlay primary moves for single concepts; dissolve -> remove overlay categories whose members were reparented.
Usage: split_headings.py [--check]
"""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "03_Atlas_Core" / "data" / "headings.json"
OVERLAY = ROOT / "03_Atlas_Core" / "taxonomy" / "overlay.json"
SPEC = ROOT / "03_Atlas_Core" / "taxonomy" / "split-headings.json"


def rd(p):
    return json.loads(p.read_text(encoding="utf-8"))


def wr(p, o, indent=2):
    p.write_text(json.dumps(o, ensure_ascii=False, indent=indent) + "\n", encoding="utf-8", newline="\n")


def apply():
    spec, heads, ov = rd(SPEC), rd(CORE), rd(OVERLAY)
    by = {h["id"]: h for h in heads}
    for g in spec["core_headings"]:
        hid = "NAV-N-" + hashlib.sha1(f"split|{g['parent']}|{g['label']['en']}".encode()).hexdigest()[:10]
        if g["parent"] not in by:
            continue  # parent heading was removed by the heading review; its split children already live in Core
        if hid not in by:
            h = {"id": hid, "label": g["label"], "parent": g["parent"], "members": list(g["members"]),
                 "origin": "split_headings", "status": "provisional", "label_th_status": "unverified"}
            heads.append(h); by[hid] = h
        par = by[g["parent"]]
        par["members"] = [m for m in par["members"] if m not in g["members"]]
    p2g = {m["provisional"]: m["permanent"] for m in rd(ROOT / "03_Atlas_Core" / "ingestion" / "combined" / "id-mapping.json")["concepts"]}
    cats = {c["id"] for c in ov["categories"]}
    moved = {m["ref"] for m in ov["moves"]}
    for g in spec["overlay_categories"]:
        if g["id"] not in cats:
            ov["categories"].append({"id": g["id"], "label": g["label"], "parent": g["parent"], "basis": "split",
                                     "note": g["basis"], "status": "provisional", "label_th_status": "unverified"})
        for m in g["members"]:
            old = next((x for x in ov["moves"] if p2g.get(x["ref"], x["ref"]) == m), None)
            if old:
                old["parent"], old["basis"], old["note"] = g["id"], "split", g["basis"]
            else:
                ov["moves"].append({"ref": m, "label": g.get("labels", {}).get(m, ""), "parent": g["id"], "basis": "split", "note": g["basis"]})
    for r in spec.get("reparent", []):  # a concept moves to a nearer parent (overlay primary move)
        old = next((x for x in ov["moves"] if p2g.get(x["ref"], x["ref"]) == r["ref"]), None)
        if old:
            old["parent"], old["basis"], old["note"] = r["parent"], "reparent", r["note"]
        else:
            ov["moves"].append({"ref": r["ref"], "label": r["label"], "parent": r["parent"], "basis": "reparent", "note": r["note"]})
    for cid in spec.get("dissolve", []):  # a heading that only bundled unrelated concepts is removed; its members must have moved on
        if any(x["parent"] == cid for x in ov["moves"]):
            raise SystemExit(f"cannot dissolve {cid}: moves still point at it")
        ov["categories"] = [c for c in ov["categories"] if c["id"] != cid]
    return heads, ov


def main():
    heads, ov = apply()
    if "--check" in sys.argv:
        if rd(CORE) != heads or rd(OVERLAY) != ov:
            raise SystemExit("stale: run split_headings.py")
        print("ok"); return
    wr(CORE, heads); wr(OVERLAY, ov, 1); print("written")


if __name__ == "__main__":
    main()
