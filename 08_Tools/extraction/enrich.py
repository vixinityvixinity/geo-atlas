"""Post-editorial ontology enrichment (stage 4 of the extraction chain), version 2.

Three separated steps, so that no relationship reaches review without passing deterministic validation:

  1. collect   (Python)  Slice the editorially approved items, relationships and classification decisions for the
                         scopes into a portable `scope-input.json`. Reads workspace-only editorial files.
  2. discovery (AI-assisted, outside this script) A reviewer-assistant reads the approved passages, Core and
                         reference works and writes `candidates.json`: intermediate classes, cross-passage
                         relationships, a type audit, rejected ideas and open questions, each with provenance.
                         `hints` lists lexical patterns to look at; hints are never evidence.
  3. build     (Python)  Validate candidates against the evidence and Core, compute coverage and classification
                         depth before and after, and write the report, the review batch and the local preview.
  4. review    (ChatGPT or a person) answers each case; only accepted candidates go on to ingestion.

  python enrich.py collect --editorial DIR --core DATA --proposals FILE --out scope-input.json
  python enrich.py hints   --input scope-input.json --out hints.json
  python enrich.py build   --input scope-input.json --candidates candidates.json --core DATA --out-dir DIR

The script never calls a model and never writes Core. Output is byte-stable for the same inputs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

SCHEMA = 2
STAGE = "post-editorial-ontology-enrichment"
HERE = Path(__file__).resolve().parent

SCOPES = {
    "development": {"label": "Development geography", "categories": ["cat-development"],
                    "keyword_categories": [], "keywords": []},
    "settlement": {"label": "Settlement geography", "categories": ["cat-urban"],
                   "keyword_categories": ["cat-human"], "keywords": ["village", "settlement", "hamlet"]},
}

TIERS = {
    "textbook": "stated in editorially approved textbook passages (item ids)",
    "textbook_unreviewed": "stated in a textbook passage that has not passed editorial review (OCR locator); blocked",
    "external": "supported by cited reference works (citations with locator and quote)",
    "inferred": "reasoned from two or more approved passages that do not state it directly",
}
REVIEW_STATUS = {"pending", "blocked_on_editorial", "accepted", "rejected"}
SOURCE_CLASS = {"encyclopedia", "textbook_cited", "academic", "agency"}
SYMMETRIC = {"contrasts_with", "associated_with", "overlaps"}
HIERARCHICAL = {"is_type_of", "part_of"}  # child -> parent; `includes` is read the other way
VARIANT_TOKENS = {"medc": "<ECON>", "medcs": "<ECON>", "ledc": "<ECON>", "ledcs": "<ECON>"}
STOP = {"the", "a", "an", "of", "in", "and", "or", "for", "to", "on", "by", "with"}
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
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf8", newline="\n")


def write(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf8", newline="\n")


def tokens(label):
    return re.findall(r"[a-z0-9]+", re.sub(r"\([^)]*\)", " ", label or "").lower())


def norm(label):
    return " ".join(tokens(label))


def head_noun(label):
    t = tokens(label)
    if not t:
        return None
    if len(t) > 2 and t[1] == "of":
        return t[0]
    for i, tok in enumerate(t):
        if tok in {"in", "of", "for"} and i > 0:
            t = t[:i]
            break
    return t[-1]


def variant_key(label):
    t = [VARIANT_TOKENS.get(x, x) for x in tokens(label) if x not in STOP]
    return " ".join(t) if "<ECON>" in t else None


def relationship_id(frm, to, rtype):
    if rtype in SYMMETRIC:
        frm, to = sorted((frm, to))
    return f"ENR-{digest('rel', frm, to, rtype)}"


def class_id(label_en):
    return f"ENR-{digest('class', norm(label_en))}"


# ---------------------------------------------------------------- 1. collect

def collect(editorial, core_dir, proposals_path):
    editorial, core_dir = Path(editorial), Path(core_dir)
    cls = {c["ref"]: c for c in load(editorial / "classification-decisions.json")}
    items = load(editorial / "approved-inventory.json")
    rels = load(editorial / "approved-relationships.json")
    cases = {c["ref"]: c for c in load(editorial / "ontology-review.json")}
    proposals = {e["pid"]: e for e in load(proposals_path)["entries"]}
    core = {c["id"]: c for c in load(core_dir / "concepts.json")}

    # Proposals already admitted to Core keep their permanent ID (for example von Thunen, G000073).
    admitted = {}
    by_item = {i["id"]: i for i in items}
    for review in sorted((core_dir.parent / "source-index").glob("*-review.json")):
        adm = load(review).get("graph_admission")
        for a in adm if isinstance(adm, list) else [adm] if adm else []:
            item = by_item.get(a["inventory_id"])
            if item and item["concept_mapping"]["ref"] and a["concept_id"] in core:
                admitted[item["concept_mapping"]["ref"]] = a["concept_id"]

    def ref_of(item):
        ref = item["concept_mapping"]["ref"]
        return admitted.get(ref, ref)

    by_ref = {}
    for item in items:
        if ref_of(item):
            by_ref.setdefault(ref_of(item), []).append(item)

    def scopes_of(ref, c):
        text = " ".join([c["label"]["en"] or ""] + [i["label"] for i in by_ref.get(ref, [])]).lower()
        return [sid for sid, s in SCOPES.items() if c.get("category") in s["categories"]
                or (c.get("category") in s["keyword_categories"] and any(k in text for k in s["keywords"]))]

    concepts, not_staged = {}, []
    for ref, c in cls.items():
        if ref.startswith("G") or ref in admitted:
            continue
        scopes = scopes_of(ref, c)
        if scopes and not by_ref.get(ref):
            not_staged.append({"ref": ref, "label": c["label"], "result": c["result"], "disposition": c.get("disposition")})
        elif scopes:
            concepts[ref] = scopes

    pages = {i["page_id"] for r in concepts for i in by_ref[r]}
    context_items = sorted((i for i in items if i["page_id"] in pages), key=lambda i: i["id"])
    for r in rels:
        if r["from"] in concepts or r["to"] in concepts:
            for e in (admitted.get(r["from"], r["from"]), admitted.get(r["to"], r["to"])):
                concepts.setdefault(e, [])
    for i in context_items:
        if ref_of(i):
            concepts.setdefault(ref_of(i), [])

    def row(ref):
        if ref.startswith("G"):
            g = core[ref]
            return {"ref": ref, "kind": "core", "label": g["label"], "type": g["type"], "category": None,
                    "admitted_from": sorted(k for k, v in admitted.items() if v == ref)}
        c, p = cls.get(ref) or {}, proposals.get(ref) or {}
        kinds = {ITEM_NODE_TYPE[i["item_type"]] for i in by_ref.get(ref, []) if i["item_type"] in ITEM_NODE_TYPE}
        out = {"ref": ref, "kind": "staged", "label": dict(c["label"]) if c else {"en": p.get("en"), "th": p.get("th")},
               "type": p.get("type") or next((t for t in TYPE_PRIORITY if t in kinds), "concept"),
               "type_basis": "proposal" if p.get("type") else "item-type",
               "category": c.get("category") or p.get("category"), "parent_core_concept": c.get("parent_core_concept"),
               "result": c.get("result"), "question": (cases.get(ref) or {}).get("question") or c.get("question"),
               "decided_by": c.get("decided_by")}
        return out

    out_concepts = []
    for ref in sorted(concepts):
        r = row(ref)
        r["scopes"] = concepts[ref]
        r["items"] = [i["id"] for i in sorted(by_ref.get(ref, []), key=lambda i: i["id"])]
        out_concepts.append(r)
    kept = [r for r in rels if admitted.get(r["from"], r["from"]) in concepts and admitted.get(r["to"], r["to"]) in concepts
            and (concepts.get(admitted.get(r["from"], r["from"])) or concepts.get(admitted.get(r["to"], r["to"])))]
    files = ["classification-decisions.json", "approved-inventory.json", "approved-relationships.json", "ontology-review.json"]
    return {
        "schema": SCHEMA, "stage": STAGE, "scopes": SCOPES,
        "provenance": {"editorial_input_sha256": {f: sha256(editorial / f) for f in files},
                       "proposals_sha256": sha256(proposals_path), "admitted_to_core": admitted,
                       "note": "Editorial files are workspace-only. Items carry the reader's English gloss, never source text."},
        "concepts": out_concepts,
        "items": [{"id": i["id"], "ref": ref_of(i), "kind": i["kind"], "item_type": i["item_type"], "label": i["label"],
                   "gloss_en": i.get("gloss_en"), "source_id": i["source_id"], "page_id": i["page_id"],
                   "pdf_page": i["pdf_page"], "printed_page": i.get("printed_page"), "locator": i["locator"],
                   "review_status": i["review_status"]} for i in context_items],
        "not_staged": sorted(not_staged, key=lambda n: n["ref"]),
        "relationships": [{"id": r["id"], "from": admitted.get(r["from"], r["from"]), "to": admitted.get(r["to"], r["to"]),
                           "type": r["type"], "basis": r["basis"], "evidence_item_ids": r["evidence_item_ids"]}
                          for r in sorted(kept, key=lambda r: r["id"])],
    }


# ---------------------------------------------------------------- 2. hints (discovery aid, never evidence)

def hints(data):
    staged = [c for c in data["concepts"] if c["scopes"] and c["kind"] == "staged"]
    heads, variants = {}, {}
    for c in staged:
        heads.setdefault(head_noun(c["label"]["en"]), []).append(c["ref"])
        if variant_key(c["label"]["en"]):
            variants.setdefault(variant_key(c["label"]["en"]), []).append(c["ref"])
    return {"warning": "Lexical patterns only. Shared words and shared categories are not grounds for a relationship; "
                       "check each against the passages before writing a candidate.",
            "shared_head_noun": {h: sorted(r) for h, r in sorted(heads.items()) if h and len(r) >= 2},
            "variant_pairs": [sorted(v) for _, v in sorted(variants.items()) if len(v) >= 2]}


# ---------------------------------------------------------------- 3. build: validation

class Ctx:
    def __init__(self, data, cand, core_dir):
        core_dir = Path(core_dir)
        self.data, self.cand = data, cand
        self.core = {c["id"]: c for c in load(core_dir / "concepts.json")}
        self.vocab = load(core_dir / "vocabulary.json")
        self.categories = {c["id"]: c for c in load(core_dir / "categories.json")}
        self.navigation = load(core_dir / "navigation.json")
        self.concepts = {c["ref"]: c for c in data["concepts"]}
        self.items = {i["id"]: i for i in data["items"]}
        self.classes = {c["id"]: c for c in cand.get("classes", [])}
        self.not_staged = {n["ref"]: n for n in data["not_staged"]}
        self.scoped = sorted(r for r, c in self.concepts.items() if c["scopes"] and c["kind"] == "staged")
        self.labels = {}
        for g in self.core.values():
            for name in [g["label"].get("en")] + list(g.get("aliases", [])):
                if name:
                    self.labels.setdefault(norm(name), g["id"])
        for c in data["concepts"]:
            self.labels.setdefault(norm(c["label"]["en"]), c["ref"])

    def known(self, ref):
        return ref in self.concepts or ref in self.core or ref in self.classes or ref in self.not_staged

    def label(self, ref):
        for pool in (self.concepts, self.classes, self.not_staged):
            if ref in pool:
                return pool[ref]["label"].get("en") or ref
        if ref in self.core:
            return self.core[ref]["label"]["en"]
        return ref


def check_evidence(ctx, where, ev, tier, status, endpoints, problems, warnings):
    items = ev.get("items", [])
    cites = ev.get("citations", [])
    unreviewed = ev.get("unreviewed_locators", [])
    for i in items:
        if i not in ctx.items:
            problems.append(f"{where}: evidence item {i} is not an approved item on a scope page")
    for c in cites:
        missing = [k for k in ("url", "title", "source_class", "locator", "quote", "accessed") if not c.get(k)]
        if missing:
            problems.append(f"{where}: citation lacks {', '.join(missing)}")
        if c.get("url") and not c["url"].startswith("https://"):
            problems.append(f"{where}: citation url must be https")
        if c.get("source_class") and c["source_class"] not in SOURCE_CLASS:
            problems.append(f"{where}: unknown source_class {c['source_class']}")
        if len(c.get("quote") or "") > 300:
            problems.append(f"{where}: citation quote over 300 characters")
        if c.get("accessed") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", c["accessed"]):
            problems.append(f"{where}: accessed must be YYYY-MM-DD")
    for u in unreviewed:
        if not all(u.get(k) for k in ("source_id", "pdf_page", "locator")):
            problems.append(f"{where}: unreviewed locator needs source_id, pdf_page and locator")
    if tier not in TIERS:
        problems.append(f"{where}: unknown tier {tier}")
    elif tier == "textbook":
        if not items:
            problems.append(f"{where}: textbook tier needs approved evidence items")
        for e in endpoints:
            c = ctx.concepts.get(e)
            if c and c["kind"] == "staged" and c["items"] and not any(ctx.items.get(i, {}).get("ref") == e for i in items):
                problems.append(f"{where}: textbook tier needs an evidence item mapped to endpoint {e} ({ctx.label(e)})")
    elif tier == "textbook_unreviewed":
        if not unreviewed:
            problems.append(f"{where}: textbook_unreviewed tier needs an unreviewed locator")
        if status not in {"blocked_on_editorial", "rejected"}:
            problems.append(f"{where}: textbook_unreviewed evidence must stay blocked_on_editorial")
    elif tier == "external":
        if not cites:
            problems.append(f"{where}: external tier needs at least one citation")
        elif all(c.get("source_class") == "encyclopedia" for c in cites):
            warnings.append(f"{where}: encyclopedia citations only; reviewer should confirm with an authoritative source")
    elif tier == "inferred":
        if len(set(items)) < 2:
            problems.append(f"{where}: inferred tier needs two or more approved evidence items")
    if unreviewed and status not in {"blocked_on_editorial", "rejected"}:
        problems.append(f"{where}: relies on unreviewed passages, so it must be blocked_on_editorial")
    if cites and tier != "external" and not ev.get("corroborates"):
        pass


def validate(ctx):
    problems, warnings = [], []
    vt, nt = ctx.vocab["relationship_types"], set(ctx.vocab["node_types"])
    cand = ctx.cand
    for key in ("classes", "placements", "relationships", "type_audit", "rejected", "unresolved"):
        if not isinstance(cand.get(key), list):
            problems.append(f"candidates: '{key}' list is required")
    if problems:
        return problems, warnings

    # Classes (intermediate concepts).
    for c in cand["classes"]:
        w = f"class {c.get('id')}"
        if c.get("id") != class_id(c["label"]["en"]):
            problems.append(f"{w}: id should be {class_id(c['label']['en'])}")
        if not c["label"].get("th"):
            problems.append(f"{w}: Thai label required (mark th_status needs_review if unsure)")
        if c.get("node_type") not in nt:
            problems.append(f"{w}: node_type {c.get('node_type')} not in Core vocabulary")
        dup = ctx.labels.get(norm(c["label"]["en"]))
        if dup:
            problems.append(f"{w}: label duplicates {dup}")
        for a in c.get("aliases", []):
            if ctx.labels.get(norm(a)):
                problems.append(f"{w}: alias {a} duplicates {ctx.labels[norm(a)]}")
        if not (c.get("parent") in ctx.core or c.get("parent") in ctx.classes or c.get("parent") in ctx.not_staged):
            problems.append(f"{w}: parent {c.get('parent')} must be a Core concept, a class or a known proposal")
        if c.get("review_status") not in REVIEW_STATUS:
            problems.append(f"{w}: review_status {c.get('review_status')} invalid")
        if len(c.get("rationale") or "") < 40:
            problems.append(f"{w}: rationale too short")
        if len(c.get("members", [])) < 2:
            problems.append(f"{w}: a class needs two or more members, otherwise it is an unnecessary node")
        if c.get("member_type") not in HIERARCHICAL:
            problems.append(f"{w}: member_type must be one of {sorted(HIERARCHICAL)}")
        for m in c.get("members", []):
            mref = m["ref"]
            if not ctx.known(mref):
                problems.append(f"{w}: unknown member {mref}")
            if mref in ctx.not_staged and m.get("review_status") != "blocked_on_editorial":
                problems.append(f"{w}: member {mref} has no approved item, so it must be blocked_on_editorial")
            check_evidence(ctx, f"{w} member {mref}", m.get("evidence", {}), m.get("tier"), m.get("review_status"), [mref], problems, warnings)
        check_evidence(ctx, w, c.get("evidence", {}), c.get("tier"), c.get("review_status"), [], problems, warnings)

    placed = set()
    for pl in cand["placements"]:
        w = f"placement {pl.get('ref')}"
        if pl.get("ref") not in ctx.scoped:
            problems.append(f"{w}: only staged scope concepts can be placed")
        if pl["ref"] in placed:
            problems.append(f"{w}: placed twice")
        placed.add(pl["ref"])
        if not (pl.get("parent") in ctx.concepts or pl.get("parent") in ctx.classes or pl.get("parent") in ctx.core):
            problems.append(f"{w}: unknown parent {pl.get('parent')}")
        if pl.get("review_status") not in REVIEW_STATUS:
            problems.append(f"{w}: review_status invalid")
        if len(pl.get("rationale") or "") < 30:
            problems.append(f"{w}: rationale too short")
        check_evidence(ctx, w, pl.get("evidence", {}), pl.get("tier"), pl.get("review_status"), [pl["ref"], pl.get("parent")], problems, warnings)

    approved = {}
    for r in ctx.data["relationships"]:
        approved[relationship_id(r["from"], r["to"], r["type"])] = r["id"]
    seen = set()
    for r in cand["relationships"]:
        w = f"relationship {r.get('id')}"
        if r.get("id") != relationship_id(r["from"], r["to"], r["type"]):
            problems.append(f"{w}: id should be {relationship_id(r['from'], r['to'], r['type'])}")
        if r["id"] in seen:
            problems.append(f"{w}: duplicate")
        seen.add(r["id"])
        if r["id"] in approved:
            problems.append(f"{w}: repeats approved relationship {approved[r['id']]}")
        if r["type"] not in vt:
            problems.append(f"{w}: type {r['type']} not in Core vocabulary")
        if r["from"] == r["to"]:
            problems.append(f"{w}: self relationship")
        for e in (r["from"], r["to"]):
            if not ctx.known(e):
                problems.append(f"{w}: unknown endpoint {e}")
            if e in ctx.not_staged and r.get("review_status") not in {"blocked_on_editorial", "rejected"}:
                problems.append(f"{w}: endpoint {e} has no approved item, so it must be blocked_on_editorial")
        if r.get("review_status") not in REVIEW_STATUS:
            problems.append(f"{w}: review_status invalid")
        if len(r.get("rationale") or "") < 40:
            problems.append(f"{w}: rationale too short")
        if r["type"] == "associated_with" and r.get("tier") != "textbook":
            problems.append(f"{w}: associated_with is accepted only when a textbook passage states the association")
        check_evidence(ctx, w, r.get("evidence", {}), r.get("tier"), r.get("review_status"), [r["from"], r["to"]], problems, warnings)

    audited = {}
    for a in cand["type_audit"]:
        audited[a["ref"]] = a
        if a["proposed_type"] not in nt:
            problems.append(f"type audit {a['ref']}: {a['proposed_type']} not in Core vocabulary")
        if a["ref"] not in ctx.concepts:
            problems.append(f"type audit {a['ref']}: unknown concept")
        if not a.get("rationale"):
            problems.append(f"type audit {a['ref']}: rationale required")
    for ref in ctx.scoped:
        if ref not in audited:
            problems.append(f"type audit: staged concept {ref} ({ctx.label(ref)}) is not audited")
    for x in cand["rejected"]:
        if not x.get("reason"):
            problems.append(f"rejected idea {x.get('from')}->{x.get('to')}: reason required")

    # Hierarchy must stay acyclic once accepted candidates and classes are added.
    up = {}
    for r in list(ctx.data["relationships"]) + [r for r in cand["relationships"] if r.get("review_status") != "rejected"]:
        if r["type"] in HIERARCHICAL:
            up.setdefault(r["from"], set()).add(r["to"])
        elif r["type"] == "includes":
            up.setdefault(r["to"], set()).add(r["from"])
    for pl in cand["placements"]:
        up.setdefault(pl["ref"], set()).add(pl["parent"])
    for c in cand["classes"]:
        up.setdefault(c["id"], set()).add(c["parent"])
        for m in c["members"]:
            up.setdefault(m["ref"], set()).add(c["id"])
    for start in sorted(up):
        stack, seen_n = list(up[start]), set()
        while stack:
            n = stack.pop()
            if n == start:
                problems.append(f"hierarchy cycle through {start} ({ctx.label(start)})")
                break
            if n not in seen_n:
                seen_n.add(n)
                stack.extend(up.get(n, ()))
    return problems, warnings


# ---------------------------------------------------------------- 3. build: metrics

def parents_before(ctx):
    nav = {}
    for n in ctx.navigation:
        nav.setdefault(n["child"], n["parent"])
    out = dict(nav)
    for ref in ctx.scoped:
        c = ctx.concepts[ref]
        out[ref] = c.get("parent_core_concept") or (ctx.categories.get(c["category"]) or {}).get("anchor")
    return out


def parents_after(ctx, include_blocked):
    """Navigation after enrichment. A staged concept moves under its hierarchical parent (is_type_of or part_of target,
    or the source of includes) when one exists; class membership wins over a relationship. Textbook tier first."""
    out = parents_before(ctx)
    ok = {"pending", "accepted"} | ({"blocked_on_editorial"} if include_blocked else set())
    rank = {"source": 0, "textbook": 0, "inferred": 2, "external": 1, "textbook_unreviewed": 3}
    hier = [(r.get("tier", r.get("basis")), r["id"], r) for r in ctx.data["relationships"]]
    hier += [(r["tier"], r["id"], r) for r in ctx.cand["relationships"] if r["review_status"] in ok]
    for tier, rid, r in sorted(hier, key=lambda x: (-rank.get(x[0], 9), x[1])):  # strongest written last, so it wins
        if r["type"] in HIERARCHICAL:
            child, parent = r["from"], r["to"]
        elif r["type"] == "includes":
            child, parent = r["to"], r["from"]
        else:
            continue
        if child in ctx.scoped and parent != child:
            out[child] = parent
    for pl in ctx.cand["placements"]:  # explicit navigation decisions override relationship-derived placement
        if pl["review_status"] in ok:
            out[pl["ref"]] = pl["parent"]
    for c in ctx.cand["classes"]:
        if c["review_status"] not in ok:
            continue
        out[c["id"]] = c["parent"]
        for m in c["members"]:
            if m.get("review_status", c["review_status"]) in ok:
                out[m["ref"]] = c["id"]
    return out


def depth(parents, ref):
    d, seen = 0, set()
    while ref in parents and ref not in seen and parents[ref]:
        seen.add(ref)
        ref = parents[ref]
        d += 1
    return d


def metrics(ctx):
    disciplines = {g for g, c in ctx.core.items() if c["type"] == "discipline"}
    scoped = ctx.scoped

    def linked(rels):
        s = set()
        for r in rels:
            s.update((r["from"], r["to"]))
        return s

    approved = ctx.data["relationships"]
    live = [r for r in ctx.cand["relationships"] if r["review_status"] in {"pending", "accepted"}]
    blocked = [r for r in ctx.cand["relationships"] if r["review_status"] == "blocked_on_editorial"]
    member_links = [{"from": m["ref"], "to": c["id"]} for c in ctx.cand["classes"] if c["review_status"] in {"pending", "accepted"}
                    for m in c["members"] if m.get("review_status", c["review_status"]) in {"pending", "accepted"}]

    def cov(rels):
        s = linked(rels)
        n = sum(1 for r in scoped if r in s)
        return {"concepts": n, "of": len(scoped), "share": round(n / len(scoped), 3) if scoped else 0}

    def depth_stats(parents):
        ds = [depth(parents, r) for r in scoped]
        direct = sum(1 for r in scoped if parents.get(r) in disciplines)
        return {"mean": round(sum(ds) / len(ds), 2), "max": max(ds), "histogram": {str(k): ds.count(k) for k in sorted(set(ds))},
                "attached_directly_to_discipline": direct}

    by_scope = {}
    for s in sorted(ctx.data["scopes"]):
        refs = [r for r in scoped if s in ctx.concepts[r]["scopes"]]
        sl = linked(approved)
        sa = linked(approved + live)
        by_scope[s] = {"staged": len(refs), "linked_before": sum(1 for r in refs if r in sl),
                       "linked_after": sum(1 for r in refs if r in sa)}
    tiers = {}
    for r in ctx.cand["relationships"]:
        tiers.setdefault(r["review_status"], {}).setdefault(r["tier"], 0)
        tiers[r["review_status"]][r["tier"]] += 1
    types = {}
    for r in live + blocked:
        types[r["type"]] = types.get(r["type"], 0) + 1
    return {
        "semantic_coverage": {
            "before": cov(approved),
            "after_pending_semantic": cov(approved + live),
            "after_pending_semantic_and_classification": cov(approved + live + member_links),
            "after_including_blocked": cov(approved + live + blocked + member_links),
            "by_scope": by_scope,
            "note": "A staged concept counts as covered when it has at least one typed relationship. Navigation placement does not count.",
        },
        "relationship_counts": {"approved_before": len(approved), "candidates_by_status_and_tier": tiers, "candidate_types": dict(sorted(types.items()))},
        "classification_depth": {"before": depth_stats(parents_before(ctx)), "after_pending": depth_stats(parents_after(ctx, False)),
                                 "after_including_blocked": depth_stats(parents_after(ctx, True)),
                                 "note": "Navigation steps from the root discipline (Human geography = 0). Classes count as levels."},
        "type_audit": {"audited": len(ctx.cand["type_audit"]),
                       "changes": sum(1 for a in ctx.cand["type_audit"] if a["proposed_type"] != ctx.concepts[a["ref"]]["type"])},
    }


# ---------------------------------------------------------------- 3. build: review batch, report, preview

def review_cases(ctx):
    cases = []
    for c in ctx.cand["classes"]:
        cases.append({"id": f"CASE-{digest(c['id'])}", "kind": "class", "ref": c["id"], "status": c["review_status"],
                      "question": c["question"]})
    for r in ctx.cand["relationships"]:
        cases.append({"id": f"CASE-{digest(r['id'])}", "kind": "relationship", "ref": r["id"], "status": r["review_status"],
                      "question": f"{ctx.label(r['from'])} {r['type']} {ctx.label(r['to'])} ({r['tier']}). Accept?"})
    for pl in ctx.cand["placements"]:
        cases.append({"id": f"CASE-{digest('place', pl['ref'])}", "kind": "placement", "ref": pl["ref"], "status": pl["review_status"],
                      "question": f"Place {ctx.label(pl['ref'])} under {ctx.label(pl['parent'])} in navigation (not a semantic link)?"})
    changes = [a for a in ctx.cand["type_audit"] if a["proposed_type"] != ctx.concepts[a["ref"]]["type"]]
    if changes:
        cases.append({"id": f"CASE-{digest('type-audit', *[a['ref'] for a in changes])}", "kind": "type_audit", "ref": "type_audit",
                      "status": "pending", "question": f"Accept the {len(changes)} node-type changes in the type audit table?"})
    for u in ctx.cand["unresolved"]:
        cases.append({"id": f"CASE-{digest('open', u['question'])}", "kind": "open_question", "ref": ",".join(u.get("refs", [])),
                      "status": "pending", "question": u["question"]})
    for c in ctx.data["concepts"]:
        if c["scopes"] and c.get("question") and not c.get("decided_by"):
            cases.append({"id": f"CASE-{digest('editorial', c['ref'])}", "kind": "editorial_ontology_case", "ref": c["ref"],
                          "status": "pending", "question": c["question"]})
    return sorted(cases, key=lambda c: (c["kind"], c["id"]))


def evidence_md(ctx, ev):
    out = []
    for i in ev.get("items", []):
        it = ctx.items[i]
        out.append(f"`{i}` {it['source_id']} p.{it['printed_page']}: {it['label']}")
    for u in ev.get("unreviewed_locators", []):
        out.append(f"unreviewed {u['source_id']} pdf p.{u['pdf_page']} {u['locator']}: {u.get('note', '')}")
    for c in ev.get("citations", []):
        out.append(f"[{c['title']}]({c['url']}) ({c['source_class']}, {c['locator']}): \"{c['quote']}\"")
    return "<br>".join(out) or "none"


def report_md(ctx, m, problems, warnings):
    sc, dp = m["semantic_coverage"], m["classification_depth"]
    L = ctx.label
    lines = ["# Ontology enrichment V2: Development and Settlement geography", "",
             "Generated by `enrich.py build` from `scope-input.json` and `candidates.json`. Candidates come from AI-assisted discovery; "
             "this report is the deterministic validation. Nothing here is Core data.", "",
             f"Validation: {len(problems)} errors, {len(warnings)} warnings.", "",
             "## Semantic relationship coverage", "",
             "| | Staged concepts with a typed relationship | Share |", "|---|---|---|"]
    for k, title in (("before", "Before (approved only)"), ("after_pending_semantic", "After, semantic candidates"),
                     ("after_pending_semantic_and_classification", "After, plus class membership"),
                     ("after_including_blocked", "After, if blocked items clear editorial review")):
        lines.append(f"| {title} | {sc[k]['concepts']} of {sc[k]['of']} | {sc[k]['share']:.0%} |")
    lines += ["", "| Scope | Staged | Linked before | Linked after (semantic) |", "|---|---|---|---|"]
    for s, v in sc["by_scope"].items():
        lines.append(f"| {s} | {v['staged']} | {v['linked_before']} | {v['linked_after']} |")
    lines += ["", "## Classification depth", "", "| | Mean | Max | Attached directly to a discipline anchor |", "|---|---|---|---|"]
    for k, title in (("before", "Before"), ("after_pending", "After"), ("after_including_blocked", "After, if blocked items clear")):
        lines.append(f"| {title} | {dp[k]['mean']} | {dp[k]['max']} | {dp[k]['attached_directly_to_discipline']} |")
    lines += ["", "## Proposed intermediate classes", ""]
    for c in ctx.cand["classes"]:
        lines += [f"### {c['label']['en']} ({c['label']['th']}) `{c['id']}`",
                  f"Type `{c['node_type']}`, parent {L(c['parent'])}, members `{c['member_type']}`, tier `{c['tier']}`, status `{c['review_status']}`.", "",
                  c["rationale"], "", f"Evidence: {evidence_md(ctx, c['evidence'])}", "",
                  "| Member | Tier | Status | Evidence |", "|---|---|---|---|"]
        for mm in c["members"]:
            lines.append(f"| {L(mm['ref'])} | {mm['tier']} | {mm.get('review_status', c['review_status'])} | {evidence_md(ctx, mm['evidence'])} |")
        lines.append("")
    lines += ["## Proposed navigation placements", "", "Navigation only: these move a concept under a narrower parent and add no semantic relationship.", "",
              "| Concept | New parent | Tier | Status | Rationale | Evidence |", "|---|---|---|---|---|---|"]
    for pl in sorted(ctx.cand["placements"], key=lambda x: L(x["ref"])):
        lines.append(f"| {L(pl['ref'])} | {L(pl['parent'])} | {pl['tier']} | {pl['review_status']} | {pl['rationale']} | {evidence_md(ctx, pl['evidence'])} |")
    lines += ["", "## Proposed relationships", "", "| From | Type | To | Tier | Status | Rationale | Evidence |", "|---|---|---|---|---|---|---|"]
    for r in sorted(ctx.cand["relationships"], key=lambda r: (r["review_status"], L(r["from"]))):
        lines.append(f"| {L(r['from'])} | {r['type']} | {L(r['to'])} | {r['tier']} | {r['review_status']} | {r['rationale']} | {evidence_md(ctx, r['evidence'])} |")
    lines += ["", "## Type audit (changes only)", "", "| Concept | Current | Proposed | Rationale |", "|---|---|---|---|"]
    for a in sorted(ctx.cand["type_audit"], key=lambda a: L(a["ref"])):
        cur = ctx.concepts[a["ref"]]["type"]
        if a["proposed_type"] != cur:
            lines.append(f"| {L(a['ref'])} | {cur} | {a['proposed_type']} | {a['rationale']} |")
    lines += ["", f"{m['type_audit']['audited']} staged concepts audited; {m['type_audit']['changes']} changes.", "",
              "## Considered and not proposed", "", "| Idea | Why not |", "|---|---|"]
    for x in ctx.cand["rejected"]:
        lines.append(f"| {L(x['from'])} {x.get('type', '?')} {L(x['to'])} | {x['reason']} |")
    lines += ["", "## Unresolved", ""]
    for u in ctx.cand["unresolved"]:
        lines.append(f"- {u['question']}")
    still = [L(r) for r in ctx.scoped if r not in {e for x in ctx.data["relationships"] + [y for y in ctx.cand["relationships"] if y["review_status"] != "rejected"] for e in (x["from"], x["to"])}]
    lines += ["", f"Staged concepts still without any typed relationship ({len(still)}): " + ", ".join(sorted(still)) + ".", ""]
    if problems or warnings:
        lines += ["## Validation messages", ""] + [f"- error: {p}" for p in problems] + [f"- warning: {w}" for w in warnings] + [""]
    return "\n".join(lines)


def cases_md(cases):
    lines = ["# Ontology review batch: enrichment V2 (Development and Settlement)", "",
             "Answer each case by id with `accept`, `reject` or `change: <what>`. Blocked cases need an editorial decision first.", ""]
    for c in cases:
        lines += [f"- **{c['id']}** ({c['kind']}, {c['status']}): {c['question']}"]
    return "\n".join(lines) + "\n"


def view_model(ctx):
    nodes, edges = {}, []

    def add(ref):
        if ref in nodes:
            return
        if ref in ctx.classes:
            c = ctx.classes[ref]
            nodes[ref] = {"id": ref, "label": c["label"], "kind": "class", "type": c["node_type"], "status": c["review_status"], "items": 0, "scopes": [c["scope"]]}
        elif ref in ctx.core:
            g = ctx.core[ref]
            nodes[ref] = {"id": ref, "label": g["label"], "kind": "core", "type": g["type"], "items": 0, "scopes": []}
        elif ref in ctx.not_staged:
            n = ctx.not_staged[ref]
            nodes[ref] = {"id": ref, "label": n["label"], "kind": "unstaged", "type": "concept", "items": 0, "scopes": []}
        else:
            c = ctx.concepts[ref]
            audit = next((a for a in ctx.cand["type_audit"] if a["ref"] == ref), None)
            nodes[ref] = {"id": ref, "label": c["label"], "kind": c["kind"], "type": audit["proposed_type"] if audit else c["type"],
                          "items": len(c.get("items", [])), "scopes": c["scopes"], "pending": bool(c.get("question")) and not c.get("decided_by"),
                          "pages": sorted({f"{ctx.items[i]['source_id']} p.{ctx.items[i]['printed_page']}" for i in c.get("items", []) if i in ctx.items})[:6]}

    for ref in ctx.scoped:
        add(ref)
    parents = parents_after(ctx, True)
    for ref in list(ctx.scoped) + list(ctx.classes):
        p = parents.get(ref)
        if p:
            add(p)
            add(ref)
            layer = "taxonomy" if ref in ctx.scoped and p in ctx.core else "class"
            edges.append({"from": p, "to": ref, "layer": layer, "type": "navigation"})
    for c in ctx.cand["classes"]:
        for m in c["members"]:
            add(m["ref"])
            if parents.get(m["ref"]) != c["id"]:
                edges.append({"from": c["id"], "to": m["ref"], "layer": "class", "type": "navigation", "status": m.get("review_status", c["review_status"])})
    for r in ctx.data["relationships"]:
        add(r["from"]), add(r["to"])
        edges.append({"from": r["from"], "to": r["to"], "layer": "approved", "type": r["type"], "tier": r["basis"]})
    for r in ctx.cand["relationships"]:
        if r["review_status"] == "rejected":
            continue
        add(r["from"]), add(r["to"])
        edges.append({"from": r["from"], "to": r["to"], "layer": "candidate", "type": r["type"], "tier": r["tier"], "status": r["review_status"], "id": r["id"],
                      "rationale": r["rationale"]})
    for c in ctx.cand["classes"]:
        add(c["parent"])
    return {"nodes": [nodes[k] for k in sorted(nodes)], "edges": sorted(edges, key=lambda e: (e["layer"], e["from"], e["to"], e["type"])),
            "scopes": {k: v["label"] for k, v in ctx.data["scopes"].items()}}


def preview_html(view):
    template = (HERE / "enrich_preview.html").read_text(encoding="utf8")
    return template.replace("/*DATA*/null", json.dumps(view, ensure_ascii=False, sort_keys=True).replace("</", "<\\/"))


def build(data, cand, core_dir):
    ctx = Ctx(data, cand, core_dir)
    problems, warnings = validate(ctx)
    m = metrics(ctx) if not problems else None
    return ctx, problems, warnings, m


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    for k in ("--editorial", "--core", "--proposals", "--out"):
        c.add_argument(k, required=True)
    h = sub.add_parser("hints")
    h.add_argument("--input", required=True)
    h.add_argument("--out", required=True)
    b = sub.add_parser("build")
    for k in ("--input", "--candidates", "--core", "--out-dir"):
        b.add_argument(k, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "collect":
        dump(a.out, collect(a.editorial, a.core, a.proposals))
    elif a.cmd == "hints":
        dump(a.out, hints(load(a.input)))
    else:
        data, cand = load(a.input), load(a.candidates)
        ctx, problems, warnings, m = build(data, cand, a.core)
        out = Path(a.out_dir)
        result = {"schema": SCHEMA, "stage": STAGE, "errors": problems, "warnings": warnings, "metrics": m,
                  "inputs_sha256": {"scope_input": hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
                                    "candidates": hashlib.sha256(json.dumps(cand, sort_keys=True, ensure_ascii=False).encode()).hexdigest()}}
        dump(out / "validation.json", result)
        if problems:
            print("\n".join(problems))
            return 1
        cases = review_cases(ctx)
        dump(out / "review-batch.json", {"schema": SCHEMA, "stage": STAGE, "cases": cases})
        write(out / "review-batch.md", cases_md(cases))
        write(out / "REPORT.md", report_md(ctx, m, problems, warnings))
        write(out / "preview.html", preview_html(view_model(ctx)))
        print(json.dumps({"warnings": len(warnings), "coverage": m["semantic_coverage"]["before"]["share"],
                          "coverage_after": m["semantic_coverage"]["after_pending_semantic"]["share"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
