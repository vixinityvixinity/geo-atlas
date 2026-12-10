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

  python enrich.py collect --editorial DIR --core DATA --proposals FILE --out scope-input.json [--scopes a,b]
  python enrich.py hints   --input scope-input.json --out hints.json
  python enrich.py build   --input scope-input.json --candidates candidates.json --core DATA --out-dir DIR [--decisions review-decisions.json]

`--decisions` adds the review ledger: one decision per case of the reviewed batch, checked against the candidates.

The script never calls a model and never writes Core. Output is byte-stable for the same inputs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

SCHEMA = 3
STAGE = "post-editorial-ontology-enrichment"
HERE = Path(__file__).resolve().parent

SCOPES = {
    "development": {"label": "Development geography", "categories": ["cat-development"],
                    "keyword_categories": [], "keywords": []},
    "settlement": {"label": "Settlement geography", "categories": ["cat-urban"],
                   "keyword_categories": ["cat-human"], "keywords": ["village", "settlement", "hamlet"]},
    # Backlog scopes (batches 0003-0021). Selected with `collect --scopes`; the pilot default stays development + settlement.
    "tourism": {"label": "Tourism geography", "categories": ["cat-tourism"], "keyword_categories": [], "keywords": []},
    "culture": {"label": "Cultural geography", "categories": ["cat-culture"], "keyword_categories": [], "keywords": []},
    "economic": {"label": "Economic geography", "categories": ["cat-economic"], "keyword_categories": [], "keywords": []},
    "agriculture": {"label": "Agricultural geography", "categories": ["cat-agriculture"], "keyword_categories": [], "keywords": []},
    "political": {"label": "Political geography", "categories": ["cat-political"], "keyword_categories": [], "keywords": []},
    "population": {"label": "Population geography", "categories": ["cat-population"], "keyword_categories": [], "keywords": []},
    "other": {"label": "Other branches (human, geomorphology, hydrology, ocean, integrated, geo)",
              "categories": ["cat-human", "cat-geomorph", "cat-hydro", "cat-ocean", "cat-integrated", "cat-geo"],
              "keyword_categories": [], "keywords": []},
}
DEFAULT_SCOPES = ("development", "settlement")

TIERS = {
    "textbook": "stated in editorially approved textbook passages (item ids)",
    "textbook_unreviewed": "stated in a textbook passage that has not passed editorial review (OCR locator); blocked",
    "external": "supported by cited reference works (citations with locator and quote)",
    "inferred": "reasoned from two or more approved passages that do not state it directly",
}
REVIEW_STATUS = {"pending", "blocked_on_editorial", "blocked_on_schema", "held", "accepted_provisional", "accepted", "rejected"}
LIVE = {"pending", "accepted_provisional", "accepted"}  # counted in "after" metrics
CONFIRMATION = {"confirmed", "flagged"}  # flagged = left for the independent (ChatGPT) review
BLOCKED = {"blocked_on_editorial", "blocked_on_schema"}  # counted only in "if blocked items clear"
CLOSED = {"held", "rejected"}  # neither
SOURCE_CLASS = {"encyclopedia", "open_textbook", "textbook_cited", "academic", "agency"}
DECISIONS = {"accept", "change", "reject", "hold"}
VERIFICATION = {"verified", "conditional", "not_verified"}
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

