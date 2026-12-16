"""Taxonomy audit and reversible local preview. No model calls, no network, never writes to Core.

  python -B -X utf8 08_Tools/taxonomy/taxonomy.py audit                 # rewrite audit.json and REPORT.md
  python -B -X utf8 08_Tools/taxonomy/taxonomy.py audit --check         # exit 1 if committed outputs differ
  python -B -X utf8 08_Tools/taxonomy/taxonomy.py preview --renderer <04_Website with regions/> --out <dir>

The dataset is production Core plus the combined candidate delta (reserved IDs, not allocated).
overlay.json holds the only hand-written input: navigation categories, primary parent moves and secondary
memberships. It refers to delta concepts by provisional id, so it survives a change of reserved IDs.
Deleting the overlay restores the original taxonomy. Semantic relationships are never changed.
"""
from pathlib import Path
import argparse
import collections
import json
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
TAX = ROOT / "03_Atlas_Core" / "taxonomy"
BRANCH_ROOTS = ["G000027", "G000038", "G000048", "G000054", "G000062", "G000067"]
CATEGORY_TYPE = "navigation category"
CORE_DIR = None  # tests pin this to 08_Tools/fixtures/core-pre-fill; None = live 03_Atlas_Core/data
EXTRA_DELTAS = ["08_Tools/extraction/local-runs/night-01-staged/tables-candidate/candidate-delta.json"]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def dataset(root=ROOT):
    core_dir = Path(CORE_DIR) if CORE_DIR else root / "03_Atlas_Core" / "data"
    manifest = load(core_dir / "manifest.json")
    core = {k: load(core_dir / f) for k, f in manifest["files"].items()}
    core["manifest"] = manifest
    delta = load(root / "03_Atlas_Core" / "ingestion" / "combined" / "candidate-delta.json")
    mapping = load(root / "03_Atlas_Core" / "ingestion" / "combined" / "id-mapping.json")
    p2g = {m["provisional"]: m["permanent"] for m in mapping["concepts"]}
    # later runs (night-01, tables, follow-up) record their provisional ids on the Core concepts themselves
    p2g.update({c["provisional_id"]: c["id"] for c in core["concepts"] if c.get("provisional_id")})
    for path in EXTRA_DELTAS:  # further candidates (provisional ids, not allocated); absent file = skipped
        if (root / path).exists():
            merge_candidate(delta, load(root / path), {c["provisional_id"]: c["id"] for c in core["concepts"] if c.get("provisional_id")})
    return core, delta, p2g


def merge_candidate(delta, extra, ingested=None):
    """Add a night-01 style candidate (concepts with `parent`, `memberships` with `concept`) to the delta in place.

    `ingested` maps provisional ids that Core now holds to their permanent ids: those are skipped, and a parent that
    was ingested is replaced by its permanent id.
    """
    ingested = ingested or {}
    seen = {c["id"] for c in delta["concepts"]}
    clusters = {m["concept_id"]: m["cluster_id"] for m in delta["spatial_memberships"]}
    for c in extra["concepts"]:
        cid = c["provisional_id"]
        if cid in seen or cid in ingested:
            continue
        delta["concepts"].append({"id": cid, "label": c["label"], "type": c["type"], "provisional_id": cid, "origin": "tables-candidate"})
        delta["navigation"].append({"parent": ingested.get(c["parent"], c["parent"]), "child": cid, "origin": "tables-candidate"})
    known = {c["id"] for c in delta["concepts"]}
    for c in extra["concepts"]:  # a parent that is a registry proposal not in any delta: add the proposal itself
        par = c["parent"]
        if par.startswith("TGP-") and par not in known and par not in ingested:
            prop = next(p for p in load(ROOT / "08_Tools" / "extraction" / "registry" / "proposals.json")["entries"] if p["pid"] == par)
            delta["concepts"].append({"id": par, "label": {"en": prop["en"], "th": prop["th"]}, "type": prop["type"], "provisional_id": par, "origin": "registry-proposal"})
            delta["memberships"].append({"concept_id": par, "category_id": prop["category"], "role": "primary"})
            known.add(par)
    for m in extra["memberships"]:
        if m["concept"] in ingested:
            continue
        if not any(x["concept_id"] == m["concept"] for x in delta["memberships"]):
            delta["memberships"].append({"concept_id": m["concept"], "category_id": m["category_id"], "role": m["role"]})


