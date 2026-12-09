"""Post-editorial ontology enrichment (stage 4 of the extraction chain).

Runs after editorial review and before ingestion. It never calls a model. It reads the editorially approved
items and classification decisions plus current Core, and writes a *proposal* for ChatGPT ontology review:
taxonomy placement, grouping candidates, category changes, secondary memberships, typed relationship
candidates and a batch of ambiguous cases. Nothing here is authoritative: proposals carry provisional `ENR-`
identifiers, permanent concept IDs stay with the controller, and only approved items ever reach ingestion.

  python enrich.py collect  --editorial DIR --core DATA --proposals FILE --out scope-input.json
  python enrich.py enrich   --input scope-input.json --core DATA --out-dir DIR
  python enrich.py preview  --input scope-input.json --proposal proposal.json --core DATA --out preview.html
  python enrich.py validate --input scope-input.json --proposal proposal.json --core DATA

`collect` needs the workspace-only editorial decision files; everything after it runs from committed files.
Output is deterministic: sorted keys, no timestamps, same input gives the same bytes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

SCHEMA = 1
STAGE = "post-editorial-ontology-enrichment"
HERE = Path(__file__).resolve().parent

# Scope definitions are data, not code paths: a scope is a set of categories plus optional keyword pulls from
# a broader category. `proposed_category` is an ontology change proposal tied to the scope, not an applied change.
SCOPES = {
    "development": {
        "label": "Development geography",
        "categories": ["cat-development"],
        "keyword_categories": [],
        "keywords": [],
    },
    "settlement": {
        "label": "Settlement geography",
        "categories": ["cat-urban"],
        "keyword_categories": ["cat-human"],
        "keywords": ["village", "settlement", "hamlet"],
        "proposed_category": {
            "id": "cat-settlement",
            "label": {"en": "Settlement geography", "th": "ภูมิศาสตร์การตั้งถิ่นฐาน"},
            "parents": ["cat-human"],
            "child_categories": ["cat-urban"],
            "rationale": "Rural settlement patterns and urban settlement concepts share one subject domain that Core "
                         "has no category for; rural patterns are currently filed under Human geography itself.",
        },
    },
}

# Tokens that mark one side of a deliberate contrast and are folded together when looking for variant pairs.
VARIANT_TOKENS = {"medc": "<ECON>", "medcs": "<ECON>", "ledc": "<ECON>", "ledcs": "<ECON>",
                  "mdc": "<ECON>", "mdcs": "<ECON>", "ldc": "<ECON>", "ldcs": "<ECON>"}
STOP = {"the", "a", "an", "of", "in", "and", "or", "for", "to", "on", "by", "with"}
SYMMETRIC = {"contrasts_with", "associated_with", "overlaps"}
HIERARCHICAL = {"is_type_of", "part_of", "includes"}
HEAD_NODE_TYPE = {"theory": "theory", "model": "model", "index": "index", "rule": "theory", "law": "theory"}
STATUS = "proposed_pending_ontology_review"
# Gap proposals carry no node type of their own; take the most specific type among their approved items.
ITEM_NODE_TYPE = {"theory": "theory", "model": "model", "classification": "classification", "process": "process",
                  "mechanism": "mechanism"}
TYPE_PRIORITY = ["theory", "model", "classification", "mechanism", "process"]


def digest(*parts):
    return hashlib.sha1("\x1f".join(str(p) for p in parts).encode("utf8")).hexdigest()[:10]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def dump(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    Path(path).write_text(text, encoding="utf8", newline="\n")


def tokens(label):
    """Lowercase alphanumeric tokens without parentheticals and punctuation."""
    label = re.sub(r"\([^)]*\)", " ", label or "")
    return [t for t in re.findall(r"[a-z0-9]+", label.lower())]


def norm(label):
    return " ".join(tokens(label))


def head_noun(label):
    """Head of a label: 'Theory of X' -> theory, 'X in MEDCs' -> X's head, otherwise the last token."""
    t = tokens(label)
    if not t:
        return None
    if len(t) > 2 and t[1] in {"of"}:
        return t[0]
    for i, tok in enumerate(t):
        if tok in {"in", "of", "for"} and i > 0:
            t = t[:i]
            break
    return t[-1]


