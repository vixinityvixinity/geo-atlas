"""Offline fill projection. Uses provisional references throughout."""
import argparse
import csv
import hashlib
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[2]
ATLAS = ROOT / "03_Atlas_Core"
PROPOSALS = ATLAS / "proposals"
sys.path.insert(0, str(ROOT / "08_Tools/taxonomy"))
import taxonomy as tax

# gapfill.py WEAK plus the producer's per-item domain decisions in held[].
WEAK = ("slideshare.net", "bdcnetwork.com", "integrallc.com", "edumaritime.net", "bigladdersoftware.com")


def index_rows(filename, key="ref"):
    rows = {}
    with (ATLAS / "ingestion" / filename).open(encoding="utf8", newline="") as source:
        for row in csv.DictReader(source, delimiter="\t"):
            if row[key] in rows:
                raise ValueError(f"duplicate {row[key]} in {filename}")
            rows[row[key]] = row
    return rows


FALLBACKS = index_rows("fill-fallbacks.tsv")
FALLBACK = {x["label"]: x["original"] for x in FALLBACKS.values()}


def check_tree(parents, roots):
    for child in parents:
        seen = set()
        while child in parents:
            if child in seen:
                raise ValueError(f"taxonomy cycle at {child}")
            seen.add(child)
            child = parents[child]
        if child not in roots:
            raise ValueError(f"unplaced taxonomy node {child}")


def placements():
    """One authoritative assignment per moved node across the three input files."""
    rows = index_rows("fill-taxonomy.tsv")
    for ref, row in index_rows("fill-review.tsv", "proposal").items():
        separate = row["decision"] == "keep separate"
        if any(bool(row[k]) != separate for k in ("parent", "parent_label")):
            raise ValueError(f"missing or unexpected identity placement {ref}")
        if ref in rows:
            raise ValueError(f"duplicate or disputed placement {ref}")
        if separate:
            rows[ref] = row
    if rows.keys() & FALLBACKS.keys():
        raise ValueError("duplicate fallback placement")
    rows.update(FALLBACKS)
    return rows


BORDER = {"TGN-da3713c1cc", "TGN-7c5a732c29", "TGN-ca6d0e3aaa"}


def review_key(nodes, parents, decisions):
    scope = {i: row for i, row in decisions.items() if i in BORDER or row["decision"] == "needs review"}
    tree = [(i, nodes[i]["label"]["en"], parents.get(i)) for i in sorted(set(parents) | set(tax.BRANCH_ROOTS))]
    return hashlib.sha256(json.dumps([tree, scope], sort_keys=True).encode()).hexdigest()


def load_review(full, path):
    nodes, parents, original = simulate(full, snapshot=True)
    data = tax.load(path)
    rows = data["decisions"]
    expected = {i for i in parents if i.startswith("NAV-")} | BORDER
    expected.update(i for i, r in original.items() if r["decision"] == "needs review")
    if data["source"] != review_key(nodes, parents, original) or rows.keys() != expected:
        raise ValueError("stale or incomplete heading review")
    editorial = data.get("editorial", {})
    for i, row in editorial.get("identities", {}).items():
        if (i not in original or i not in rows or row["label"] != original[i]["label"]
                or row["target_label"] != original[i]["target_label"]):
            raise ValueError(f"stale identity override for {i}")
        rows[i] = row
    for i, row in rows.items():
        v, value = row["verdict"], row["value"]
        allowed = {"keep", "rename", "move", "remove"} if i in parents else {"merge", "keep separate", "drop"}
        if (v not in allowed or not row["reason"].strip() or len(row["reason"].splitlines()) != 1
                or bool(value.strip()) != (v in {"rename", "move", "keep separate"})):
            raise ValueError(f"invalid review for {i}")
        if v in {"move", "keep separate"} and (value not in parents and value not in tax.BRANCH_ROOTS
                                                or value == parents.get(i)):
            raise ValueError(f"invalid parent for {i}")
    return rows, editorial