def original_tree(core, delta):
    """Primary parent per concept exactly as the regions renderer picks it from navigation."""
    nav = core["navigation"] + delta["navigation"]
    primary, extra = {}, collections.defaultdict(set)
    for e in sorted(nav, key=lambda e: e["parent"] + e["child"]):
        if e["child"] not in primary:
            primary[e["child"]] = e["parent"]
        elif e["parent"] != primary[e["child"]]:
            extra[e["child"]].add(e["parent"])
    concepts = {c["id"]: c for c in core["concepts"] + delta["concepts"]}
    for h in core.get("headings", []):
        concepts[h["id"]] = {"id": h["id"], "label": h["label"], "type": CATEGORY_TYPE}
        primary[h["id"]] = h["parent"]
        primary.update({m: h["id"] for m in h["members"]})
    return concepts, primary, extra


def apply_overlay(core, delta, p2g, overlay):
    """Return (nodes, primary, extra). Raises ValueError on any inconsistency."""
    concepts, primary, extra = original_tree(core, delta)
    nodes = dict(concepts)
    cats = {c["id"]: c for c in overlay["categories"]}
    labels = {c["label"]["en"].casefold() for c in concepts.values()}
    for cid, c in cats.items():
        if not cid.startswith("NAV-") or cid in nodes:
            raise ValueError(f"bad or duplicate category id {cid}")
        if c["label"]["en"].casefold() in labels:
            raise ValueError(f"category {cid} duplicates a concept label")
        if not c["label"].get("th"):
            raise ValueError(f"category {cid} has no Thai label")
        nodes[cid] = {"id": cid, "label": c["label"], "type": CATEGORY_TYPE}

    def resolve(ref):
        out = p2g.get(ref, ref)
        if out not in nodes:
            raise ValueError(f"unknown reference {ref}")
        return out

    for cid, c in cats.items():
        primary[cid] = resolve(c["parent"])
    moved = set()
    for m in overlay["moves"]:
        child, parent = resolve(m["ref"]), resolve(m["parent"])
        if child in moved:
            raise ValueError(f"two primary moves for {m['label']}")
        if nodes[child]["label"]["en"].casefold() != m["label"].casefold():
            raise ValueError(f"label drift for {m['ref']}: {m['label']}")
        moved.add(child)
        primary[child] = parent
    for s in overlay["secondary"]:
        child, parent = resolve(s["ref"]), resolve(s["parent"])
        if nodes[child]["label"]["en"].casefold() != s["label"].casefold():
            raise ValueError(f"label drift for {s['ref']}: {s['label']}")
        extra[child].add(parent)
    for child in list(extra):
        extra[child].discard(primary.get(child))
    types = set(core["vocabulary"]["node_types"])
    for t in overlay.get("type_overrides", []):
        node = resolve(t["ref"])
        if nodes[node]["label"]["en"] != t["label"] or nodes[node]["type"] != t["from"] or t["to"] not in types:
            raise ValueError(f"stale or invalid type override for {t['label']}")
        nodes[node] = dict(nodes[node], type=t["to"])
    for n in overlay.get("classification_notes", []):
        node = resolve(n["ref"])
        if nodes[node]["label"]["en"] != n["label"]:
            raise ValueError(f"label drift for classification note {n['label']}")
        views = [dict(v, parent=resolve(v["parent"])) for v in n["views"]]
        parents = [v["parent"] for v in views]
        if len(set(parents)) < 2 or len(set(parents)) != len(parents):
            raise ValueError(f"classification note {n['label']} needs two or more different views")
        if primary.get(node) not in parents:
            raise ValueError(f"classification note {n['label']}: the primary parent is not one of its views")
        for text in [n["summary"]] + [v["position"] for v in views]:
            if not (text.get("en") and text.get("th")):
                raise ValueError(f"classification note {n['label']} needs English and Thai text")
        for source in [v["source"] for v in views] + [n.get("discussion")]:
            if source is not None and not (source.get("title") and source.get("url", "").startswith("https://")):
                raise ValueError(f"classification note {n['label']} has an invalid source")
        extra[node].update(p for p in parents if p != primary[node])
        nodes[node] = dict(nodes[node], classification_note={
            "status": "contested", "summary": n["summary"], "views": views, "discussion": n.get("discussion")})
    # Concepts with no navigation parent hang from their category anchor (what the renderer already does).
    anchors = {c["id"]: c["anchor"] for c in core["categories"] + delta["categories"]}
    for m in core["memberships"] + delta["memberships"]:
        cid = m["concept_id"]
        if m["role"] == "primary" and cid not in primary and cid not in BRANCH_ROOTS:
            anchor = anchors.get(m["category_id"])
            if anchor and anchor != cid:
                primary[cid] = anchor
    for start in nodes:
        seen, node = set(), start
        while node in primary:
            if node in seen:
                raise ValueError(f"cycle at {nodes[start]['label']['en']}")
            seen.add(node)
            node = primary[node]
    for cid in cats:
        if sum(p == cid for p in primary.values()) < 2:
            raise ValueError(f"category {cid} has fewer than two primary children")
    return nodes, primary, extra