def collect(editorial, core_dir, proposals_path, scope_ids=DEFAULT_SCOPES):
    editorial, core_dir = Path(editorial), Path(core_dir)
    chosen = {k: SCOPES[k] for k in scope_ids}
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
        return [sid for sid, s in chosen.items() if c.get("category") in s["categories"]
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
        "schema": SCHEMA, "stage": STAGE, "scopes": chosen,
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
        overlay = cand.get("editorial_overlay") or {}
        self.merged = {m: c["survivor"] for c in overlay.get("consolidations", []) for m in c["merged"]}
        self.index_only = {x["ref"]: x for x in overlay.get("index_only", [])}
        self.concepts = {c["ref"]: dict(c) for c in data["concepts"]}
        for c in overlay.get("consolidations", []):  # the survivor carries every merged record; merged refs leave the graph
            sv = self.concepts[c["survivor"]] = dict(self.concepts[c["survivor"]], label=c["label"], consolidated_from=sorted(c["merged"] + [c["survivor"]]))
            for m in c["merged"]:
                sv["items"] = sorted(set(sv["items"]) | set(self.concepts[m]["items"]))
                sv["scopes"] = sorted(set(sv["scopes"]) | set(self.concepts[m]["scopes"]))
        self.items = {i["id"]: dict(i, ref=self.merged.get(i["ref"], i["ref"])) for i in data["items"]}
        self.classes = {c["id"]: c for c in cand.get("classes", [])}
        self.proposed_categories = {c["id"]: c for c in cand.get("categories", [])}
        # Types the owner adopted live in the Core vocabulary with their semantics; only the rest stay proposals.
        self.semantics = self.vocab.get("relationship_semantics", {})
        record = (cand.get("schema_extension") or {}).get("types", {})
        self.extension = {k: v for k, v in record.items() if k not in self.vocab["relationship_types"]}
        self.adopted_types = sorted(k for k in record if k in self.semantics)
        self.not_staged = {n["ref"]: n for n in data["not_staged"]}
        self.scans = overlay.get("scan_extractions", [])
        for s in self.scans:  # a bounded extraction of one page: its items join the approved inventory view
            for it in s.get("items", []):
                self.items[it["id"]] = dict(it, source_id=s["source_id"], page_id=s["page_id"], pdf_page=s["pdf_page"],
                                            printed_page=s["printed_page"], review_status="pending_editorial")
            for c in s.get("concepts", []):  # concepts the page promotes from not_staged, or proposes new
                self.not_staged.pop(c["ref"], None)
                self.concepts[c["ref"]] = {"ref": c["ref"], "label": c["label"], "type": c["type"], "category": c.get("category"), "kind": "staged",
                                           "scopes": c.get("scopes", []), "items": [i["id"] for i in s["items"] if i.get("ref") == c["ref"]],
                                           "parent_core_concept": c.get("parent_core_concept"), "type_basis": "scan-extraction",
                                           "admitted_from": s["page_id"], "decided_by": None, "question": None, "result": c.get("result", "scan_extracted")}
            for it in s.get("items", []):  # items for concepts that were already staged
                c = self.concepts.get(it.get("ref"))
                if c and it["id"] not in c["items"]:
                    c["items"] = sorted(set(c["items"]) | {it["id"]})
        self.scoped = sorted(r for r, c in self.concepts.items() if c["scopes"] and c["kind"] == "staged"
                             and r not in self.merged and r not in self.index_only)
        self.labels = {}
        for g in self.core.values():
            for name in [g["label"].get("en")] + list(g.get("aliases", [])):
                if name:
                    self.labels.setdefault(norm(name), g["id"])
        for c in data["concepts"]:
            self.labels.setdefault(norm(c["label"]["en"]), c["ref"])

    def known(self, ref):
        return (ref in self.concepts or ref in self.core or ref in self.classes or ref in self.not_staged
                or ref in self.proposed_categories)

    def node_type(self, ref):
        """Type after the type audit (final type when reviewed)."""
        audit = next((a for a in self.cand.get("type_audit", []) if a["ref"] == ref), None)
        if audit:
            return audit.get("final_type", audit["proposed_type"])
        if ref in self.classes:
            return self.classes[ref]["node_type"]
        if ref in self.core:
            return self.core[ref]["type"]
        return (self.concepts.get(ref) or {}).get("type", "concept")

    def label(self, ref):
        if ref in self.proposed_categories:
            return self.proposed_categories[ref]["label"]["en"]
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

    overlay = cand.get("editorial_overlay") or {}
    for c in overlay.get("consolidations", []):
        w = f"consolidation into {c.get('survivor')}"
        for r in [c.get("survivor")] + c.get("merged", []):
            if ctx.concepts.get(r, {}).get("kind") != "staged":
                problems.append(f"{w}: {r} is not a staged concept")
        if not c.get("label", {}).get("en") or not c.get("label", {}).get("th"):
            problems.append(f"{w}: consolidated label needs English and Thai")
        if len(c.get("rationale") or "") < 40 or not c.get("case"):
            problems.append(f"{w}: rationale and case id required")
    for r, x in ctx.index_only.items():
        if ctx.concepts.get(r, {}).get("kind") != "staged":
            problems.append(f"index-only {r}: not a staged concept")
        if len(x.get("rationale") or "") < 40 or not x.get("case"):
            problems.append(f"index-only {r}: rationale and case id required")
        for i in x.get("retained_claims", []):
            if i not in ctx.items:
                problems.append(f"index-only {r}: retained claim {i} is not an approved item")
    for s in ctx.scans:
        w = f"scan extraction {s.get('page_id')}"
        v = s.get("verification") or {}
        if v.get("kind") not in {"provisional_self_review", "independent_review", "owner"} or not v.get("method") or v.get("by") is None:
            problems.append(f"{w}: verification needs by, kind and method")
        if v.get("kind") == "provisional_self_review" and v.get("independent"):
            problems.append(f"{w}: a self-review is never independent")
        if not s.get("authorization"):
            problems.append(f"{w}: the owner authorization it rests on must be cited")
        for it in s.get("items", []):
            if not re.fullmatch(re.escape(s["page_id"]) + r"-x\d{3}", it.get("id", "")):
                problems.append(f"{w}: item id {it.get('id')} must be {s['page_id']}-xNNN")
            if len(it.get("gloss_en") or "") < 20 or not it.get("label") or not it.get("kind") or not it.get("locator"):
                problems.append(f"{w}: item {it.get('id')} needs label, kind, locator and an English gloss")
            if it.get("ref") and it["ref"] not in ctx.concepts:
                problems.append(f"{w}: item {it['id']} points at unknown concept {it['ref']}")
        for c in s.get("concepts", []):
            if c["ref"] in {x["ref"] for x in ctx.data["concepts"]}:
                problems.append(f"{w}: {c['ref']} is already staged")
            if c["ref"] not in {n["ref"] for n in ctx.data["not_staged"]} and not c.get("new"):
                problems.append(f"{w}: {c['ref']} is neither a not_staged concept nor marked new")
            if not c.get("label", {}).get("en") or not c.get("label", {}).get("th"):
                problems.append(f"{w}: {c['ref']} needs English and Thai labels")
            if c["type"] not in nt:
                problems.append(f"{w}: {c['ref']} type {c['type']} not in Core vocabulary")
    for name, t in ctx.extension.items():
        w = f"schema extension {name}"
        if name in vt:
            problems.append(f"{w}: already in Core vocabulary")
        if len(t.get("definition") or "") < 30:
            problems.append(f"{w}: definition required")
        if not isinstance(t.get("symmetric"), bool):
            problems.append(f"{w}: symmetric must be true or false")
        for k in ("domain", "range"):
            bad = [x for x in t.get(k, []) if x not in nt]
            if not t.get(k) or bad:
                problems.append(f"{w}: {k} must list Core node types {bad}")
        if not t.get("inverse_label") or not t.get("label_th"):
            problems.append(f"{w}: inverse_label and label_th required for rendering")
    for cid, c in ctx.proposed_categories.items():
        w = f"category {cid}"
        if cid in ctx.categories:
            problems.append(f"{w}: already exists in Core")
        if not c.get("label", {}).get("en") or not c.get("label", {}).get("th"):
            problems.append(f"{w}: label needs English and Thai")
        for p in c.get("parents", []):
            if p not in ctx.categories:
                problems.append(f"{w}: unknown parent category {p}")
        for ch in c.get("children", []):
            if ch not in ctx.categories:
                problems.append(f"{w}: unknown child category {ch}")
        if c.get("navigation_parent") not in ctx.core:
            problems.append(f"{w}: navigation_parent must be a Core concept (the anchor needs a permanent ID at ingestion)")
        if c.get("review_status") not in REVIEW_STATUS or len(c.get("rationale") or "") < 40:
            problems.append(f"{w}: review_status and rationale required")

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
        if not (c.get("parent") in ctx.core or c.get("parent") in ctx.classes or c.get("parent") in ctx.not_staged
                or c.get("parent") in ctx.proposed_categories):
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
            if mref in ctx.merged or mref in ctx.index_only:
                problems.append(f"{w}: member {mref} is consolidated or index-only")
            if mref in ctx.not_staged and m.get("review_status") != "blocked_on_editorial":
                problems.append(f"{w}: member {mref} has no approved item, so it must be blocked_on_editorial")
            check_evidence(ctx, f"{w} member {mref}", m.get("evidence", {}), m.get("tier"), m.get("review_status"), [mref], problems, warnings)
        check_evidence(ctx, w, c.get("evidence", {}), c.get("tier"), c.get("review_status"), [], problems, warnings)

    placed = set()
    for pl in cand["placements"]:
        w = f"placement {pl.get('ref')}"
        if pl.get("ref") not in ctx.scoped:
            problems.append(f"{w}: only staged scope concepts can be placed (not consolidated or index-only)")
        key = (pl["ref"], bool(pl.get("secondary")))
        if key in placed:
            problems.append(f"{w}: placed twice")
        placed.add(key)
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
        if r["type"] in ctx.extension:
            if r.get("review_status") not in {"blocked_on_schema", "held", "rejected"}:
                problems.append(f"{w}: proposed type {r['type']} is not yet in the Core vocabulary, so it must be blocked_on_schema")
        elif r["type"] not in vt:
            problems.append(f"{w}: type {r['type']} not in Core vocabulary")
        if r["from"] == r["to"]:
            problems.append(f"{w}: self relationship")
        for e in (r["from"], r["to"]):
            if not ctx.known(e):
                problems.append(f"{w}: unknown endpoint {e}")
            if e in ctx.not_staged and r.get("review_status") not in {"blocked_on_editorial", "rejected", "held"}:
                problems.append(f"{w}: endpoint {e} has no approved item, so it must be blocked_on_editorial")
            if e in ctx.merged:
                problems.append(f"{w}: endpoint {e} was consolidated into {ctx.merged[e]}; use the survivor")
            if e in ctx.index_only and r.get("review_status") not in CLOSED:
                problems.append(f"{w}: endpoint {e} is index-only, so the link must be held or rejected")
        if r.get("review_status") not in REVIEW_STATUS:
            problems.append(f"{w}: review_status invalid")
        if len(r.get("rationale") or "") < 40:
            problems.append(f"{w}: rationale too short")
        if r["type"] in ctx.extension or r["type"] in ctx.semantics:
            t = ctx.extension.get(r["type"]) or ctx.semantics[r["type"]]
            for e, side in ((r["from"], "domain"), (r["to"], "range")):
                if ctx.node_type(e) not in t[side]:
                    problems.append(f"{w}: {ctx.label(e)} is typed {ctx.node_type(e)}, outside the {side} of {r['type']}")
        if "qualifier" in r and len(r["qualifier"] or "") < 15:
            problems.append(f"{w}: qualifier too short to carry the context")
        if r["type"] == "associated_with" and r.get("tier") != "textbook":
            problems.append(f"{w}: associated_with is accepted only when a textbook passage states the association")
        check_evidence(ctx, w, r.get("evidence", {}), r.get("tier"), r.get("review_status"), [r["from"], r["to"]], problems, warnings)

    audited = {}
    for a in cand["type_audit"]:
        audited[a["ref"]] = a
        if a["proposed_type"] not in nt or a.get("final_type", a["proposed_type"]) not in nt:
            problems.append(f"type audit {a['ref']}: type not in Core vocabulary")
        if "decision" in a and a["decision"] not in DECISIONS:
            problems.append(f"type audit {a['ref']}: decision {a['decision']} invalid")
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
    for r in approved_relationships(ctx) + [r for r in cand["relationships"] if r.get("review_status") not in CLOSED]:
        if r["type"] in HIERARCHICAL:
            up.setdefault(r["from"], set()).add(r["to"])
        elif r["type"] == "includes":
            up.setdefault(r["to"], set()).add(r["from"])
    for pl in cand["placements"]:
        if pl.get("review_status") not in CLOSED:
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


def validate_decisions(ctx, ledger):
    """The review ledger: exactly one decision per case of the reviewed batch, each pointing at what it produced."""
    problems = []
    rv = ledger.get("reviewer") or {}
    if rv.get("independent") is not False or rv.get("kind") not in {"provisional_self_review", "independent_review", "owner"}:
        problems.append("decisions: reviewer must state kind and independent (true only for a reviewer other than the proposer)")
    if rv.get("kind") == "provisional_self_review" and rv.get("independent"):
        problems.append("decisions: a self-review is never independent")
    cases = ledger.get("batch", {}).get("case_ids", [])
    if len(set(cases)) != len(cases) or not cases:
        problems.append("decisions: batch.case_ids must be a non-empty list without duplicates")
    seen = {}
    produced = set()
    for c in ctx.cand["classes"]:
        produced.add(c["id"])
    produced |= {r["id"] for r in ctx.cand["relationships"]} | set(ctx.proposed_categories) | set(ctx.extension) | set(ctx.adopted_types)
    produced |= {f"placement:{pl['ref']}" + (":secondary" if pl.get("secondary") else "") for pl in ctx.cand["placements"]}
    produced |= {f"index_only:{r}" for r in ctx.index_only} | {f"consolidation:{s}" for s in {v for v in ctx.merged.values()}}
    produced |= {f"type_audit:{a['ref']}" for a in ctx.cand["type_audit"]} | {f"unresolved:{u['id']}" for u in ctx.cand["unresolved"] if u.get("id")}
    produced |= {f"rejected:{x['id']}" for x in ctx.cand["rejected"] if x.get("id")}
    produced |= {f"alias_removal:{x['ref']}" for x in (ctx.cand.get("editorial_overlay") or {}).get("alias_removals", [])}
    for d in ledger.get("decisions", []):
        w = f"decision {d.get('case')}"
        if d.get("case") in seen:
            problems.append(f"{w}: decided twice")
        seen[d.get("case")] = d
        if d.get("case") not in cases:
            problems.append(f"{w}: not a case of the reviewed batch")
        if d.get("decision") not in DECISIONS:
            problems.append(f"{w}: decision must be one of {sorted(DECISIONS)}")
        if d.get("verification") not in VERIFICATION:
            problems.append(f"{w}: verification must be one of {sorted(VERIFICATION)}")
        if len(d.get("rationale") or "") < 40:
            problems.append(f"{w}: rationale too short")
        if not d.get("results"):
            problems.append(f"{w}: results must name what the decision produced or kept")
        for r in d.get("results", []):
            if r not in produced:
                problems.append(f"{w}: result {r} is not in the candidates")
    for c in cases:
        if c not in seen:
            problems.append(f"decisions: case {c} has no decision")
    referenced = {r for d in ledger.get("decisions", []) for r in d.get("results", [])}
    for r in ctx.cand["relationships"]:
        if r["review_status"] == "pending":
            problems.append(f"decisions: relationship {r['id']} is still pending after review")
        if r["id"] not in referenced:
            problems.append(f"decisions: relationship {r['id']} is not covered by any decision")
    for a in ctx.cand["type_audit"]:
        if "decision" not in a:
            problems.append(f"decisions: type audit row {a['ref']} has no decision")
    # Confirmation pass: every provisional acceptance is confirmed or flagged for independent review, with a reason.
    needs = {r["id"] for r in ctx.cand["relationships"] if r["review_status"] == "accepted_provisional"} | \
            {c["id"] for c in ctx.classes.values() if c["review_status"] == "accepted_provisional"}
    confirmed = {}
    for c in ledger.get("confirmations", []):
        w = f"confirmation {c.get('ref')}"
        if c.get("ref") in confirmed:
            problems.append(f"{w}: listed twice")
        confirmed[c.get("ref")] = c
        if c.get("ref") not in needs:
            problems.append(f"{w}: not a provisional acceptance")
        if c.get("level") not in CONFIRMATION:
            problems.append(f"{w}: level must be one of {sorted(CONFIRMATION)}")
        if len(c.get("rationale") or "") < 40:
            problems.append(f"{w}: rationale too short")
    for ref in sorted(needs - set(confirmed)):
        problems.append(f"confirmations: provisional acceptance {ref} was neither confirmed nor flagged")
    return problems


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
    ok = LIVE | (BLOCKED if include_blocked else set())
    for cid, c in ctx.proposed_categories.items():
        if c["review_status"] in ok:
            out[cid] = c["navigation_parent"]
    rank = {"source": 0, "textbook": 0, "inferred": 2, "external": 1, "textbook_unreviewed": 3}
    hier = [(r.get("tier", r.get("basis")), r["id"], r) for r in approved_relationships(ctx)]
    hier += [(r["tier"], r["id"], r) for r in ctx.cand["relationships"] if r["review_status"] in ok]
    for tier, rid, r in sorted(hier, key=lambda x: (-rank.get(x[0], 9), x[1])):  # strongest written last, so it wins
        if r["type"] in HIERARCHICAL:
            child, parent = r["from"], r["to"]
        elif r["type"] == "includes":
            child, parent = r["to"], r["from"]
        else:
            continue
        if child in ctx.scoped and parent != child and parent not in ctx.index_only and parent not in ctx.merged:
            out[child] = parent
    for pl in ctx.cand["placements"]:  # explicit navigation decisions override relationship-derived placement
        if pl["review_status"] in ok and not pl.get("secondary"):
            out[pl["ref"]] = pl["parent"]
    for c in ctx.cand["classes"]:
        if c["review_status"] not in ok:
            continue
        out[c["id"]] = c["parent"]
        for m in c["members"]:
            if m.get("review_status", c["review_status"]) in ok:
                out[m["ref"]] = c["id"]
    return out


def final_type(a):
    return a.get("final_type", a["proposed_type"])


def approved_relationships(ctx):
    """Approved relationships with consolidated endpoints remapped. Links that touch an index-only heading are reported, not counted."""
    out = []
    for r in ctx.data["relationships"]:
        f, t = ctx.merged.get(r["from"], r["from"]), ctx.merged.get(r["to"], r["to"])
        if f in ctx.index_only or t in ctx.index_only:
            continue
        out.append(dict(r, **{"from": f, "to": t}))
    return out


def dangling_approved(ctx):
    return [r for r in ctx.data["relationships"] if r["from"] in ctx.index_only or r["to"] in ctx.index_only]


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

    approved = approved_relationships(ctx)
    live = [r for r in ctx.cand["relationships"] if r["review_status"] in LIVE]
    blocked = [r for r in ctx.cand["relationships"] if r["review_status"] in BLOCKED]
    member_links = [{"from": m["ref"], "to": c["id"]} for c in ctx.cand["classes"] if c["review_status"] in LIVE
                    for m in c["members"] if m.get("review_status", c["review_status"]) in LIVE]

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
                       "proposed_changes": sum(1 for a in ctx.cand["type_audit"] if a["proposed_type"] != ctx.concepts[a["ref"]]["type"]),
                       "final_changes": sum(1 for a in ctx.cand["type_audit"] if final_type(a) != ctx.concepts[a["ref"]]["type"]),
                       "decisions": {d: sum(1 for a in ctx.cand["type_audit"] if a.get("decision") == d) for d in sorted(DECISIONS)}},
        "staged_after_overlay": {"scoped": len(scoped), "consolidated_away": len(ctx.merged), "index_only": len(ctx.index_only)},
    }


