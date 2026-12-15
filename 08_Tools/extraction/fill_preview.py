"""Offline fill projection. Only the temporary renderer tree sees simulated IDs."""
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
# Five gapfill proposals lack memberships. Broad, provisional filing only.
FALLBACK = {"Electric vehicle": "cat-economic", "Malaria": "cat-population",
            "Non-communicable disease": "cat-population", "Paralympic Games": "cat-culture",
            "Reforestation": "cat-bio"}


# Prefer the more specific proposals only when they are in this projection.
PLACEMENTS = {
    "Electric vehicle": ("TGN-c10d76c9a4", "Electric propulsion defines a mode of transport. "
                         "Use Economic geography when Transport is absent."),
    "Malaria": ("TGN-627be60c9b", "The claims concern the distribution of a mosquito-borne disease. "
                "Health geography covers disease patterns. Population is the broader alternative."),
    "Non-communicable disease": ("TGN-627be60c9b", "The record describes disease determinants and burden. "
                                 "Use Health geography when present, otherwise Population."),
    "Paralympic Games": ("cat-culture", "Retain Cultural geography for an organized sporting event. "
                         "The classification claim gives no evidence of visitor flows."),
    "Reforestation": ("G000343", "Restoring damaged forests is a management practice. "
                      "Sustainable forest management is more specific than Biogeography."),
}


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
            preferred, _ = PLACEMENTS[c["label"]["en"]]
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


def allocate(core, field, prefix, refs):
    used = [c["id"] for c in core[field]]
    for path in (ATLAS / "ingestion").glob("*/id-reservations.json"):
        used.extend(tax.load(path).get(field, {}).values())
    floor = max([0] + [int(i[1:]) for i in used if re.fullmatch(prefix + r"\d+", i)])
    return {ref: f"{prefix}{n:06}" for n, ref in enumerate(sorted(refs), floor + 1)}



def layout(core, nodes, parents, new, claims, links):
    ids = allocate(core, "concepts", "G", new)
    claim_ids = allocate(core, "claims", "C", claims)
    rel_ids = allocate(core, "relationships", "R", links)
    name = lambda i: ids.get(i, i)
    # Flatten the projected navigation into explicit nodes so headings appear exactly once.
    graph = {k: core[k] for k in ("categories", "clusters", "memberships", "layout")}
    graph["concepts"] = [dict(nodes[i], id=name(i)) for i in sorted(set(parents) | set(tax.BRANCH_ROOTS))]
    graph["navigation"] = [dict(child=name(i), parent=name(p)) for i, p in parents.items()]
    graph["relationships"] = core["relationships"] + [
        {"id": rel_ids[r], "from": name(a), "to": name(b), "type": kind, "visibility": "provisional"}
        for r, (a, b, kind) in links.items()]
    clusters = {x["concept_id"]: x["cluster_id"] for x in core["spatial_memberships"]
                if x["placement"] == "primary"}
    graph["spatial_memberships"] = list(core["spatial_memberships"])
    for i in parents:
        if i not in clusters:
            cluster = next(clusters[p] for p in tax.path_up(parents, i) if p in clusters)
            graph["spatial_memberships"].append(dict(concept_id=name(i), cluster_id=cluster, placement="primary"))
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        (scratch / "simulation.json").write_text(json.dumps(dict(concepts=ids, relationships=rel_ids,
            claims={k: [v, name(claims[k])] for k, v in claim_ids.items()})), encoding="utf8")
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