def path_up(primary, node):
    out = [node]
    while node in primary:
        node = primary[node]
        out.append(node)
    return out


def metrics(nodes, primary, extra, relationships):
    name = lambda i: nodes[i]["label"]["en"]
    kids = collections.Counter(primary.values())
    buckets = collections.Counter()
    for n in kids.values():
        buckets["1" if n == 1 else "2-3" if n <= 3 else "4-8" if n <= 8 else "9-10" if n <= 10 else "11+"] += 1
    depths = [len(path_up(primary, i)) - 1 for i in nodes]
    concepts = [i for i in nodes if nodes[i].get("type") != CATEGORY_TYPE]
    linked = {x for r in relationships for x in (r["from"], r["to"])}
    keys = collections.defaultdict(set)
    for i in concepts:
        for text in [name(i)] + list(nodes[i].get("aliases") or []):
            key = re.sub(r"[^a-z0-9ก-๙]+", "", text.casefold()).rstrip("s")
            if key:
                keys[key].add(i)
    dist, cross = [], 0
    for r in relationships:
        a, b = path_up(primary, r["from"]), path_up(primary, r["to"])
        common = set(a) & set(b)
        dist.append(min(a.index(c) + b.index(c) for c in common) if common else len(a) + len(b))
        discipline = lambda p: next((x for x in p if nodes[x].get("type") == "discipline"), p[-1])
        cross += discipline(a) != discipline(b)
    return {
        "nodes": len(nodes),
        "concepts": len(concepts),
        "navigation_categories": len(nodes) - len(concepts),
        "parents": len(kids),
        "direct_children_distribution": {k: buckets[k] for k in ["1", "2-3", "4-8", "9-10", "11+"]},
        "max_direct_children": max(kids.values()),
        "over_10": sorted(([name(i), n] for i, n in kids.items() if n > 10), key=lambda x: (-x[1], x[0])),
        "single_child_parents": sorted(name(i) for i, n in kids.items() if n == 1),
        "single_child_categories": sorted(name(i) for i, n in kids.items() if n == 1 and nodes[i].get("type") == CATEGORY_TYPE),
        "depth_max": max(depths),
        "depth_mean": round(sum(depths) / len(depths), 2),
        "unplaced": sorted(name(i) for i in nodes if i not in primary and i not in BRANCH_ROOTS),
        "multiple_memberships": sum(1 for v in extra.values() if v),
        "possible_duplicates": sorted(sorted(name(i) for i in v) for v in keys.values() if len(v) > 1),
        "isolated_no_semantic_link": sum(1 for i in concepts if i not in linked),
        "semantic_links": len(relationships),
        "links_across_disciplines": cross,
        "mean_tree_steps_between_linked": round(sum(dist) / len(dist), 2),
    }