# ---------------------------------------------------------------- 3. build: review batch, report, preview

def review_cases(ctx):
    cases = []
    for c in ctx.proposed_categories.values():
        cases.append({"id": f"CASE-{digest('category', c['id'])}", "kind": "category", "ref": c["id"], "status": c["review_status"],
                      "question": c["question"]})
    if ctx.extension:
        cases.append({"id": f"CASE-{digest('schema', *sorted(ctx.extension))}", "kind": "schema_extension", "ref": ",".join(sorted(ctx.extension)),
                      "status": (ctx.cand.get("schema_extension") or {}).get("review_status", "pending"),
                      "question": "Adopt the proposed relationship types " + ", ".join(sorted(ctx.extension)) + " in the Core vocabulary?"})
    for c in ctx.cand["classes"]:
        cases.append({"id": f"CASE-{digest(c['id'])}", "kind": "class", "ref": c["id"], "status": c["review_status"],
                      "question": c["question"]})
    for r in ctx.cand["relationships"]:
        cases.append({"id": f"CASE-{digest(r['id'])}", "kind": "relationship", "ref": r["id"], "status": r["review_status"],
                      "question": f"{ctx.label(r['from'])} {r['type']} {ctx.label(r['to'])} ({r['tier']}). Accept?"})
    for pl in ctx.cand["placements"]:
        sec = pl.get("secondary")
        cases.append({"id": f"CASE-{digest('place', pl['ref'], *(['secondary'] if sec else []))}", "kind": "placement", "ref": pl["ref"], "status": pl["review_status"],
                      "question": f"Place {ctx.label(pl['ref'])} under {ctx.label(pl['parent'])} in navigation ({'secondary, keeping its primary parent' if sec else 'primary'}; not a semantic link)?"})
    changes = [a for a in ctx.cand["type_audit"] if a["proposed_type"] != ctx.concepts[a["ref"]]["type"]]
    if changes and not all("decision" in a for a in ctx.cand["type_audit"]):
        cases.append({"id": f"CASE-{digest('type-audit', *[a['ref'] for a in changes])}", "kind": "type_audit", "ref": "type_audit",
                      "status": "pending", "question": f"Accept the {len(changes)} node-type changes in the type audit table?"})
    for u in ctx.cand["unresolved"]:
        cases.append({"id": f"CASE-{digest('open', u['question'])}", "kind": "open_question", "ref": ",".join(u.get("refs", [])),
                      "status": u.get("status", "pending"), "question": u["question"]})
    resolved = set(ctx.merged) | set(ctx.index_only) | set(ctx.merged.values()) | set((ctx.cand.get("editorial_overlay") or {}).get("resolved_cases", []))
    for c in ctx.data["concepts"]:
        if c["scopes"] and c.get("question") and not c.get("decided_by") and c["ref"] not in resolved:
            cases.append({"id": f"CASE-{digest('editorial', c['ref'])}", "kind": "editorial_ontology_case", "ref": c["ref"],
                          "status": "pending", "question": c["question"]})
    return sorted(cases, key=lambda c: (c["kind"], c["id"]))