def variant_key(label):
    t = [VARIANT_TOKENS.get(x, x) for x in tokens(label)]
    t = [x for x in t if x not in STOP]
    return " ".join(t) if "<ECON>" in t else None


# ---------------------------------------------------------------- collect

def collect(editorial, core_dir, proposals_path):
    """Gather the approved, scope-relevant slice of the editorial decisions into one portable file."""
    editorial = Path(editorial)
    cls = {c["ref"]: c for c in load(editorial / "classification-decisions.json")}
    items = load(editorial / "approved-inventory.json")
    rels = load(editorial / "approved-relationships.json")
    cases = {c["ref"]: c for c in load(editorial / "ontology-review.json")}
    proposals = {e["pid"]: e for e in load(proposals_path)["entries"]}
    core = {c["id"]: c for c in load(Path(core_dir) / "concepts.json")}

    by_ref = {}
    for item in items:
        ref = item["concept_mapping"]["ref"]
        if ref:
            by_ref.setdefault(ref, []).append(item)

    def in_scope(ref, c):
        found = []
        text = " ".join([c["label"]["en"] or ""] + [i["label"] for i in by_ref.get(ref, [])]).lower()
        for sid, scope in SCOPES.items():
            if c.get("category") in scope["categories"]:
                found.append(sid)
            elif c.get("category") in scope["keyword_categories"] and any(k in text for k in scope["keywords"]):
                found.append(sid)
        return found

    concepts, not_staged = {}, []
    for ref, c in cls.items():
        if ref.startswith("G"):
            continue  # Core concepts enter only as parents or relationship context
        scopes = in_scope(ref, c)
        if scopes and not by_ref.get(ref):
            not_staged.append({"ref": ref, "label": c["label"], "result": c["result"], "disposition": c.get("disposition")})
        elif scopes:
            concepts[ref] = {"ref": ref, "scopes": scopes, "context": False, "result": c["result"], "item_count": c["items"]}

    def staged_row(ref):
        c, p = cls.get(ref) or {}, proposals.get(ref)
        base = {
            "ref": ref, "scopes": [], "context": True, "result": c["result"] if c else None,
        }
        if ref.startswith("G"):
            g = core[ref]
            base.update(kind="core", id=ref, label=g["label"], type=g["type"], category=None, level=None)
            return base
        label = dict(c["label"]) if c else {"en": p["en"], "th": p["th"]}
        kinds = {ITEM_NODE_TYPE[i["item_type"]] for i in by_ref.get(ref, []) if i["item_type"] in ITEM_NODE_TYPE}
        inferred = next((t for t in TYPE_PRIORITY if t in kinds), "concept")
        base.update(kind="staged", id=None, label=label, type=(p or {}).get("type") or inferred,
                    type_basis="proposal" if (p or {}).get("type") else "item-type", category=c.get("category") or (p or {}).get("category"),
                    level=(p or {}).get("level"), parent_core_concept=c.get("parent_core_concept"),
                    aliases=sorted({a["label"] for a in (p or {}).get("aliases", [])}),
                    possible_duplicates=(p or {}).get("possible_duplicates", []),
                    question=c.get("question"), decided_by=c.get("decided_by"), decision=c.get("decision"),
                    disposition=c.get("disposition"))
        return base

    # Relationships touching the scope keep their other endpoint as context.
    kept = []
    for r in rels:
        ends = (r["from"], r["to"])
        if any(e in concepts and concepts[e]["scopes"] for e in ends):
            kept.append(r)
            for e in ends:
                if e not in concepts:
                    concepts[e] = {"ref": e, "scopes": [], "context": True, "result": (cls.get(e) or {}).get("result"), "item_count": (cls.get(e) or {}).get("items")}

    out_concepts = []
    for ref in sorted(concepts):
        row = staged_row(ref)
        row["scopes"] = concepts[ref]["scopes"]
        row["context"] = concepts[ref]["context"]
        its = sorted(by_ref.get(ref, []), key=lambda i: i["id"])
        row["items"] = [{"id": i["id"], "kind": i["kind"], "label": i["label"], "source_id": i["source_id"],
                         "pdf_page": i["pdf_page"], "printed_page": i.get("printed_page"),
                         "review_status": i["review_status"]} for i in its]
        if ref in cases and cases[ref].get("question"):
            row["question"] = cases[ref]["question"]
        out_concepts.append(row)

    out_rels = [{"id": r["id"], "from": r["from"], "to": r["to"], "type": r["type"], "basis": r["basis"],
                 "evidence_item_ids": r["evidence_item_ids"]} for r in sorted(kept, key=lambda r: r["id"])]
    files = ["classification-decisions.json", "approved-inventory.json", "approved-relationships.json", "ontology-review.json"]
    return {
        "schema": SCHEMA,
        "stage": STAGE,
        "scopes": {k: {kk: vv for kk, vv in v.items()} for k, v in SCOPES.items()},
        "provenance": {
            "editorial_input_sha256": {f: sha256(editorial / f) for f in files},
            "proposals_sha256": sha256(proposals_path),
            "note": "Editorial files are workspace-only; this file carries only ids, labels and locators.",
        },
        "concepts": out_concepts,
        "not_staged": sorted(not_staged, key=lambda n: n["ref"]),
        "relationships": out_rels,
    }