def regroup(nodes, parents, editorial):
    """Apply academic placements after removals, before building the layout graph."""
    headings = editorial["headings"]
    roots = set(tax.BRANCH_ROOTS)
    for i, label in headings.items():
        if not i.startswith("NAV-review-") or i in nodes or not label.strip():
            raise ValueError(f"invalid editorial heading {i}")
        nodes[i] = dict(id=i, type=tax.CATEGORY_TYPE, label={"en": label})
    eligible = parents.keys() | headings.keys()
    moved = set()
    for parent, group in editorial["placements"].items():
        if parent not in eligible | roots or nodes[parent]["label"]["en"] != group["label"]:
            raise ValueError(f"unknown or stale editorial parent {parent}")
        for i, label in group["children"].items():
            if i not in eligible or i in moved or nodes[i]["label"]["en"] != label:
                raise ValueError(f"invalid or repeated editorial placement {i}")
            parents[i] = parent
            moved.add(i)
    check_tree(parents, roots)
    counts = Counter(parents.values())
    if headings.keys() - moved or any(counts[i] < 2 for i in parents if i.startswith("NAV-")):
        raise ValueError("unplaced or undersized navigation heading")


def reviewed_tree(nodes, baseline, new, full, edits=None):
    """Apply reviewed assignments after the baseline overlay, without touching Core."""
    rows = placements()
    extra = {i for i, row in (edits or {}).items() if row["verdict"] == "keep separate"}
    if not extra <= new.keys() or not new.keys() <= rows.keys() | extra:
        raise ValueError("unreviewed concepts in projection")
    if {i for i, c in new.items() if c["fallback"]} != FALLBACKS.keys():
        raise ValueError("fallback inventory changed")
    roots = set(tax.BRANCH_ROOTS)
    parents = dict(baseline)
    for i, row in rows.items():
        if i.startswith("NAV-fill-"):
            nodes[i] = dict(id=i, type=tax.CATEGORY_TYPE, label={"en": row["label"]})
        elif i not in baseline and (full or not i.startswith("TGN-")):
            raise ValueError(f"unexpected taxonomy entry {i}")
        if i in nodes and nodes[i]["label"]["en"] != row["label"]:
            raise ValueError(f"stale taxonomy entry {i}")
        parents[i] = row["parent"]
    for i, row in rows.items():
        p = row["parent"]
        if p not in parents and p not in roots:
            raise ValueError(f"unknown reviewed parent {p}")
        title = nodes[p]["label"]["en"] if p in nodes else rows[p]["label"]
        if title != row["parent_label"]:
            raise ValueError(f"stale parent for {i}")
    check_tree(parents, roots)
    if not full:
        # Without #83, follow missing ancestors up to the nearest available family.
        for i in FALLBACKS:
            if parents[i] not in nodes:
                parents[i] = baseline[i]
        parents = {i: next(a for a in tax.path_up(parents, i)[1:] if a in nodes)
                   for i in parents if i in nodes}
    removed = set()
    for i, row in (edits or {}).items():
        action, value = row["verdict"], row["value"]
        if action == "rename":
            nodes[i]["label"]["en"] = value
        elif action in {"move", "keep separate"}:
            parents[i] = value
        elif action == "remove":
            removed.add(i)
    check_tree(parents, roots)
    # Empty headings (including the old Agricultural systems container)
    # and singleton containers disappear. Never collapse a concept.
    while True:
        counts = Counter(parents.values())
        omit = removed.intersection(parents) | {i for i in parents if i.startswith("NAV-") and counts[i] < 2}
        if not omit:
            break
        retained = {}
        for i, parent in parents.items():
            if i not in omit:
                while parent in omit:
                    parent = parents[parent]
                retained[i] = parent
        parents = retained
    check_tree(parents, roots)
    return dict(sorted(parents.items()))


def norm(value):
    s = unicodedata.normalize("NFKC", unquote(value or "")).casefold()
    return " ".join("".join(ch if ch.isalnum() or unicodedata.category(ch).startswith("M")
                            else " " for ch in s).split())