def open_cases(cases):
    return [c for c in cases if c["status"] not in {"accepted_provisional", "accepted", "rejected"}]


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


def report_md(ctx, m, problems, warnings, ledger=None):
    sc, dp = m["semantic_coverage"], m["classification_depth"]
    L = ctx.label
    ov = ctx.cand.get("editorial_overlay") or {}
    title = ctx.cand.get("title", "Ontology enrichment: Development and Settlement geography")
    lines = [f"# {title}", "",
             "Generated by `enrich.py build` from `scope-input.json`, `candidates.json`" + (" and `review-decisions.json`" if ledger else "") +
             ". Candidates come from AI-assisted discovery; this report is the deterministic validation. Nothing here is Core data.", ""]
    if ledger:
        rv = ledger["reviewer"]
        lines += [f"Review: {rv['name']}, {rv['kind'].replace('_', ' ')} ({'independent' if rv['independent'] else 'not independent'}), {rv['date']}. "
                  + rv.get("note", ""), ""]
    lines += [f"Validation: {len(problems)} errors, {len(warnings)} warnings.", "",
              "Status key: `accepted_provisional` = accepted in self-review, still needs independent or owner confirmation; "
              "`blocked_on_schema` = waits for a vocabulary decision; `blocked_on_editorial` = waits for an unreviewed page; `held` = not asserted now.", "",
              "## Semantic relationship coverage", "",
              f"Staged concepts in scope: {m['staged_after_overlay']['scoped']} (after {m['staged_after_overlay']['consolidated_away']} consolidated away and "
              f"{m['staged_after_overlay']['index_only']} made index-only).", "",
              "| | Staged concepts with a typed relationship | Share |", "|---|---|---|"]
    for k, t in (("before", "Before (approved only)"), ("after_pending_semantic", "After review, live candidates"),
                 ("after_pending_semantic_and_classification", "After, plus class membership"),
                 ("after_including_blocked", "After, if blocked items clear (schema or editorial)")):
        lines.append(f"| {t} | {sc[k]['concepts']} of {sc[k]['of']} | {sc[k]['share']:.0%} |")
    lines += ["", "| Scope | Staged | Linked before | Linked after (live) |", "|---|---|---|---|"]
    for s_, v in sc["by_scope"].items():
        lines.append(f"| {s_} | {v['staged']} | {v['linked_before']} | {v['linked_after']} |")
    lines += ["", "## Classification depth", "", "| | Mean | Max | Attached directly to a discipline anchor |", "|---|---|---|---|"]
    for k, t in (("before", "Before"), ("after_pending", "After review"), ("after_including_blocked", "After, if blocked items clear")):
        lines.append(f"| {t} | {dp[k]['mean']} | {dp[k]['max']} | {dp[k]['attached_directly_to_discipline']} |")
    if ledger:
        lines += ["", "## Review decisions", "", "| Case | Decision | Verification | Rationale | Results |", "|---|---|---|---|---|"]
        for d in sorted(ledger["decisions"], key=lambda d: d["case"]):
            lines.append(f"| {d['case']} | {d['decision']} | {d['verification']} | {d['rationale']} | {', '.join('`' + r + '`' for r in d['results'])} |")
        counts = {k: sum(1 for d in ledger["decisions"] if d["decision"] == k) for k in sorted(DECISIONS)}
        lines += ["", "Decisions: " + ", ".join(f"{v} {k}" for k, v in counts.items()) + f" ({len(ledger['decisions'])} cases)."]
    if ledger and ledger.get("confirmations"):
        cf = ledger["confirmations"]
        lines += ["", "## Confirmation pass over provisional acceptances", "",
                  f"{sum(1 for c in cf if c['level'] == 'confirmed')} confirmed by the acting lead (still provisional: the reviewer is not independent) and "
                  f"{sum(1 for c in cf if c['level'] == 'flagged')} flagged for the independent ChatGPT review.", "",
                  "| Item | Level | Why |", "|---|---|---|"]
        by_id = {r["id"]: f"{L(r['from'])} {r['type']} {L(r['to'])}" for r in ctx.cand["relationships"]}
        by_id.update({k: f"class {v['label']['en']}" for k, v in ctx.classes.items()})
        for c in sorted(cf, key=lambda c: (c["level"], c["ref"])):
            lines.append(f"| {by_id.get(c['ref'], c['ref'])} `{c['ref']}` | {c['level']} | {c['rationale']} |")
    if ov:
        lines += ["", "## Editorial overlay", "", "Applied on top of `scope-input.json` without changing the editorial files; ingestion must carry the same decisions.", ""]
        for c in ov.get("consolidations", []):
            lines.append(f"- Consolidated {', '.join(L(x) + ' `' + x + '`' for x in c['merged'])} into `{c['survivor']}` "
                         f"\"{c['label']['en']}\" ({c['label']['th']}), {c['case']}: {c['rationale']}")
        for r, x in sorted(ctx.index_only.items()):
            lines.append(f"- Index-only: {L(r)} `{r}`, {x['case']}: {x['rationale']}"
                         + (f" Claims kept as evidence: {', '.join('`' + i + '`' for i in x.get('retained_claims', []))}." if x.get("retained_claims") else ""))
        for x in ov.get("alias_removals", []):
            lines.append(f"- Alias removed: \"{x['alias']}\" from {L(x['ref'])} `{x['ref']}`, {x['case']}: {x['rationale']}")
        dang = dangling_approved(ctx)
        if dang:
            lines.append("- Approved relationships that touch an index-only heading and are no longer counted: " +
                         ", ".join(f"`{r['id']}` ({L(r['from'])} {r['type']} {L(r['to'])})" for r in dang) + ".")
    if ctx.extension:
        se = ctx.cand["schema_extension"]
        lines += ["", "## Proposed relationship types (schema extension, not adopted)", "", se.get("note", ""), "",
                  "| Type | Definition | Domain | Range | Symmetric | Inverse label | Thai |", "|---|---|---|---|---|---|---|"]
        for name, t in sorted(ctx.extension.items()):
            lines.append(f"| `{name}` | {t['definition']} | {', '.join(t['domain'])} | {', '.join(t['range'])} | {t['symmetric']} | {t['inverse_label']} | {t['label_th']} |")
    if ctx.adopted_types:
        lines += ["", "## Adopted relationship types", "",
                  "Declared in `03_Atlas_Core/data/vocabulary.json` (`relationship_semantics`) with domain, range, direction and evidence rules, "
                  "and enforced by the Core checks. The enrichment validator applies the same domain and range.", "",
                  "| Type | Domain | Range | Inverse label | Acyclic |", "|---|---|---|---|---|"]
        for name in ctx.adopted_types:
            t = ctx.semantics[name]
            lines.append(f"| `{name}` | {', '.join(t['domain'])} | {', '.join(t['range'])} | {t['inverse_label']} | {t.get('acyclic', False)} |")
    if ctx.proposed_categories:
        lines += ["", "## Proposed navigation categories", ""]
        for c in ctx.proposed_categories.values():
            lines += [f"- `{c['id']}` {c['label']['en']} ({c['label']['th']}), parents {', '.join(c['parents'])}, children {', '.join(c['children']) or 'none'}, "
                      f"status `{c['review_status']}`. {c['rationale']}"]
    lines += ["", "## Intermediate classes", ""]
    for c in ctx.cand["classes"]:
        lines += [f"### {c['label']['en']} ({c['label']['th']}) `{c['id']}`",
                  f"Type `{c['node_type']}`, parent {L(c['parent'])}, members `{c['member_type']}`"
                  + (", members may overlap" if c.get("exclusive") is False else "") + f", tier `{c['tier']}`, status `{c['review_status']}`.", "",
                  c["rationale"], "", f"Evidence: {evidence_md(ctx, c['evidence'])}", "",
                  "| Member | Tier | Status | Evidence |", "|---|---|---|---|"]
        for mm in c["members"]:
            lines.append(f"| {L(mm['ref'])} | {mm['tier']} | {mm.get('review_status', c['review_status'])} | {evidence_md(ctx, mm['evidence'])} |")
        lines.append("")
    lines += ["## Navigation placements", "", "Navigation only: no semantic relationship. A secondary placement keeps the concept's primary parent.", "",
              "| Concept | Parent | Primary or secondary | Tier | Status | Rationale | Evidence |", "|---|---|---|---|---|---|---|"]
    for pl in sorted(ctx.cand["placements"], key=lambda x: (L(x["ref"]), bool(x.get("secondary")))):
        lines.append(f"| {L(pl['ref'])} | {L(pl['parent'])} | {'secondary' if pl.get('secondary') else 'primary'} | {pl['tier']} | {pl['review_status']} | "
                     f"{pl['rationale']} | {evidence_md(ctx, pl['evidence'])} |")
    lines += ["", "## Relationships", "", "| From | Type | To | Tier | Status | Qualifier | Rationale | Evidence |", "|---|---|---|---|---|---|---|---|"]
    order = {s_: i for i, s_ in enumerate(["accepted", "accepted_provisional", "pending", "blocked_on_schema", "blocked_on_editorial", "held", "rejected"])}
    for r in sorted(ctx.cand["relationships"], key=lambda r: (order.get(r["review_status"], 9), L(r["from"]))):
        lines.append(f"| {L(r['from'])} | {r['type']} | {L(r['to'])} | {r['tier']} | {r['review_status']} | {r.get('qualifier', '')} | "
                     f"{r['rationale']} | {evidence_md(ctx, r['evidence'])} |")
    lines += ["", "## Type audit", "", "| Concept | Current | Proposed | Final | Decision | Rationale |", "|---|---|---|---|---|---|"]
    for a in sorted(ctx.cand["type_audit"], key=lambda a: L(a["ref"])):
        cur = ctx.concepts[a["ref"]]["type"]
        if a["proposed_type"] != cur or final_type(a) != cur or a.get("decision") not in {None, "accept"}:
            lines.append(f"| {L(a['ref'])} | {cur} | {a['proposed_type']} | {final_type(a)} | {a.get('decision', 'pending')} | {a.get('review_rationale') or a['rationale']} |")
    ta = m["type_audit"]
    lines += ["", f"{ta['audited']} staged concepts audited; {ta['proposed_changes']} changes proposed, {ta['final_changes']} after review. "
              "Rows that keep their current type with no change are omitted.", "",
              "## Considered and not proposed", "", "| Idea | Why not |", "|---|---|"]
    for x in ctx.cand["rejected"]:
        lines.append(f"| {L(x['from'])} {x.get('type', '?')} {L(x['to'])} | {x['reason']} |")
    lines += ["", "## Unresolved", ""]
    for u in ctx.cand["unresolved"]:
        lines.append(f"- {('**' + u['status'] + '** ') if u.get('status') else ''}{u['question']}" + (f" Resolution: {u['resolution']}" if u.get("resolution") else ""))
    live_ends = {e for x in approved_relationships(ctx) + [y for y in ctx.cand["relationships"] if y["review_status"] in LIVE] for e in (x["from"], x["to"])}
    still = [L(r) for r in ctx.scoped if r not in live_ends]
    lines += ["", f"Staged concepts without a live typed relationship ({len(still)}): " + ", ".join(sorted(still)) + ".", ""]
    if problems or warnings:
        lines += ["## Validation messages", ""] + [f"- error: {p}" for p in problems] + [f"- warning: {w}" for w in warnings] + [""]
    return "\n".join(lines)