# ---------------------------------------------------------------- enrich

class Graph:
    def __init__(self, data, core_dir):
        self.data = data
        self.concepts = {c["ref"]: c for c in data["concepts"]}
        core_dir = Path(core_dir)
        self.core = {c["id"]: c for c in load(core_dir / "concepts.json")}
        self.vocab = load(core_dir / "vocabulary.json")
        self.categories = {c["id"]: c for c in load(core_dir / "categories.json")}
        self.rels = data["relationships"]
        self.core_labels = {}
        for g in self.core.values():
            for name in [g["label"].get("en")] + list(g.get("aliases", [])):
                if name:
                    self.core_labels.setdefault(norm(name), g["id"])

    def label(self, ref):
        c = self.concepts.get(ref)
        return (c["label"].get("en") if c else None) or ref

    def scoped(self, scope):
        return sorted(r for r, c in self.concepts.items() if scope in c["scopes"])


def sibling_groups(g, scope):
    """Head-noun groups of three or more concepts that share a parent: candidates for an intermediate concept."""
    buckets = {}
    for ref in g.scoped(scope):
        c = g.concepts[ref]
        if c["kind"] != "staged" or not c["items"]:
            continue
        head = head_noun(c["label"]["en"])
        if head and head not in STOP:
            buckets.setdefault((c.get("parent_core_concept"), head), []).append(ref)
    out = []
    for (parent, head), members in sorted(buckets.items()):
        if any(norm(g.label(m)) == head for m in members):
            continue  # the head noun is itself a member: that is a base concept with variants, not an umbrella
        shared = set.intersection(*[{r["to"] for r in g.rels if r["from"] == m and r["type"] in {"is_type_of", "part_of"}} for m in members])
        if shared:
            continue  # approved relationships already place every member under one concept
        if len(members) >= (2 if head in HEAD_NODE_TYPE else 3):
            out.append({"parent": parent, "head": head, "members": sorted(members)})
    return out


def head_concept_links(g, scope):
    """Variants whose head noun equals another in-scope concept's whole label ('Re-urbanization' -> 'Urbanization')."""
    whole = {norm(g.label(r)): r for r in g.scoped(scope) if g.concepts[r]["kind"] == "staged"}
    out = []
    for ref in g.scoped(scope):
        c = g.concepts[ref]
        head = head_noun(c["label"]["en"])
        base = whole.get(head)
        if c["kind"] == "staged" and base and base != ref and norm(c["label"]["en"]) != head:
            out.append((ref, base))
    return sorted(out)


def variant_pairs(g, scope):
    by_key = {}
    for ref in g.scoped(scope):
        c = g.concepts[ref]
        key = variant_key(c["label"]["en"])
        if key:
            by_key.setdefault(key, []).append(ref)
    return [sorted(v) for _, v in sorted(by_key.items()) if len(v) >= 2]