def keys(c):
    return {k for name in [*c["label"].values(), *c.get("aliases", []),
                           c.get("wikipedia_title")] if (k := norm(name))}


def resolve(core, candidates):
    """Join transitive candidate matches. Never use a candidate to collapse Core IDs."""
    known = defaultdict(set)
    for c in core["concepts"]:
        for k in keys(c):
            known[k].add(c["id"])
    for a in core["id_aliases"]:
        known[norm(a["legacy_id"])].add(a["concept_id"])
    index = defaultdict(set)
    for pid, c in candidates.items():
        for k in keys(c):
            index[k].add(pid)
    targets, matches = {}, {}
    for pid in candidates:  # input order gives earlier fills priority
        if pid in targets:
            continue
        group, seen, todo = set(), set(), [pid]
        while todo:
            ref = todo.pop()
            if ref in group:
                continue
            group.add(ref)
            for k in keys(candidates[ref]) - seen:
                seen.add(k)
                todo.extend(index[k])
        hits = sorted({i for k in seen for i in known[k]})
        target = None if len(hits) > 1 else hits[0] if hits else pid
        reason = sorted(k for k in seen if known[k] or len(index[k]) > 1)
        for ref in group:
            targets[ref] = target
            matches[ref] = (reason, hits)
    return targets, matches


def gate(item, sources):
    if not item.get("evidence"):
        return "missing_evidence"
    for e in item["evidence"]:
        src = sources.get(e.get("source_id"), {})
        url = (e.get("url") or "").strip()
        try:
            parsed = urlsplit(url)
            if parsed.scheme not in ("http", "https") or not parsed.hostname or re.search(r"\s", url):
                return "missing_or_invalid_url"
        except ValueError:
            return "missing_or_invalid_url"
        if src.get("kind") in ("weak", "weak_source") or src.get("weak") or any(
                w in (url + " " + (src.get("link") or "")).lower() for w in WEAK):
            return "weak_source"
        if src.get("url") != url:
            return "unmatched_source"
        quote = e.get("quote") or ""
        if not quote.strip():
            return "missing_quote"
        if ("text" in src and quote not in src["text"]) or e.get("verbatim") is False:
            return "quote_mismatch"
    if item.get("verification", {}).get("ok") is not True:
        return "unconfirmed"
    return None


def inputs(full):
    folders = [PROPOSALS / "gapfill-01", PROPOSALS / "core-concepts-01"]
    if full:
        folders.extend(full / f"batch-{i:02}" for i in range(1, 8))
    candidates, batches = {}, {}
    for folder in folders:
        batch = folder.name
        d = batches[batch] = tax.load(folder / "candidate.json")
        # Article titles also cover topics supported solely by non-Wikipedia references.
        titles = {}
        for line in (folder / "REPORT.md").read_text(encoding="utf8").splitlines():
            cells = [s.strip() for s in line.strip("|").split("|")]
            if len(cells) == 5 and cells[3].isdigit():
                titles["TGN-" + hashlib.sha1(cells[0].encode()).hexdigest()[:10]] = cells[1]
        parents = {m["concept"]: m["category_id"] for m in d["memberships"] if m["role"] == "primary"}
        for c in d["concepts"]:
            ref, name = c["provisional_id"], c["label"]["en"]
            if ref in candidates:
                raise ValueError(f"repeated provisional ID {ref}")
            candidates[ref] = dict(c, batch=batch, wikipedia_title=titles[ref],
                                   fallback=ref not in parents, parent=parents.get(ref) or FALLBACK.get(name))
    return batches, candidates