def cases_md(cases):
    lines = ["# Ontology review batch: open cases (Development and Settlement)", "",
             "Cases still open after the recorded review. Answer each by id with `accept`, `reject` or `change: <what>`. "
             "Blocked cases need a schema or editorial decision first.", ""]
    for c in open_cases(cases):
        lines += [f"- **{c['id']}** ({c['kind']}, {c['status']}): {c['question']}"]
    return "\n".join(lines) + "\n"


def view_model(ctx):
    nodes, edges = {}, []

    def add(ref):
        if ref in nodes:
            return
        if ref in ctx.proposed_categories:
            c = ctx.proposed_categories[ref]
            nodes[ref] = {"id": ref, "label": c["label"], "kind": "category", "type": "discipline", "status": c["review_status"], "items": 0, "scopes": ["settlement"]}
        elif ref in ctx.classes:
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
            nodes[ref] = {"id": ref, "label": c["label"], "kind": c["kind"], "type": final_type(audit) if audit else c["type"],
                          "items": len(c.get("items", [])), "scopes": c["scopes"], "pending": bool(c.get("question")) and not c.get("decided_by") and ref not in set(ctx.merged.values())
                          and ref not in (ctx.cand.get("editorial_overlay") or {}).get("resolved_cases", []),
                          "pages": sorted({f"{ctx.items[i]['source_id']} p.{ctx.items[i]['printed_page']}" for i in c.get("items", []) if i in ctx.items})[:6]}

    for ref in ctx.scoped:
        add(ref)
    parents = parents_after(ctx, True)
    for ref in list(ctx.scoped) + list(ctx.classes) + list(ctx.proposed_categories):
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
    for pl in ctx.cand["placements"]:
        if pl.get("secondary") and pl["review_status"] not in CLOSED:
            add(pl["parent"])
            edges.append({"from": pl["parent"], "to": pl["ref"], "layer": "class", "type": "navigation", "status": pl["review_status"], "secondary": True})
    for r in approved_relationships(ctx):
        add(r["from"]), add(r["to"])
        edges.append({"from": r["from"], "to": r["to"], "layer": "approved", "type": r["type"], "tier": r["basis"]})
    for r in ctx.cand["relationships"]:
        if r["review_status"] in CLOSED:
            continue
        add(r["from"]), add(r["to"])
        edges.append({"from": r["from"], "to": r["to"], "layer": "candidate", "type": r["type"], "tier": r["tier"], "status": r["review_status"], "id": r["id"],
                      "rationale": r["rationale"] + (" Context: " + r["qualifier"] if r.get("qualifier") else "")})
    for c in ctx.cand["classes"]:
        add(c["parent"])
    return {"nodes": [nodes[k] for k in sorted(nodes)], "edges": sorted(edges, key=lambda e: (e["layer"], e["from"], e["to"], e["type"])),
            "scopes": {k: v["label"] for k, v in ctx.data["scopes"].items()}}