def near_duplicates(g, scope, threshold=0.67):
    refs = g.scoped(scope)
    out = []
    for i, a in enumerate(refs):
        ta = set(tokens(g.label(a))) - STOP
        for b in refs[i + 1:]:
            tb = set(tokens(g.label(b))) - STOP
            if ta and tb and len(ta & tb) / len(ta | tb) >= threshold:
                out.append((a, b, round(len(ta & tb) / len(ta | tb), 2)))
    return out


def run_checks(g):
    """Deterministic checks. Returns findings (problems with the staged graph) and proposals (changes to review)."""
    findings, proposals = [], {"concepts": [], "categories": [], "memberships": [], "relationships": [], "placements": []}
    node_types = set(g.vocab["node_types"])
    rel_types = set(g.vocab["relationship_types"])
    known_cats = set(g.categories)

    def finding(rule, severity, refs, message):
        findings.append({"rule": rule, "severity": severity, "refs": sorted(refs), "message": message})

    # Relationship integrity.
    seen_pairs = {}
    for r in g.rels:
        if r["type"] not in rel_types:
            finding("rel-type", "error", [r["from"], r["to"]], f"{r['id']}: type {r['type']} is not in Core vocabulary")
        for e in (r["from"], r["to"]):
            if e not in g.concepts and e not in g.core:
                finding("rel-endpoint", "error", [e], f"{r['id']}: unknown endpoint {e}")
        if r["from"] == r["to"]:
            finding("rel-self", "error", [r["from"]], f"{r['id']}: self relationship")
        key = (frozenset((r["from"], r["to"])) if r["type"] in SYMMETRIC else (r["from"], r["to"]), r["type"])
        if key in seen_pairs:
            finding("rel-duplicate", "warning", [r["from"], r["to"]], f"{r['id']} repeats {seen_pairs[key]}")
        seen_pairs[key] = r["id"]
    graph = {}
    for r in g.rels:
        if r["type"] in HIERARCHICAL:
            a, b = (r["from"], r["to"]) if r["type"] != "includes" else (r["to"], r["from"])
            graph.setdefault(a, set()).add(b)
    for start in sorted(graph):
        stack, seen = list(graph[start]), set()
        while stack:
            n = stack.pop()
            if n == start:
                finding("rel-cycle", "error", [start], "hierarchical relationships form a cycle")
                break
            if n not in seen:
                seen.add(n)
                stack.extend(graph.get(n, ()))
    for a in sorted(graph):
        for b in sorted(graph[a]):
            if any(b in graph.get(m, ()) for m in graph[a] if m != b):
                finding("rel-redundant", "info", [a, b], f"{g.label(a)} -> {g.label(b)} is implied by a longer path")

    for scope in sorted(g.data["scopes"]):
        refs = g.scoped(scope)
        spec = g.data["scopes"][scope]
        related = {e for r in g.rels for e in (r["from"], r["to"])}
        isolated = []
        for ref in refs:
            c = g.concepts[ref]
            if c["kind"] == "core":
                continue
            if c["type"] not in node_types:
                finding("node-type", "error", [ref], f"{g.label(ref)}: type {c['type']} is not a Core node type")
            head = head_noun(c["label"]["en"])
            want = HEAD_NODE_TYPE.get(head)
            if want and c["type"] != want and c["items"]:
                finding("type-head-mismatch", "info", [ref], f"{g.label(ref)} ends in '{head}' but is typed {c['type']}")
            if c["category"] not in known_cats:
                finding("category", "error", [ref], f"{g.label(ref)}: unknown category {c['category']}")
            if not c["label"].get("th"):
                finding("missing-th", "warning", [ref], f"{g.label(ref)} has no Thai label")
            if norm(c["label"]["en"]) in g.core_labels:
                finding("core-duplicate", "error", [ref], f"{g.label(ref)} matches Core {g.core_labels[norm(c['label']['en'])]}")
            if ref not in related and c["items"]:
                isolated.append(ref)
        if isolated:
            finding("isolated", "info", isolated, f"{scope}: {len(isolated)} staged concepts have no approved relationship")
        for a, b, s in near_duplicates(g, scope):
            finding("near-duplicate", "warning", [a, b], f"'{g.label(a)}' and '{g.label(b)}' share most tokens (Jaccard {s})")

        # Category change: scope concepts living in a broader category than the scope's own.
        pc = spec.get("proposed_category")
        moved_to = {}
        if pc:
            moving = [r for r in refs if g.concepts[r]["kind"] == "staged" and g.concepts[r]["category"] in spec["keyword_categories"]]
            stay = [r for r in refs if g.concepts[r]["kind"] == "staged" and g.concepts[r]["category"] in spec["categories"]]
            if moving:
                case = f"ENR-{digest('category', pc['id'])}"
                proposals["categories"].append({
                    "id": case, "op": "add_category", "scope": scope, "category": pc,
                    "anchor_concept": {"label": pc["label"], "status": "needs_permanent_id"},
                    "recategorize": [{"ref": r, "from": g.concepts[r]["category"], "to": pc["id"]} for r in moving],
                    "keep_in_category": sorted(stay),
                    "rule": "scope-category", "confidence": "medium", "status": STATUS,
                })
                moved_to = {r: case for r in moving}
        # Placement: every staged concept needs a navigation parent; the category anchor is the default.
        for ref in refs:
            c = g.concepts[ref]
            if c["kind"] == "staged" and c["items"]:
                parent = c.get("parent_core_concept") or (g.categories.get(c["category"]) or {}).get("anchor")
                row = {"ref": ref, "navigation_parent": parent, "category": c["category"],
                       "rule": "category-anchor", "status": STATUS}
                if ref in moved_to:  # the anchor of a proposed category has no permanent id yet
                    row.update(navigation_parent=None, pending_parent=moved_to[ref], category=pc["id"],
                               category_before=c["category"], rule="proposed-category-anchor")
                proposals["placements"].append(row)

        # Grouping candidates from shared head nouns.
        for grp in sibling_groups(g, scope):
            gid = f"ENR-{digest('group', scope, grp['parent'], grp['head'])}"
            proposals["concepts"].append({
                "id": gid, "kind": "group", "scope": scope, "working_label": {"en": grp["head"].capitalize() + " (grouping)", "th": None},
                "head": grp["head"], "navigation_parent": grp["parent"], "members": grp["members"],
                "member_labels": [g.label(m) for m in grp["members"]],
                "relationships": [{"from": m, "to": gid, "type": "is_type_of"} for m in grp["members"]],
                "rule": "shared-head-noun", "confidence": "low", "status": STATUS,
                "question": f"{spec['label']}: {len(grp['members'])} sibling concepts end in '{grp['head']}' ({'; '.join(g.label(m) for m in grp['members'])}). "
                            "Is there a recognised umbrella concept, and what is its established name? Answer 'none' to leave them as siblings.",
            })

        for variant, base in head_concept_links(g, scope):
            proposals["relationships"].append({
                "id": f"ENR-{digest('head', variant, base)}", "scope": scope, "from": variant, "to": base,
                "type": "associated_with", "basis": "label-pattern", "rule": "head-concept-link", "confidence": "low",
                "already_in_review": False,
                "note": f"'{g.label(variant)}' is a variant of the concept '{g.label(base)}'; the reviewer chooses the specific type "
                        "(is_type_of, part_of, contrasts_with) or rejects the link.",
                "status": STATUS,
            })

        # Variant pairs: either one concept with variants (already a review case) or two contrasting concepts.
        for pair in variant_pairs(g, scope):
            flagged = all(g.concepts[p].get("question") for p in pair)
            proposals["relationships"].append({
                "id": f"ENR-{digest('variant', *pair)}", "scope": scope, "from": pair[0], "to": pair[1],
                "type": "contrasts_with", "basis": "label-pattern", "rule": "variant-pair",
                "confidence": "low", "already_in_review": flagged,
                "note": "Labels differ only in the MEDC/LEDC token; the editorial case already asks whether this is one concept." if flagged
                        else "Labels differ only in the MEDC/LEDC token.",
                "status": STATUS,
            })

        # Cross-category approved relationships suggest a secondary membership (needs review, low confidence).
        for r in g.rels:
            a, b = g.concepts.get(r["from"]), g.concepts.get(r["to"])
            if not a or not b or r["type"] in SYMMETRIC or r["basis"] != "source":
                continue
            if not (scope in a["scopes"] or scope in b["scopes"]):
                continue
            ca, cb = a.get("category"), b.get("category")
            if ca and cb and ca != cb and a["kind"] == b["kind"] == "staged":
                for src, dst in ((a, b), (b, a)):
                    if src["category"] != dst["category"] and scope in src["scopes"]:
                        proposals["memberships"].append({
                            "id": f"ENR-{digest('member', src['ref'], dst['category'])}", "scope": scope,
                            "concept": src["ref"], "category": dst["category"], "role": "secondary",
                            "basis": f"relationship {r['id']} ({r['type']}) to {dst['label']['en']}",
                            "rule": "cross-category-relationship",
                            "confidence": "medium" if r["type"] in HIERARCHICAL else "low", "status": STATUS,
                        })
    # Deduplicate membership proposals.
    uniq = {m["id"]: m for m in proposals["memberships"]}
    proposals["memberships"] = [uniq[k] for k in sorted(uniq)]
    return findings, proposals