def simulate(full):
    core, delta, mapping = tax.dataset()
    batches, candidates = inputs(full)
    proposed, matches = resolve(core, candidates)
    targets, decisions = review(core, candidates, proposed)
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
            if reason or not subject:
                held[reason or ("subject_needs_review" if c["subject"] in decisions else "unresolved_subject")].append(f"{batch}/{ref}")
                continue
            claims[ref] = subject
            wiki += all(d["sources"][e["source_id"]]["kind"] == "wikipedia" for e in c["evidence"])
    supported = set(claims.values())
    new = {i: c for i, c in candidates.items() if targets[i] == i and i in supported}
    for i, t in targets.items():
        if not t or (t not in existing and t not in new):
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
                elif a == b:
                    reason = "self_link"
                elif edge in seen:
                    reason = "duplicate_link"
            if reason:
                held[reason].append(f"{batch}/{ref}")
            else:
                links[ref] = edge
                seen.add(edge)
    nodes, parents = tree(core, delta, mapping, new)
    size, ratio, status, growth = layout(core, nodes, parents, new, claims, links)
    counts = Counter(parents.values())
    added = Counter(parents[i] for i in new)
    over = sorted((p for p in counts if counts[p] > 10), key=lambda p: (-counts[p], p))
    admitted = Counter(claims.values())
    core_matches = sum(t in existing for t in targets.values())
    duplicates = sum(t in candidates and i != t for i, t in targets.items())
    lines = [
        "# Fill ingestion preview", "",
        "Offline projection with editorial recommendations. No IDs reserved or allocated.",
        "", "Run `python -B -X utf8 08_Tools/extraction/fill_preview.py` from the repository root. "
        "On PR 82, append `--full PATH` pointing to the completed "
        "`03_Atlas_Core/proposals/full-concepts-01` directory from PR 83 to include it. "
        "If present in the checkout, all seven batches are included automatically. "
        "Redirect stdout to save this report. Requires Python and Node.js.",
        "", "## Scope", "",
        f"- {len(candidates)} proposals from {', '.join(batches)}.",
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
        "| Proposal | Label | Proposed target | Target label | Matched keys | Decision | Reason |",
        "|---|---|---|---|---|---|---|"]
    label = lambda i: nodes[i]["label"]["en"].replace("|", "&#124;")
    for i, row in decisions.items():
        lines.append(f"| {i} | {row['label']} | {row['target']} | {row['target_label']} | "
                     f"{', '.join(matches[i][0])} | {row['decision']} | {row['reason']} |")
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
                         f"{action} | {PLACEMENTS[title][1]} |")
    lines += ["", "## Parents above ten", "",
              "Counts use taxonomy.py primary parents after the overlay. Unrelated pending ancestors are "
              "skipped. Keep existing headings whole where their named subject groups peer topics. "
              "Broad category anchors need editorial placement review before ingestion.", "",
              "| Parent | Name | Before | Added | After | Recommendation and reason |",
              "|---|---|---:|---:|---:|---|"]
    for p in over:
        reason = "Review. Broad category anchor used as a fallback."
        if p.startswith("NAV-"):
            examples = [label(i) for i in sorted(new) if parents[i] == p][:3]
            reason = ("Keep whole. The same subject covers " + ", ".join(examples) +
                      ". A numerical split would separate related topics.")
        lines.append(f"| {p} | {label(p)} | {counts[p]-added[p]} | {added[p]} | {counts[p]} | {reason} |")
    lines += ["", "## Held items", "",
              "Paths use the batch folder and zero-based array index for upstream holds. "
              "TGC identifies a claim and TGR a relationship.", ""]
    for reason, rows in sorted(held.items()):
        lines += [f"### {reason} ({len(rows)})", ""] + ["- " + row for row in rows] + [""]
    lines += ["## Concept placements", "",
              "Targets retain their existing parent. Claim counts are totals on the target, repeated for "
              "duplicates. Fallback marks missing membership. A heading with the same name remains separate.", "",
              "| Batch | Proposal | Label | Target | Parent | Claims | Review |",
              "|---|---|---|---|---|---:|---|"]
    headings = {norm(label(i)): i for i in nodes if i.startswith("NAV-")}
    for i, c in candidates.items():
        t = targets[i]
        p = parents.get(t)
        note = "fallback reviewed" if c["fallback"] else ""
        if norm(c["label"]["en"]) in headings:
            note += " heading " + headings[norm(c["label"]["en"])]
        place = f"{p} {label(p)}" if p else "root" if t in tax.BRANCH_ROOTS else "held"
        lines.append(f"| {c['batch']} | {i} | {c['label']['en']} | {t or '-'} | {place} | {admitted[t]} | {note} |")
    return "\n".join(lines) + "\n", status


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--full", type=Path, default=next(PROPOSALS.glob("full-concepts-01"), None),
                     help="completed full-concepts-01 folder containing batches 01 through 07")
    report, code = simulate(cli.parse_args().full)
    sys.stdout.buffer.write(report.encode("utf8"))
    sys.exit(code)
