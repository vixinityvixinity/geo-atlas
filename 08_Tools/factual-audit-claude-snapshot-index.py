"""Write 08_Tools/factual-audit-claude-snapshot-index.json: every snapshot under 08_Tools/atlas-snapshots with
claim/finding counts, parent version, producing batch, status (active/inactive) and hashes. Read-only on snapshots.
Usage: factual-audit-claude-snapshot-index.py"""
import hashlib, json
from pathlib import Path

T = Path(__file__).resolve().parent
SNAPS = T / "atlas-snapshots"


def load(p):
    return json.loads(Path(p).read_text("utf-8-sig"))


def count(d, name):
    p = d / f"{name}.json"
    if not p.exists():
        return None
    x = load(p)
    if isinstance(x, dict):
        for k in (name, "items", "records"):
            if isinstance(x.get(k), list):
                return len(x[k])
        return len(x)
    return len(x)


current = load(SNAPS / "CURRENT.json")["version"]
made = {}
for f in sorted(T.glob("factual-audit-claude-*.delivery.json")):
    d = load(f)
    v = d.get("new_version") or (d.get("run") or {}).get("snapshot")
    if v:
        made[Path(str(v)).name] = {"batch": d.get("batch"), "parent": d.get("previous_version"),
                                   "delivered": d.get("date"), "activated_at_delivery": d.get("activated")}
rows = []
for d in sorted(p for p in SNAPS.iterdir() if p.is_dir()):
    files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.glob("*.json"))}
    tree = hashlib.sha256("".join(f"{k}:{v}\n" for k, v in files.items()).encode()).hexdigest()
    m = made.get(d.name, {})
    rows.append({"version": d.name, "status": "active" if d.name == current else "inactive",
                 "claims": count(d, "claims"), "scientific_findings": count(d, "scientific_findings"),
                 "parent": m.get("parent"), "batch": m.get("batch"), "delivered": m.get("delivered"),
                 "activated_at_delivery": m.get("activated_at_delivery"),
                 "tree_sha256": tree, "file_sha256": files})
rows.sort(key=lambda r: (r["delivered"] or "", r["version"]))
out = {"generated_from": "08_Tools/atlas-snapshots", "current": current, "count": len(rows),
       "note": "Snapshots are immutable and none are deleted. parent/batch are known for Fact Audit Claude deliveries; "
               "null means produced outside this workflow.",
       "snapshots": rows}
(T / "factual-audit-claude-snapshot-index.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(json.dumps({"count": len(rows), "current": current,
                  "unknown_parent": [r["version"][:14] for r in rows if not r["parent"]]}))