def review_cases(g, findings, proposals):
    """Ambiguous items, one per decision, with stable ids so a reviewer can answer them by id."""
    cases = []
    for ref, c in sorted(g.concepts.items()):
        if c["scopes"] and c.get("question"):
            cases.append({"id": f"CASE-{digest('editorial', ref)}", "origin": "editorial-ontology-review", "refs": [ref],
                          "question": c["question"], "decided_by": c.get("decided_by"), "open": not c.get("decided_by")})
    for p in proposals["concepts"]:
        cases.append({"id": f"CASE-{digest(p['id'])}", "origin": "enrichment", "proposal": p["id"], "refs": p["members"],
                      "question": p["question"], "open": True})
    for p in proposals["categories"]:
        cases.append({"id": f"CASE-{digest(p['id'])}", "origin": "enrichment", "proposal": p["id"], "refs": [x["ref"] for x in p["recategorize"]],
                      "question": f"Create category '{p['category']['label']['en']}' under {', '.join(p['category']['parents'])}, "
                                  f"make {', '.join(p['category']['child_categories'])} one of its children, and move "
                                  f"{len(p['recategorize'])} concepts into it?", "open": True})
    for f in findings:
        if f["severity"] in {"error", "warning"}:
            cases.append({"id": f"CASE-{digest(f['rule'], *f['refs'])}", "origin": "finding", "rule": f["rule"], "refs": f["refs"],
                          "question": f["message"], "open": True})
    return sorted(cases, key=lambda c: c["id"])


