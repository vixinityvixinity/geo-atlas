"""Apply the reviewed navigation-heading decisions to Core. Deterministic: no model calls, no network.

  python -B -X utf8 08_Tools/taxonomy/apply_heading_decisions.py            # dry run, prints counts
  python -B -X utf8 08_Tools/taxonomy/apply_heading_decisions.py --write    # rewrites headings/navigation/memberships/spatial

Input: 08_Tools/review/heading-decisions.json (Sonnet verdicts keyed by heading id, plus an `editorial` section:
new navigation headings and placements). Order: rename, move, remove (children promoted to the removed heading's
parent), then editorial headings and placements. Identity decisions (TGN- keys) concern proposals not in Core: skipped.
Idempotent: a second run changes nothing. Every changed heading is marked provisional. Concept ids are never touched.
"""
from collections import Counter
from pathlib import Path
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "03_Atlas_Core" / "data"
DECISIONS = ROOT / "08_Tools" / "review" / "heading-decisions.json"
LOG = ROOT / "03_Atlas_Core" / "taxonomy" / "heading-decisions-applied.json"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def save(p, data):
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sort_key(x):
    return (0, x) if x.startswith("G") else (1, x)


def run(write):
    dec = load(DECISIONS)
    core = {n: load(DATA / f"{n}.json") for n in ("headings", "navigation", "memberships", "spatial_memberships", "concepts")}
    heads = {h["id"]: h for h in core["headings"]}
    cids = {c["id"] for c in core["concepts"]}
    prov = {c["provisional_id"]: c["id"] for c in core["concepts"] if c.get("provisional_id")}
    ref = lambda x: prov.get(x, x)  # noqa: E731
    # primary parent of every node (headings and concepts under headings)
    primary = {h["id"]: h["parent"] for h in heads.values()}
    for h in heads.values():
        for m in h["members"]:
            primary[m] = h["id"]
    log = Counter()
    notes = {"skipped": [], "changed": {}}
    touched = set()

    # 1. model verdicts
    removed = []
    promoted = {}  # concept -> concept parent it was promoted to by a removal
    for hid, r in dec["decisions"].items():
        if hid not in heads:
            log["skipped identity (not in Core)"] += 1
            continue
        v = r["verdict"]
        if v == "rename":
            if heads[hid]["label"]["en"] != r["value"]:
                heads[hid]["label"]["en"] = r["value"]
                heads[hid]["label_th_status"] = "stale_after_rename"
                touched.add(hid)
                log["renamed"] += 1
        elif v == "move":
            if primary[hid] != r["value"]:
                primary[hid] = r["value"]
                touched.add(hid)
                log["moved"] += 1
        elif v == "remove":
            removed.append(hid)
    for hid in removed:
        p = primary[hid]
        for c in [c for c, q in primary.items() if q == hid]:
            primary[c] = p
            if c not in heads and p not in heads:
                promoted[c] = p
            touched.add(p) if p in heads else None
        del primary[hid]
        del heads[hid]
        log["removed"] += 1

    # 2. editorial: new headings, then placements (children join the placement key as primary parent)
    ed = dec.get("editorial", {})
    for nid, label in ed.get("headings", {}).items():
        if nid not in heads:
            heads[nid] = {"id": nid, "label": {"en": label, "th": None}, "parent": None, "members": [],
                          "origin": "heading_review", "status": "provisional", "label_th_status": "missing"}
            primary[nid] = None
            touched.add(nid)
            log["new headings"] += 1
    for parent, spec in ed.get("placements", {}).items():
        parent = ref(parent)
        if parent not in heads and parent not in cids:
            notes["skipped"].append(f"placement parent {parent} unknown")
            continue
        for child in spec["children"]:
            child = ref(child)
            if child not in primary and child not in cids and child not in heads:
                log["placement child not in Core"] += 1
                notes["skipped"].append(f"{child} under {parent}")
                continue
            if primary.get(child) != parent:
                primary[child] = parent
                touched.add(child)
                touched.add(parent)
                log["placed"] += 1

    # 2b. a concept parent pushed over 10 children by promotion: file the promoted concepts under the sibling heading
    # whose subtree they are most linked to (semantic relationships, deterministic; ties -> fewest children).
    rels = load(DATA / "relationships.json")
    linked = {}
    for r in rels:
        linked.setdefault(r["from"], set()).add(r["to"])
        linked.setdefault(r["to"], set()).add(r["from"])

    def subtree(h):
        out, stack = set(), [h]
        while stack:
            x = stack.pop()
            for c, q in primary.items():
                if q == x:
                    out.add(c)
                    if c in heads:
                        stack.append(c)
        return out
    for parent in sorted(set(promoted.values())):
        count = lambda: sum(1 for q in primary.values() if q == parent)  # noqa: E731
        if count() <= 10:
            continue
        sibs = [h for h in heads if primary[h] == parent]
        trees = {h: subtree(h) for h in sibs}
        for c in sorted(k for k, q in promoted.items() if q == parent and primary.get(k) == parent):
            if not sibs:
                break
            size = lambda h: sum(1 for q in primary.values() if q == h)  # noqa: E731
            room = [h for h in sibs if size(h) < 8] or sibs
            best = min(room, key=lambda h: (-len(linked.get(c, set()) & trees[h]), size(h), h))
            primary[c] = best
            trees[best].add(c)
            touched.add(best)
            log["promoted concepts refiled"] += 1

    # 3. rebuild headings, navigation, memberships
    for h in heads.values():
        h["parent"] = primary[h["id"]]
        h["members"] = sorted((c for c, p in primary.items() if p == h["id"] and c not in heads), key=sort_key)
        if h["id"] in touched and h.get("status") != "provisional":
            h["status"] = "provisional"
    bad = [h["id"] for h in heads.values() if h["parent"] is None or h["parent"] not in heads and h["parent"] not in cids]
    if bad:
        raise SystemExit(f"headings without a valid parent: {bad}")

    def home(x):
        seen = set()
        while x in heads:
            if x in seen:
                raise SystemExit(f"cycle at {x}")
            seen.add(x)
            x = heads[x]["parent"]
        return x

    old_nav = {}
    for n in core["navigation"]:
        old_nav.setdefault(n["child"], []).append(n)
    nav = []
    for n in core["navigation"]:
        c = n["child"]
        if c in heads or c not in primary or len(old_nav[c]) != 1:
            nav.append(n)
            continue
        want = home(primary[c])
        if want != n["parent"]:
            nav.append({"parent": want, "child": c, "origin": "heading_review_reparent"})
            log["navigation reparented"] += 1
        else:
            nav.append(n)
    core["navigation"] = nav
    byparent = {n["child"]: n["parent"] for n in nav}
    prim_m = {m["concept_id"]: m["category_id"] for m in core["memberships"] if m["role"] == "primary"}
    clus = {m["concept_id"]: m["cluster_id"] for m in core["spatial_memberships"]}

    def anchor(c, table):
        x = c
        while x not in table:
            x = byparent[x]
        return table[x]
    moved_nav = {n["child"] for n in nav if n.get("origin") == "heading_review_reparent"}
    for _ in range(50):  # anchors depend on ancestors' own rows: iterate to a fixed point
        changed = 0
        for m in core["memberships"]:
            if m["role"] == "primary" and m["concept_id"] in moved_nav and m.get("origin") == "fill_ingestion":
                new = anchor(byparent[m["concept_id"]], prim_m)
                if new != m["category_id"]:
                    m["category_id"] = prim_m[m["concept_id"]] = new
                    changed += 1
                    log["membership category changed"] += 1
        for m in core["spatial_memberships"]:
            if m["concept_id"] in moved_nav and m.get("origin") == "fill_ingestion":
                new = anchor(byparent[m["concept_id"]], clus)
                if new != m["cluster_id"]:
                    m["cluster_id"] = clus[m["concept_id"]] = new
                    changed += 1
                    log["cluster changed"] += 1
        if not changed:
            break
    # sanity: counts
    kids = Counter()
    for c, p in primary.items():
        kids[p] += 1
    over = {p: n for p, n in kids.items() if n > 10}
    thin = [h for h in heads if kids[h] < 2]
    summary = dict(log)
    summary.update(headings=len(heads), parents_over_10=len(over), headings_under_2_children=len(thin))
    print(json.dumps(summary, indent=1))
    if over:
        print("over 10:", over)
    if thin:
        print("under 2:", thin)
    if write:
        core["headings"] = sorted(heads.values(), key=lambda h: h["id"])
        for n in ("headings", "navigation", "memberships", "spatial_memberships"):
            save(DATA / f"{n}.json", core[n])
        notes.update(summary=summary, source=dec["source"])
        save(LOG, notes)
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    run(cli.parse_args().write)