def audit_outputs(root=ROOT):
    core, delta, p2g = dataset(root)
    overlay = load(root / "03_Atlas_Core" / "taxonomy" / "overlay.json")
    rels = core["relationships"] + delta["relationships"]
    concepts, primary0, extra0 = original_tree(core, delta)
    before = metrics(concepts, primary0, extra0, rels)
    nodes, primary, extra = apply_overlay(core, delta, p2g, overlay)
    after = metrics(nodes, primary, extra, rels)
    name = lambda i: nodes[i]["label"]["en"]
    children = collections.defaultdict(list)
    for c, p in primary.items():
        children[p].append(c)

    def tree(i, depth):
        mark = " (category)" if nodes[i].get("type") == CATEGORY_TYPE else ""
        lines = ["  " * depth + "- " + name(i) + mark]
        for k in sorted(children[i], key=lambda x: name(x).casefold()):
            lines += tree(k, depth + 1)
        return lines

    rows = [("Nodes (of which navigation categories)", "nodes", "navigation_categories"), ("Parents with 11+ direct children", "over_10", None),
            ("Largest direct-child count", "max_direct_children", None), ("Single-child parents", "single_child_parents", None),
            ("Single-child navigation categories", "single_child_categories", None), ("Maximum depth", "depth_max", None),
            ("Mean depth", "depth_mean", None), ("Concepts with no navigation parent", "unplaced", None),
            ("Concepts with more than one home", "multiple_memberships", None), ("Concepts with no semantic link", "isolated_no_semantic_link", None),
            ("Semantic links across disciplines", "links_across_disciplines", None),
            ("Mean tree steps between linked concepts", "mean_tree_steps_between_linked", None)]
    cell = lambda m, k, k2: (f"{m[k]} ({m[k2]})" if k2 else str(len(m[k]) if isinstance(m[k], list) else m[k]))
    report = ["# Taxonomy audit", "", "Generated by `08_Tools/taxonomy/taxonomy.py audit`. Production Core plus the combined candidate; provisional, nothing ingested.", "",
              "| Measure | Original | Revised |", "|---|---|---|"]
    report += [f"| {t} | {cell(before, k, k2)} | {cell(after, k, k2)} |" for t, k, k2 in rows]
    report += ["", "Direct children per parent (1, 2-3, 4-8, 9-10, 11+): original "
               + str(list(before["direct_children_distribution"].values())) + ", revised " + str(list(after["direct_children_distribution"].values())) + ".",
               "", "Over 10 originally: " + ", ".join(f"{n} {c}" for n, c in before["over_10"]) + ".",
               "Over 10 now: " + (", ".join(f"{n} {c}" for n, c in after["over_10"]) or "none") + ".",
               "", "Possible duplicate labels or aliases: " + ("; ".join(" / ".join(d) for d in after["possible_duplicates"]) or "none") + ".",
               "", "## Contested classifications", ""]
    for i in sorted((i for i in nodes if "classification_note" in nodes[i]), key=name):
        views = nodes[i]["classification_note"]["views"]
        report.append(f"- {name(i)}: " + " or ".join(name(v["parent"]) + ("" if v["source"] else " (no source retrieved)") for v in views)
                      + f". Map position: {name(primary[i])}.")
    report += ["", "## Revised primary tree", ""]
    for r in BRANCH_ROOTS:
        report += tree(r, 0)
    queue = ["# Taxonomy review queue", "", overlay["principle"], "", "## Open", "", "| Id | Question | Current default |", "|---|---|---|"]
    queue += [f"| {q['id']} | {q['question']} | {q['current']} |" for q in overlay["review_queue"]]
    queue += ["", "## Decided (provisional Claude review)", "", "| Id | Decision | Basis |", "|---|---|---|"]
    queue += [f"| {q['id']} | {q['decision']} | {q['basis']} |" for q in overlay["decided"]]
    return {
        "audit.json": json.dumps({"original": before, "revised": after}, ensure_ascii=False, indent=1) + "\n",
        "REPORT.md": "\n".join(report) + "\n",
        "REVIEW_QUEUE.md": "\n".join(queue) + "\n",
    }