def render_cases(cases, data):
    """Markdown body for the GitHub ontology-review issue; answers are given by case id."""
    labels = {c["ref"]: (c["label"].get("en") or c["ref"]) for c in data["concepts"]}
    lines = ["# Ontology review batch: post-editorial enrichment pilot", "",
             "Answer each open case by id with one of: `accept`, `reject`, `change: <what>`. Nothing is applied until answered.", ""]
    for c in cases:
        if not c["open"]:
            continue
        names = ", ".join(labels.get(r, r) for r in c["refs"][:8]) + (" …" if len(c["refs"]) > 8 else "")
        lines += [f"## {c['id']} ({c['origin']})", c["question"], f"Concepts: {names}", ""]
    return "\n".join(lines).rstrip() + "\n"


def enrich(data, core_dir):
    g = Graph(data, core_dir)
    findings, proposals = run_checks(g)
    cases = review_cases(g, findings, proposals)
    counts = {
        "concepts_in_scope": {s: len(g.scoped(s)) for s in sorted(data["scopes"])},
        "staged_with_items": sum(1 for c in data["concepts"] if c["scopes"] and c["kind"] == "staged" and c["items"]),
        "approved_relationships": len(g.rels),
        "findings": {sev: sum(1 for f in findings if f["severity"] == sev) for sev in ("error", "warning", "info")},
        "proposals": {k: len(v) for k, v in proposals.items()},
        "open_cases": sum(1 for c in cases if c["open"]),
    }
    return {
        "schema": SCHEMA, "stage": STAGE, "policy": {
            "authority": "proposal only; nothing here is Core data",
            "ids": "ENR- ids are provisional; permanent concept IDs are allocated by the controller",
            "ingestion": "only editorially approved items reach ingestion; this stage adds no source claims",
        },
        "input_sha256": hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf8")).hexdigest(),
        "counts": counts, "findings": sorted(findings, key=lambda f: (f["severity"], f["rule"], f["refs"])),
        "proposals": proposals,
    }, cases