# ---------------------------------------------------------------- 4. integration dry run (no IDs, no Core writes)

def integration_dry_run(ctx, website_dir, include_blocked=False, strengths=None):
    """Project the reviewed candidates onto Core as the renderer would receive them, check the data contract, and list what
    ingestion still needs. Provisional ids stay provisional; nothing is written to Core or the website."""
    website_dir = Path(website_dir)
    ok = LIVE | (BLOCKED if include_blocked else set())
    clusters = load(website_dir / "clusters.json")
    cluster_of_cat = {c["category_hint"]: c["id"] for c in clusters if c.get("category_hint")}
    cats = dict(ctx.categories)
    for cid, c in ctx.proposed_categories.items():
        if c["review_status"] in ok:
            cats[cid] = {"id": cid, "label": c["label"]["en"], "parents": c["parents"], "anchor": None}
    core_branch = {m["concept_id"]: m["cluster_id"] for m in load(website_dir / "spatial_memberships.json") if m.get("placement") == "primary"}

    def branch_of_cat(cid, seen=()):
        if cid in cluster_of_cat:
            root = cid
            while cats.get(root, {}).get("parents"):
                root = cats[root]["parents"][0]
            return cluster_of_cat.get(root, cluster_of_cat[cid])
        parents = cats.get(cid, {}).get("parents", [])
        return branch_of_cat(parents[0], seen + (cid,)) if parents and cid not in seen else None

    def top(cluster):
        by = {c["id"]: c for c in clusters}
        while cluster and by.get(cluster, {}).get("parent_cluster"):
            cluster = by[cluster]["parent_cluster"]
        return cluster

    nodes = {}
    for ref in ctx.scoped:
        c = ctx.concepts[ref]
        nodes[ref] = {"id": ref, "label": c["label"], "type": ctx.node_type(ref), "category": c["category"], "kind": "staged",
                      "branch": top(branch_of_cat(c["category"])), "cluster": branch_of_cat(c["category"])}
    for cid, c in ctx.classes.items():
        if c["review_status"] in ok:
            nodes[cid] = {"id": cid, "label": c["label"], "type": c["node_type"], "category": None, "kind": "class", "branch": None}
    live_rels = [r for r in ctx.cand["relationships"] if r["review_status"] in ok] + approved_relationships(ctx)
    for r in live_rels:  # staged concepts from other scopes that these links need (they arrive with their own scope's ingestion)
        for e in (r["from"], r["to"]):
            c = ctx.concepts.get(e)
            if c and c["kind"] == "staged" and e not in nodes and e not in ctx.merged and e not in ctx.index_only:
                nodes[e] = {"id": e, "label": c["label"], "type": ctx.node_type(e), "category": c["category"], "kind": "context",
                            "branch": top(branch_of_cat(c["category"])), "cluster": branch_of_cat(c["category"])}
            elif e in ctx.not_staged and e not in nodes:
                n = ctx.not_staged[e]
                nodes[e] = {"id": e, "label": n["label"], "type": "concept", "category": None, "kind": "awaiting_editorial", "branch": None}
    for cid, c in ctx.proposed_categories.items():
        if c["review_status"] in ok:
            nodes["anchor:" + cid] = {"id": "anchor:" + cid, "label": c["label"], "type": "discipline", "category": cid, "kind": "category_anchor",
                                      "branch": top(branch_of_cat(c["parents"][0]))}
    parents = parents_after(ctx, include_blocked)
    for cid, n in nodes.items():  # classes take the branch of their navigation parent
        if n["branch"] is None:
            p, hops = parents.get(cid), 0
            while p and hops < 10:
                if p in ctx.proposed_categories:
                    p = "anchor:" + p
                b = nodes.get(p, {}).get("branch") or top(core_branch.get(p))
                if b:
                    n["branch"] = b
                    break
                p, hops = parents.get(p), hops + 1
    rels = [r for r in ctx.cand["relationships"] if r["review_status"] in ok]
    edges = [{"id": r["id"], "from": r["from"], "to": r["to"], "type": r["type"], "status": r["review_status"], "strength": (strengths or {}).get(r["id"])} for r in rels]
    edges += [{"id": r["id"], "from": r["from"], "to": r["to"], "type": r["type"], "status": "approved_editorial", "strength": (strengths or {}).get(r["id"])}
              for r in approved_relationships(ctx)]

    def branch(ref):
        return (nodes.get(ref) or {}).get("branch") or top(core_branch.get(ref))

    def cluster(ref):
        return (nodes.get(ref) or {}).get("cluster") or core_branch.get(ref)

    checks = []

    def check(name, passed, detail, severity="blocking"):
        checks.append({"check": name, "pass": bool(passed), "detail": detail, "severity": severity})

    vt = set(ctx.vocab["relationship_types"]) | (set(ctx.extension) if include_blocked else set())  # clearing blocks assumes the schema decision
    missing_th = sorted(n["id"] for n in nodes.values() if not n["label"].get("th"))
    check("bilingual labels on new nodes", not missing_th, missing_th or "all new nodes have English and Thai labels")
    core_missing_th = sorted(g for g, c in ctx.core.items() if not c["label"].get("th"))
    used = [g for g in core_missing_th if any(g in (e["from"], e["to"]) for e in edges) or g in parents.values()]
    check("Thai labels on Core concepts the projection touches (pre-existing Core gap)", not used, used or "ok", "finding")
    bad_types = sorted({e["type"] for e in edges if e["type"] not in vt})
    check("edge types in Core vocabulary", not bad_types, bad_types or "ok")
    spec_of = lambda t: ctx.semantics.get(t) or ctx.extension.get(t)
    outside = sorted(e["id"] for e in edges if spec_of(e["type"]) and not (
        ctx.node_type(e["from"]) in spec_of(e["type"])["domain"] and ctx.node_type(e["to"]) in spec_of(e["type"])["range"]))
    check("edges obey the declared domain and range of their type", not outside, outside or "ok")
    dangling = [e["id"] for e in edges if not (e["from"] in nodes or e["from"] in ctx.core) or not (e["to"] in nodes or e["to"] in ctx.core)]
    check("edge endpoints exist in the projection", not dangling, dangling or "ok")
    nt = set(ctx.vocab["node_types"])
    check("node types in Core vocabulary", all(n["type"] in nt for n in nodes.values()), "ok")
    nobranch = sorted(n["id"] for n in nodes.values() if not n["branch"])
    check("every new node reaches one of the renderer's branches", not nobranch, nobranch or "ok")
    labels = {}
    for g in ctx.core.values():
        labels[norm(g["label"]["en"])] = g["id"]
    clash = sorted(n["id"] for n in nodes.values() if labels.get(norm(n["label"]["en"])))
    check("no label collides with a Core concept", not clash, clash or "ok")
    linked = {e for x in edges for e in (x["from"], x["to"])}
    nav_only = sorted(n["id"] for n in nodes.values() if n["kind"] == "staged" and n["id"] not in linked)
    long_labels = sorted(n["id"] for n in nodes.values() if len(n["label"]["en"] or "") > 32)
    cross = [e for e in edges if branch(e["from"]) and branch(e["to"]) and branch(e["from"]) != branch(e["to"])]
    cross_cluster = [e for e in edges if cluster(e["from"]) and cluster(e["to"]) and cluster(e["from"]) != cluster(e["to"])]
    deg = {}
    for e in edges:
        for x in (e["from"], e["to"]):
            deg[x] = deg.get(x, 0) + 1
    by_branch = {}
    for n in nodes.values():
        by_branch[n["branch"]] = by_branch.get(n["branch"], 0) + 1
    needs = {
        "permanent_concept_ids": sum(1 for n in nodes.values() if n["kind"] != "context"),
        "new_categories": sorted(c for c in ctx.proposed_categories if ctx.proposed_categories[c]["review_status"] in ok),
        "relationship_strengths": len(edges),
        "evidence_claims": "each new_concept row needs an admitted evidence claim at its locator; enrichment evidence items are approved inventory items, not admitted claims",
        "schema_types_blocked": sorted({r["type"] for r in ctx.cand["relationships"] if r["review_status"] == "blocked_on_schema"}),
        "independent_review": sum(1 for r in rels if r["review_status"] == "accepted_provisional")
        + sum(1 for c in ctx.classes.values() if c["review_status"] == "accepted_provisional"),
    }
    renderer = {
        "projected_node_count": len(ctx.core) + len(nodes),
        "new_nodes": len(nodes), "new_nodes_by_branch": dict(sorted((k or "none", v) for k, v in by_branch.items())),
        "edges": len(edges), "edges_by_type": dict(sorted({t: sum(1 for e in edges if e["type"] == t) for t in {e["type"] for e in edges}}.items())),
        "cross_branch_edges": len(cross), "cross_cluster_edges": len(cross_cluster),
        "new_nodes_by_kind": dict(sorted({k: sum(1 for n in nodes.values() if n["kind"] == k) for k in {n["kind"] for n in nodes.values()}}.items())),
        "staged_nodes_with_navigation_only": len(nav_only), "navigation_only": nav_only,
        "max_degree": max(deg.values()) if deg else 0,
        "labels_over_32_chars": long_labels,
        "edges_without_strength": sum(1 for e in edges if e["strength"] is None),
        "within_benchmarked_range": 71 <= len(ctx.core) + len(nodes) <= 5000,
        "notes": ["RENDERER.md: null strength supplies no layout force, so every enrichment edge draws but does not attract until strengths are assessed at ingestion."
                  if strengths is None else "Strengths come from strength-assessment.json (rubric 1, relevance gated by evidence confidence); they are layout hints, not scientific evidence.",
                  "New nodes need layout seeds; ingestion appends a seed near the strongest ties, which with null strengths falls back to the category anchor.",
                  "Classes and the Settlement geography anchor are new navigation levels; the renderer reads navigation.json for browsing, not for layout attraction.",
                  "check-atlas.cjs pins the concept count to concepts.json and expects six branch landmarks; the projection keeps six branches."],
    }
    return {"schema": SCHEMA, "stage": STAGE, "include_blocked": include_blocked, "checks": checks, "renderer": renderer, "ingestion_needs": needs,
            "nodes": [dict(nodes[k], nav_parent=parents.get(k[7:] if k.startswith("anchor:") else k)) for k in sorted(nodes)],
            "edges": sorted(edges, key=lambda e: e["id"])}