def preview(renderer, out, root=ROOT):
    """Build original and revised previews with the regions renderer in a throwaway copy of 04_Website."""
    core, delta, p2g = dataset(root)
    overlay = load(root / "03_Atlas_Core" / "taxonomy" / "overlay.json")
    renderer, out = Path(renderer), Path(out)
    for variant in ["original", "revised"]:
        if variant == "original":
            nodes, primary, extra = original_tree(core, delta)
        else:
            nodes, primary, extra = apply_overlay(core, delta, p2g, overlay)
        site = out / variant / "site"
        shutil.copytree(renderer, site, dirs_exist_ok=True, ignore=shutil.ignore_patterns("dist", "node_modules"))
        cluster = {m["concept_id"]: m["cluster_id"] for m in core["spatial_memberships"] + delta["spatial_memberships"]}
        for i in nodes:
            if i.startswith("NAV-"):
                cluster[i] = next(cluster[a] for a in path_up(primary, i)[1:] if a in cluster)
        core_ids = {c["id"] for c in core["concepts"]}
        concepts = []
        for i, c in nodes.items():
            c = dict(c)
            if i not in core_ids:
                c["preview_status"] = "proposed"
                c.setdefault("evidence", [])
            concepts.append(c)
        data = dict(core)
        data["concepts"] = concepts
        data["headings"] = []  # already folded into concepts and navigation
        data["navigation"] = [{"parent": p, "child": c, "origin": "taxonomy_preview"} for c, p in primary.items()]
        data["relationships"] = core["relationships"] + delta["relationships"]
        data["categories"] = core["categories"] + delta["categories"]
        data["memberships"] = core["memberships"] + delta["memberships"]
        data["spatial_memberships"] = [{"concept_id": i, "cluster_id": k, "placement": "primary"} for i, k in cluster.items()]
        candidate = site.parent / "03_Atlas_Core/data"
        candidate.mkdir(parents=True, exist_ok=True)
        tools = site.parent / "08_Tools"
        tools.mkdir(exist_ok=True)
        shutil.copyfile(Path(__file__).parents[1] / "build_site.py", tools / "build_site.py")
        (candidate / "manifest.json").write_text(json.dumps(core["manifest"]), encoding="utf-8")
        for key, name in core["manifest"]["files"].items():
            (candidate / name).write_text(json.dumps(data[key], ensure_ascii=False), encoding="utf-8")
        empty = out / variant / "staged"
        empty.mkdir(parents=True, exist_ok=True)
        (empty / "staged.json").write_text('{"concepts":[],"relationships":[],"knowledge":[]}', encoding="utf-8")
        for name in ["editorial_queue.json", "stage_report.json"]:
            shutil.copy(site / "world" / "data" / "staged" / name, empty / name)
        src = site / "regions" / "src"
        for name, hook in [("atlas-graph.js", "preview_status"), ("atlas-app.js", "classification_note")]:
            if hook not in (src / name).read_text(encoding="utf-8-sig"):
                raise SystemExit(f"renderer too old: {name} lacks the {hook} hook (needs the current PR 38 source)")
        subprocess.run([sys.executable, "-B", "-X", "utf8", str(site / "build_regions.py"), "--preview", str(empty), "--out", str(out / variant / "dist")], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["audit", "preview"])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--renderer")
    ap.add_argument("--out")
    args = ap.parse_args()
    if args.command == "preview":
        if not args.renderer or not args.out:
            ap.error("preview needs --renderer and --out")
        preview(args.renderer, args.out)
        return
    stale = []
    for name, text in audit_outputs().items():
        path = TAX / name
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(name)
        else:
            path.write_text(text, encoding="utf-8", newline="\n")
    if stale:
        raise SystemExit("stale: " + ", ".join(stale))
    print("ok")


if __name__ == "__main__":
    main()