# ---------------------------------------------------------------- graph view model

def view_model(data, proposal, core_dir):
    """Nodes and typed edge layers for the local preview. Taxonomy, relationships and candidates stay separate."""
    g = Graph(data, core_dir)
    nodes, edges = {}, []
    cats = g.categories

    def add_core(gid):
        c = g.core[gid]
        nodes.setdefault(gid, {"id": gid, "label": c["label"], "kind": "core", "type": c["type"], "category": None, "items": 0, "scopes": []})

    for ref, c in sorted(g.concepts.items()):
        if c["kind"] == "core":
            add_core(ref)
            nodes[ref]["scopes"] = c["scopes"]
        else:
            nodes[ref] = {"id": ref, "label": c["label"], "kind": "staged", "type": c["type"], "category": c["category"],
                          "items": len(c["items"]), "scopes": c["scopes"], "context": c["context"],
                          "pending": bool(c.get("question")) and not c.get("decided_by"),
                          "pages": sorted({f"{i['source_id']} p.{i['printed_page'] or i['pdf_page']}" for i in c["items"]})[:6]}
    for p in proposal["proposals"]["placements"]:
        parent = p["navigation_parent"]
        if parent and parent in g.core:
            add_core(parent)
            edges.append({"from": parent, "to": p["ref"], "layer": "taxonomy", "type": "navigation"})
    for gid, c in sorted(g.core.items()):
        pass
    for r in g.rels:
        if r["from"] in nodes and r["to"] in nodes:
            edges.append({"from": r["from"], "to": r["to"], "layer": "relationship", "type": r["type"], "id": r["id"], "basis": r["basis"]})
    for p in proposal["proposals"]["concepts"]:
        nodes[p["id"]] = {"id": p["id"], "label": p["working_label"], "kind": "proposed-group", "type": "concept", "category": None,
                          "items": 0, "scopes": [p["scope"]], "head": p["head"]}
        if p["navigation_parent"] in g.core:
            add_core(p["navigation_parent"])
            edges.append({"from": p["navigation_parent"], "to": p["id"], "layer": "candidate", "type": "navigation"})
        for rel in p["relationships"]:
            edges.append({"from": rel["from"], "to": rel["to"], "layer": "candidate", "type": rel["type"], "id": p["id"]})
    for p in proposal["proposals"]["categories"]:
        cid = p["category"]["id"]
        nodes[cid] = {"id": cid, "label": p["category"]["label"], "kind": "proposed-category", "type": "category", "category": None,
                      "items": 0, "scopes": [p["scope"]]}
        for parent in p["category"]["parents"]:
            anchor = cats[parent]["anchor"]
            add_core(anchor)
            edges.append({"from": anchor, "to": cid, "layer": "candidate", "type": "navigation"})
        for child in p["category"]["child_categories"]:
            anchor = cats[child]["anchor"]
            add_core(anchor)
            edges.append({"from": cid, "to": anchor, "layer": "candidate", "type": "navigation"})
        for mv in p["recategorize"]:
            edges.append({"from": cid, "to": mv["ref"], "layer": "candidate", "type": "recategorize"})
    for p in proposal["proposals"]["relationships"]:
        edges.append({"from": p["from"], "to": p["to"], "layer": "candidate", "type": p["type"], "id": p["id"]})
    edges = [e for e in edges if e["from"] in nodes and e["to"] in nodes]
    return {"nodes": [nodes[k] for k in sorted(nodes)], "edges": sorted(edges, key=lambda e: (e["layer"], e["from"], e["to"], e["type"])),
            "scopes": {k: v["label"] for k, v in data["scopes"].items()}, "counts": proposal["counts"]}