def review(core, candidates, proposed):
    """Decisions are specific to a directed pair and its labels, never a shared key."""
    labels = {x["id"]: x["label"]["en"] for x in core["concepts"]}
    labels.update({i: c["label"]["en"] for i, c in candidates.items()})
    targets, decisions = dict(proposed), {}
    with (ATLAS / "ingestion/fill-review.tsv").open(encoding="utf8", newline="") as source:
        for row in csv.DictReader(source, delimiter="\t"):
            i, t = row["proposal"], row["target"]
            if i not in candidates:
                continue  # Short run without PR 83.
            if (i in decisions or proposed[i] != t or i == t or labels[i] != row["label"]
                    or labels[t] != row["target_label"] or not row["reason"].strip()):
                raise ValueError(f"stale or duplicate review for {i}")
            targets[i] = {"merge": t, "keep separate": i, "needs review": None}[row["decision"]]
            decisions[i] = row
    if set(decisions) != {i for i, t in proposed.items() if i != t}:
        raise ValueError("unreviewed identity match")
    return targets, decisions


def tree(core, delta, mapping, new):
    nodes, primary, _ = tax.apply_overlay(core, delta, mapping, tax.load(ATLAS / "taxonomy/overlay.json"))
    # Freeze the existing overlay before adding concepts that may share a heading label.
    base = dict(core, concepts=list(nodes.values()), headings=[],
                navigation=[dict(child=i, parent=p) for i, p in primary.items()])
    delta = dict(concepts=[], categories=[], navigation=[], memberships=[])
    categories = {x["id"] for x in core["categories"]}
    for ref, c in new.items():
        delta["concepts"].append(dict(c, id=ref))
        parent = c["parent"]
        if not parent:
            raise ValueError(f"missing placement for {ref}")
        if c.get("fallback"):
            preferred = FALLBACKS[ref]["parent"]
            if preferred in new or preferred in nodes:
                parent = preferred
        if parent not in new and parent not in nodes and parent not in categories:
            raise ValueError(f"unknown parent {parent}")
        if parent in new or parent in nodes:
            delta["navigation"].append(dict(parent=parent, child=ref))
        else:
            delta["memberships"].append(dict(concept_id=ref, category_id=parent, role="primary"))
    nodes, primary, _ = tax.apply_overlay(base, delta, {}, dict(categories=[], moves=[], secondary=[]))
    # Apply the reviewed moves in their full context, then omit unrelated pending concepts.
    keep = {c["id"] for c in core["concepts"]} | set(new) | {i for i in nodes if i.startswith("NAV-")}
    parents = {}
    for i in sorted(keep - set(tax.BRANCH_ROOTS)):
        parents[i] = next(p for p in tax.path_up(primary, i)[1:] if p in keep)
    return nodes, parents


def layout(core, nodes, parents, links):
    # Flatten the projected navigation into explicit nodes so headings appear exactly once.
    graph = {k: core[k] for k in ("categories", "clusters", "memberships", "layout")}
    graph["concepts"] = [nodes[i] for i in sorted(set(parents) | set(tax.BRANCH_ROOTS))]
    graph["navigation"] = [dict(child=i, parent=p) for i, p in parents.items()]
    graph["relationships"] = core["relationships"] + [
        {"id": r, "from": a, "to": b, "type": kind, "visibility": "provisional"}
        for r, (a, b, kind) in links.items()]
    clusters = {x["concept_id"]: x["cluster_id"] for x in core["spatial_memberships"]
                if x["placement"] == "primary"}
    graph["spatial_memberships"] = list(core["spatial_memberships"])
    for i in parents:
        if i not in clusters:
            cluster = next(clusters[p] for p in tax.path_up(parents, i) if p in clusters)
            graph["spatial_memberships"].append(dict(concept_id=i, cluster_id=cluster, placement="primary"))
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        web = scratch / "04_Website"
        for file in ("regions/layout-check.cjs", "regions/grow-linked.cjs", "regions/src/atlas-graph.js",
                     "regions/src/atlas-layout.js", "world/src/fixtures/records-664.js"):
            (web / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / "04_Website" / file, web / file)
        # The gate doses Core + staged. An empty staged layer isolates this exact projection.
        staged = web / "world/data/staged/staged.json"
        staged.parent.mkdir(parents=True)
        staged.write_text("null")
        data = scratch / "03_Atlas_Core/data"
        data.mkdir(parents=True)
        files = {k: k + ".json" for k in graph}
        (data / "manifest.json").write_text(json.dumps(dict(files=files)))
        for k, file in files.items():
            (data / file).write_text(json.dumps(graph[k]), encoding="utf8")
        out = scratch / "gate.json"
        proc = subprocess.run(["node", web / "regions/layout-check.cjs", out], stdout=subprocess.DEVNULL)
        if not out.exists():
            raise RuntimeError("layout gate produced no metrics")
        result = tax.load(out)
        size, ratio = result["strengthBySize"][0]
        if size != len(graph["concepts"]):
            raise ValueError("renderer node count mismatch")
        return size, ratio, proc.returncode, result["strengthBySize"][1:]