def dry_run_md(dr, blocked):
    lines = ["# Integration dry run: reviewed Development and Settlement enrichment", "",
             "Generated by `enrich.py dry-run`. It projects the reviewed candidates onto Core as the renderer would receive them. "
             "No permanent IDs were allocated and nothing was written to Core, the website or PR 34.", "",
             "## Contract checks", "", "| Check | Severity | Result | Detail |", "|---|---|---|---|"]
    for c in dr["checks"]:
        lines.append(f"| {c['check']} | {c['severity']} | {'pass' if c['pass'] else 'FAIL'} | {c['detail'] if isinstance(c['detail'], str) else ', '.join(c['detail'])} |")
    r, rb = dr["renderer"], blocked["renderer"]
    lines += ["", "## Renderer evaluation", "", "| Measure | Live (accepted provisional) | If blocked items clear |", "|---|---|---|"]
    for k, t in (("projected_node_count", "Concepts in the projected atlas"), ("new_nodes", "New nodes"), ("edges", "Edges"),
                 ("cross_branch_edges", "Cross-branch edges (six top branches)"), ("cross_cluster_edges", "Cross-cluster edges (subtopics)"), ("staged_nodes_with_navigation_only", "Staged nodes with navigation only"),
                 ("max_degree", "Highest node degree"), ("edges_without_strength", "Edges without an assessed strength")):
        lines.append(f"| {t} | {r[k]} | {rb[k]} |")
    lines += ["", "New nodes by kind: " + ", ".join(f"{k} {v}" for k, v in r["new_nodes_by_kind"].items()) + " (context nodes come from other scopes and are not counted as this pilot's IDs).",
              "New nodes by branch: " + ", ".join(f"{k} {v}" for k, v in r["new_nodes_by_branch"].items()) + ".",
              "Edge types: " + ", ".join(f"{k} {v}" for k, v in r["edges_by_type"].items()) + ".",
              f"Labels over 32 characters (need the label-collision path): {len(r['labels_over_32_chars'])}.", ""]
    lines += [f"- {n}" for n in r["notes"]]
    n = dr["ingestion_needs"]
    lines += ["", "## What ingestion still needs", "",
              f"- Permanent IDs for {n['permanent_concept_ids']} nodes (allocation not authorized here).",
              f"- New categories: {', '.join(n['new_categories']) or 'none'}.",
              (f"- Assessed strengths for {n['relationship_strengths']} edges." if r["edges_without_strength"] else f"- Write the {n['relationship_strengths']} assessed strengths (strength-assessment.json) into Core relationship strength; confirm the relevance judgments independently."),
              f"- {n['evidence_claims']}.",
              f"- Schema types still blocked: {', '.join(n['schema_types_blocked']) or 'none'}.",
              f"- Independent or owner confirmation of {n['independent_review']} provisional acceptances.", ""]
    return "\n".join(lines)