def preview_html(view):
    template = (HERE / "enrich_preview.html").read_text(encoding="utf8")
    payload = json.dumps(view, ensure_ascii=False, sort_keys=True).replace("</", "<\\/")
    return template.replace("/*DATA*/null", payload)


# ---------------------------------------------------------------- validate

def validate(proposal, data, core_dir):
    """Hard invariants on a proposal file; returns a list of problems (empty means it is consistent)."""
    g = Graph(data, core_dir)
    problems = []
    seen = set()
    all_items = [i for k in ("concepts", "categories", "memberships", "relationships") for i in proposal["proposals"][k]]
    for item in all_items:
        if item["id"] in seen:
            problems.append(f"duplicate proposal id {item['id']}")
        seen.add(item["id"])
        if not item["id"].startswith("ENR-"):
            problems.append(f"{item['id']}: proposals must use provisional ENR- ids")
        if not item.get("rule") or item.get("status") != STATUS:
            problems.append(f"{item['id']}: missing rule or status")
    for p in proposal["proposals"]["concepts"]:
        for m in p["members"]:
            if m not in g.concepts:
                problems.append(f"{p['id']}: unknown member {m}")
    for p in proposal["proposals"]["relationships"]:
        for e in (p["from"], p["to"]):
            if e not in g.concepts:
                problems.append(f"{p['id']}: unknown endpoint {e}")
        if p["type"] not in g.vocab["relationship_types"]:
            problems.append(f"{p['id']}: type {p['type']} not in Core vocabulary")
    for p in proposal["proposals"]["memberships"]:
        if p["category"] not in g.categories:
            problems.append(f"{p['id']}: unknown category {p['category']}")
    for p in proposal["proposals"]["categories"]:
        cid = p["category"]["id"]
        if cid in g.categories:
            problems.append(f"{p['id']}: category {cid} already exists")
        for parent in p["category"]["parents"] + p["category"]["child_categories"]:
            if parent not in g.categories:
                problems.append(f"{p['id']}: unknown category {parent}")
    for p in proposal["proposals"]["placements"]:
        if p.get("pending_parent"):
            if not any(c["id"] == p["pending_parent"] for c in proposal["proposals"]["categories"]):
                problems.append(f"placement {p['ref']}: pending parent {p['pending_parent']} is not proposed")
        elif p["navigation_parent"] not in g.core:
            problems.append(f"placement {p['ref']}: parent {p['navigation_parent']} not in Core")
    for gid in g.core:
        if any(c["ref"] == gid and c["kind"] != "core" for c in data["concepts"]):
            problems.append(f"permanent id {gid} used for a staged concept")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--editorial", required=True)
    c.add_argument("--core", required=True)
    c.add_argument("--proposals", required=True)
    c.add_argument("--out", required=True)
    e = sub.add_parser("enrich")
    e.add_argument("--input", required=True)
    e.add_argument("--core", required=True)
    e.add_argument("--out-dir", required=True)
    p = sub.add_parser("preview")
    p.add_argument("--input", required=True)
    p.add_argument("--proposal", required=True)
    p.add_argument("--core", required=True)
    p.add_argument("--out", required=True)
    v = sub.add_parser("validate")
    v.add_argument("--input", required=True)
    v.add_argument("--proposal", required=True)
    v.add_argument("--core", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "collect":
        dump(a.out, collect(a.editorial, a.core, a.proposals))
    elif a.cmd == "enrich":
        proposal, cases = enrich(load(a.input), a.core)
        out = Path(a.out_dir)
        dump(out / "proposal.json", proposal)
        dump(out / "review-batch.json", {"schema": SCHEMA, "stage": STAGE, "cases": cases})
        (out / "review-batch.md").write_text(render_cases(cases, load(a.input)), encoding="utf8", newline="\n")
        print(json.dumps(proposal["counts"], indent=1))
    elif a.cmd == "preview":
        Path(a.out).write_text(preview_html(view_model(load(a.input), load(a.proposal), a.core)), encoding="utf8", newline="\n")
    elif a.cmd == "validate":
        problems = validate(load(a.proposal), load(a.input), a.core)
        print("\n".join(problems) or "proposal consistent")
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