def simulate(full, snapshot=False, review_path=None):
    core, delta, mapping = tax.dataset()
    batches, candidates = inputs(full)
    proposed, matches = resolve(core, candidates)
    targets, decisions = review(core, candidates, proposed)
    edits, editorial = load_review(full, review_path) if review_path else ({}, {})
    for i in edits.keys() & decisions.keys():
        r = edits[i]
        decisions[i].update(decision=r["verdict"], reason=r["reason"])
        targets[i] = {"merge": proposed[i], "keep separate": i, "drop": None}[r["verdict"]]
    dropped = {i for i, r in edits.items() if r["verdict"] == "drop"}
    verdicts = Counter(row["decision"] for row in decisions.values())
    existing = {c["id"] for c in core["concepts"]}
    def target(i):
        return i if i in existing else targets.get(i)

    held, claims, links = defaultdict(list), {}, {}
    wiki = 0
    for batch, d in batches.items():
        for field in ("held", "textbook_claims"):
            for i, row in enumerate(d.get(field, [])):
                reason = row.get("why") or row.get("gate") or "producer_hold"
                held[reason].append(f"{batch}/{field}/{i} {row['topic']}")
        for c in d["claims"]:
            ref = c["provisional_id"]
            reason = gate(c, d["sources"])
            subject = target(c["subject"])
            if not reason and c["subject"] in dropped:
                reason = "subject_dropped"
            if reason or not subject:
                held[reason or ("subject_needs_review" if c["subject"] in decisions else "unresolved_subject")].append(f"{batch}/{ref}")
                continue
            claims[ref] = subject
            wiki += all(d["sources"][e["source_id"]]["kind"] == "wikipedia" for e in c["evidence"])
    supported = set(claims.values())
    new = {i: c for i, c in candidates.items() if targets[i] == i and i in supported}
    for i, t in targets.items():
        if i in dropped:
            held["identity_dropped"].append(i)
        elif not t or (t not in existing and t not in new):
            held["identity_needs_review" if not t else "no_admitted_claim"].append(i)
    endpoints = existing | set(new)
    seen = {(r["from"], r["to"], r["type"]) for r in core["relationships"]}
    for batch, d in batches.items():
        for r in d["relationships"]:
            ref = r["provisional_id"]
            a, b = target(r["from"]), target(r["to"])
            edge = (a, b, r["type"])
            reason = gate(r, d["sources"])
            if not reason:
                if a not in endpoints or b not in endpoints:
                    disputed = any(i in decisions and targets[i] is None for i in (r["from"], r["to"]))
                    reason = "endpoint_needs_review" if disputed else "unresolved_endpoint"
                    if dropped.intersection((r["from"], r["to"])):
                        reason = "endpoint_dropped"
                elif a == b:
                    reason = "self_link"
                elif edge in seen:
                    reason = "duplicate_link"
            if reason:
                held[reason].append(f"{batch}/{ref}")
            else:
                links[ref] = edge
                seen.add(edge)
    nodes, baseline = tree(core, delta, mapping, new)
    before = Counter(baseline.values())
    parents = reviewed_tree(nodes, baseline, new, full, edits)
    if editorial:
        regroup(nodes, parents, editorial)
    if snapshot:
        return nodes, parents, decisions
    size, ratio, status, growth = layout(core, nodes, parents, links)
    counts = Counter(parents.values())
    over = sorted((p for p in counts if counts[p] > 10), key=lambda p: (-counts[p], p))
    admitted = Counter(claims.values())
    core_matches = sum(t in existing for t in targets.values())
    duplicates = sum(t in candidates and i != t for i, t in targets.items())
    lines = [
        "# Fill ingestion preview", "",
        "Offline projection with editorial recommendations. No IDs reserved or allocated.",
        "", "Run `python -B -X utf8 08_Tools/extraction/fill_preview.py` from the repository root. "
        "For the full report, append `--full PATH` pointing to the completed "
        "`03_Atlas_Core/proposals/full-concepts-01` directory from PR 83 at `73a86d50a9037675856a081b70b2ff5a942cf647`. "
        "If present in the checkout, all seven batches are included automatically. "
        "Redirect stdout to save this report. Requires Python and Node.js.",
        "", "## Scope", "",
        f"- {len(candidates)} proposals from {', '.join(batches)}.",
        f"- Original proposals included {sum(i in existing for i in proposed.values())} "
        f"Core matches and {sum(t in candidates and t != i for i, t in proposed.items())} candidate pairs.",
        f"- {len(decisions)} proposed matches reviewed. {verdicts['merge']} merge "
        f"({core_matches} into Core and {duplicates} into other candidates), "
        f"{verdicts['keep separate']} keep separate, {verdicts['needs review']} need review.",
        f"- {len(new)} new concepts after excluding unresolved proposals.",
        f"- Core would grow from {len(existing)} to {len(existing)+len(new)} concepts.",
        f"- {len(claims)} of {sum(len(d['claims']) for d in batches.values())} source claims pass "
        f"({wiki} Wikipedia-only, {sum(admitted[i] for i in existing)} on existing concepts). "
        f"Projected claim count {len(core['claims'])+len(claims)}.",
        f"- {len(links)} of {sum(len(d['relationships']) for d in batches.values())} proposed directed links "
        "survive endpoint, evidence and duplicate checks. Strength remains unassessed.",
        f"- {len(over)} parents exceed ten direct children. No automatic splits.",
        f"- Regions layout-check.cjs overall {'FAIL' if status else 'PASS'}. Projection with {size} nodes including "
        f"{size-len(existing)-len(new)} headings has mean linked distance at 0.80 divided by that at 0.35 "
        f"of {ratio:.8f} (limit 0.80). No unrelated staged layer.",
        "- Additional growth checks (nodes / ratio, limit 0.80) — " +
        ", ".join(f"{n} / {r:.8f}" + (" FAIL" if r > 0.8 else "") for n, r in growth) + ".",
        "", "The source gate requires a matching HTTP(S) URL, nonblank quote and successful producer check. "
        "The fills document a verbatim script check. Only excerpts are bundled, so this run relies on that "
        "check and cannot reconfirm the original passages. Wikipedia revisions qualify on their own. "
        "Upstream rejections stay excluded. No scientific verdicts or corrected knowledge are inferred.",
        "", "## Identity audit", "",
        "Normalized English and Thai labels, aliases, legacy IDs and Wikipedia titles identify possible "
        "matches. Decisions compare the scope of the labels and claims. Only merge rows redirect evidence. "
        "Keep separate restores the original proposal. Needs review holds that proposal, its claims and "
        "dependent links while retaining the proposed target. Counts refer to claim records, including "
        "overlapping statements. See [review inputs](fill-review.tsv).", "",
        "| Proposal | Label | Proposed target | Target label | Matched keys | Decision | Projected parent | Reason |",
        "|---|---|---|---|---|---|---|---|"]
    label = lambda i: nodes[i]["label"]["en"].replace("|", "&#124;")
    for i, row in decisions.items():
        parent = label(parents[i]) if i in parents else "—"
        lines.append(f"| {i} | {row['label']} | {row['target']} | {row['target_label']} | "
                     f"{', '.join(matches[i][0])} | {row['decision']} | {parent} | {row['reason']} |")
    lines += ["", "## Fallback placement audit", "",
              "| Proposal | Original parent | Projected parent | Decision | Reason |",
              "|---|---|---|---|---|"]
    anchors = {c["id"]: c["anchor"] for c in core["categories"]}
    for i, c in new.items():
        if c["fallback"]:
            title = c["label"]["en"]
            original, projected = anchors[c["parent"]], parents[i]
            action = "retain" if original == projected else "move"
            lines.append(f"| {title} ({i}) | {label(original)} | {label(projected)} ({projected}) | "
                         f"{action} | {FALLBACKS[i]['reason']} |")
    lines += ["", "## Branching audit", "",
              "Provisional editorial classification based on the candidate claims, academic subject scope "
              "and [owner rules](../../00_Master/TAXONOMY.md). No external retrieval or model calls. "
              "The [taxonomy decisions](fill-taxonomy.tsv), [identity decisions](fill-review.tsv) and "
              "[fallback placements](fill-fallbacks.tsv) override the original primary tree in memory. "
              "All six branches remain. Navigation headings carry no evidence. No laws were folded.", "",
              f"{sum(i.startswith(('NAV-fill-', 'NAV-review-')) for i in parents)} new navigation headings. "
              f"{sum(4 <= n <= 8 for n in counts.values())} of {len(counts)} parents have four to eight children. "
              f"Maximum direct children per parent is {max(counts.values())}. "
              f"All {sum(n > 10 for n in before.values())} previously oversized parents are listed below. "
              "Empty and single-child headings are omitted. Agricultural systems now uses the concept "
              "in place of its identically named heading.", "",
              "### Previously above ten", "",
              "| Parent | Name | Before | After |",
              "|---|---|---:|---:|"]
    for i in sorted(before, key=lambda i: (-before[i], i)):
        if before[i] > 10:
            replacement = "TGN-d5a6726d8c" if i == "NAV-agr-systems" else i
            lines.append(f"| {i} | {label(i)} | {before[i]} | {counts[replacement]} |")
    lines += ["", "### Remaining above ten", ""]
    if not over:
        lines.append("None. No keep-whole exceptions needed.")
    for i in over:
        lines.append(f"- {label(i)} ({counts[i]}) requires review before acceptance.")
    lines += ["", "## Held items", "",
              "Paths use the batch folder and zero-based array index for upstream holds. "
              "TGC identifies a claim and TGR a relationship.", ""]
    for reason, rows in sorted(held.items()):
        lines += [f"### {reason} ({len(rows)})", ""] + ["- " + row for row in rows] + [""]
    lines += ["## Concept placements", "",
              "Claim counts are totals on the target, repeated for "
              "duplicates. Fallback marks missing membership.", "",
              "| Batch | Proposal | Label | Target | Parent | Claims | Review |",
              "|---|---|---|---|---|---:|---|"]
    headings = {norm(label(i)): i for i in parents if i.startswith("NAV-")}
    for i, c in candidates.items():
        t = targets[i]
        p = parents.get(t)
        note = "fallback reviewed" if c["fallback"] else ""
        if norm(c["label"]["en"]) in headings:
            note += " heading " + headings[norm(c["label"]["en"])]
        place = f"{p} {label(p)}" if p else "root" if t in tax.BRANCH_ROOTS else "held"
        lines.append(f"| {c['batch']} | {i} | {c['label']['en']} | {t or '-'} | {place} | {admitted[t]} | {note} |")
    if edits:
        lines[2] += f" Applied offline review from {review_path.name}. Dropped proposals: {len(dropped)}."
        lines[4] = lines[4].replace("fill_preview.py`", f"fill_preview.py --review {review_path.as_posix()}`")
    return "\n".join(lines) + "\n", status or int(bool(over))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--full", type=Path, default=next(PROPOSALS.glob("full-concepts-01"), None),
                     help="completed full-concepts-01 folder containing batches 01 through 07")
    cli.add_argument("--review", type=Path, help="apply offline Sonnet decisions to the full preview")
    args = cli.parse_args()
    report, code = simulate(args.full, review_path=args.review)
    sys.stdout.buffer.write(report.encode("utf8"))
    sys.exit(code)