def preview_html(view):
    template = (HERE / "enrich_preview.html").read_text(encoding="utf8")
    return template.replace("/*DATA*/null", json.dumps(view, ensure_ascii=False, sort_keys=True).replace("</", "<\\/"))


def build(data, cand, core_dir, ledger=None):
    ctx = Ctx(data, cand, core_dir)
    problems, warnings = validate(ctx)
    if ledger is not None and not problems:
        problems += validate_decisions(ctx, ledger)
    m = metrics(ctx) if not problems else None
    return ctx, problems, warnings, m


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    for k in ("--editorial", "--core", "--proposals", "--out"):
        c.add_argument(k, required=True)
    c.add_argument("--scopes", default=",".join(DEFAULT_SCOPES), help="comma-separated scope ids; default: " + ",".join(DEFAULT_SCOPES))
    h = sub.add_parser("hints")
    h.add_argument("--input", required=True)
    h.add_argument("--out", required=True)
    b = sub.add_parser("build")
    for k in ("--input", "--candidates", "--core", "--out-dir"):
        b.add_argument(k, required=True)
    b.add_argument("--decisions")
    d = sub.add_parser("dry-run")
    for k in ("--input", "--candidates", "--decisions", "--core", "--website-data", "--out-dir"):
        d.add_argument(k, required=True)
    d.add_argument("--strengths", help="strength-assessment.json from strength.py; edges then carry assessed layout strengths")
    a = ap.parse_args(argv)
    if a.cmd == "collect":
        dump(a.out, collect(a.editorial, a.core, a.proposals, tuple(s for s in a.scopes.split(',') if s)))
    elif a.cmd == "hints":
        dump(a.out, hints(load(a.input)))
    elif a.cmd == "dry-run":
        ctx, problems, _, _ = build(load(a.input), load(a.candidates), a.core, load(a.decisions))
        if problems:
            print("\n".join(problems))
            return 1
        strengths = {e["id"]: e["layout_strength"] for e in load(a.strengths)["edges"]} if a.strengths else None
        live, blocked = integration_dry_run(ctx, a.website_data, strengths=strengths), integration_dry_run(ctx, a.website_data, True, strengths)
        dump(Path(a.out_dir) / "integration-dry-run.json", {"live": live, "if_blocked_clear": blocked})
        write(Path(a.out_dir) / "INTEGRATION_DRY_RUN.md", dry_run_md(live, blocked))
        print(json.dumps({c["check"]: c["pass"] for c in live["checks"]}))
        if any(not c["pass"] and c["severity"] == "blocking" for c in live["checks"] + blocked["checks"]):
            return 1
    else:
        data, cand = load(a.input), load(a.candidates)
        ledger = load(a.decisions) if a.decisions else None
        ctx, problems, warnings, m = build(data, cand, a.core, ledger)
        out = Path(a.out_dir)
        result = {"schema": SCHEMA, "stage": STAGE, "errors": problems, "warnings": warnings, "metrics": m,
                  "inputs_sha256": {"scope_input": hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
                                    "candidates": hashlib.sha256(json.dumps(cand, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
                                    "decisions": hashlib.sha256(json.dumps(ledger, sort_keys=True, ensure_ascii=False).encode()).hexdigest() if ledger else None}}
        dump(out / "validation.json", result)
        if problems:
            print("\n".join(problems))
            return 1
        cases = review_cases(ctx)
        dump(out / "review-batch.json", {"schema": SCHEMA, "stage": STAGE, "cases": cases})
        write(out / "review-batch.md", cases_md(cases))
        write(out / "REPORT.md", report_md(ctx, m, problems, warnings, ledger))
        write(out / "preview.html", preview_html(view_model(ctx)))
        print(json.dumps({"warnings": len(warnings), "coverage": m["semantic_coverage"]["before"]["share"],
                          "coverage_after": m["semantic_coverage"]["after_pending_semantic"]["share"], "open_cases": len(open_cases(cases))}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
