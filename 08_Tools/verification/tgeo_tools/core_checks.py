"""Deterministic checks over a loaded Core dataset.

Each check takes (manifest, data) and returns a Report. Checks never modify
data and never make scientific judgements: they only test structure,
identity, references, evidence pointers and declared coverage.
"""
import json
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from . import jsonschema_lite
from .report import Report

SCHEMA_PATH = Path(__file__).resolve().parent / "schemas" / "core-0.2.schema.json"
COLLECTIONS = [
    "concepts", "id_aliases", "categories", "memberships", "navigation", "relationships",
    "claims", "assets", "layout", "clusters", "spatial_memberships", "sources", "coverage",
]


def _schema():
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def _ids(data, key):
    return {x.get("id") for x in data.get(key, []) if isinstance(x, dict)}


def normalize_label(text):
    """Comparison key for labels: NFKC, case-folded, without spaces or punctuation.

    Thai vowel and tone marks are kept, so words that differ only by a tone
    mark stay distinct.
    """
    text = unicodedata.normalize("NFKC", text or "").casefold()
    return "".join(ch for ch in text if not (ch.isspace() or unicodedata.category(ch)[0] in "PZ"))


def find_cycle(graph):
    """Return one cycle as a list of nodes, or None. graph: node -> iterable of next nodes."""
    state = {}
    for start in sorted(graph):
        if start in state:
            continue
        stack = [(start, iter(sorted(graph.get(start, ()))))]
        path = [start]
        state[start] = 1
        while stack:
            node, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                stack.pop()
                path.pop()
                state[node] = 2
            elif state.get(nxt) == 1:
                return path[path.index(nxt):] + [nxt]
            elif nxt not in state:
                state[nxt] = 1
                path.append(nxt)
                stack.append((nxt, iter(sorted(graph.get(nxt, ())))))
    return None


# --------------------------------------------------------------------- schema
def check_schema(manifest, data):
    r = Report()
    schema = _schema()
    defs = schema["definitions"]
    for path, msg in jsonschema_lite.validate(manifest, defs["manifest"], schema, "manifest"):
        r.error("schema", "manifest-invalid", msg, path)
    for key in COLLECTIONS:
        if key not in data:
            r.error("schema", "collection-missing", f"manifest does not list {key}", key)
            continue
        if not isinstance(data[key], list):
            r.error("schema", "collection-not-list", f"{key} must be a JSON array", key)
            continue
        for i, rec in enumerate(data[key]):
            label = rec.get("id", i) if isinstance(rec, dict) else i
            for path, msg in jsonschema_lite.validate(rec, defs[key], schema, f"{key}[{label}]"):
                r.error("schema", "record-invalid", msg, path)
    if "vocabulary" in data:
        for path, msg in jsonschema_lite.validate(data["vocabulary"], defs["vocabulary"], schema, "vocabulary"):
            r.error("schema", "vocabulary-invalid", msg, path)
    vis = {"verified", "provisional", "hidden"}
    for field in ("default_relationship_visibility", "explore_mode_relationship_visibility"):
        for v in manifest.get(field, []):
            if v not in vis:
                r.error("schema", "manifest-visibility", f"unknown visibility {v!r}", f"manifest.{field}")
    r.stats["records"] = {k: len(data[k]) for k in COLLECTIONS if isinstance(data.get(k), list)}
    return r


# ----------------------------------------------------------------- duplicates
def check_duplicates(manifest, data):
    r = Report()
    for key in ("concepts", "categories", "relationships", "claims", "assets", "clusters", "sources"):
        counts = Counter(x.get("id") for x in data.get(key, []))
        for ident, n in sorted(counts.items(), key=lambda kv: str(kv[0])):
            if n > 1:
                r.error("duplicates", "duplicate-id", f"{ident} appears {n} times", key)
    pairs = [
        ("id_aliases", ("namespace", "legacy_id"), "duplicate-alias"),
        ("memberships", ("concept_id", "category_id"), "duplicate-membership"),
        ("navigation", ("parent", "child"), "duplicate-navigation"),
        ("spatial_memberships", ("concept_id",), "duplicate-spatial-placement"),
        ("layout", ("concept_id",), "duplicate-layout"),
        ("coverage", ("source_id",), "duplicate-coverage"),
    ]
    for key, fields, code in pairs:
        counts = Counter(tuple(x.get(f) for f in fields) for x in data.get(key, []))
        for k, n in sorted(counts.items(), key=lambda kv: str(kv[0])):
            if n > 1:
                r.error("duplicates", code, f"{'/'.join(map(str, k))} appears {n} times", key)

    # Possible duplicate concepts: different IDs sharing a normalized label or alias.
    owners = defaultdict(set)
    for c in data.get("concepts", []):
        names = [c.get("label", {}).get("en"), c.get("label", {}).get("th")]
        names += [a for a in c.get("aliases", []) if isinstance(a, str)]
        for name in names:
            if name:
                key = normalize_label(name)
                if key:
                    owners[key].add(c["id"])
    for key, ids in sorted(owners.items()):
        if len(ids) > 1:
            r.warn("duplicates", "possible-duplicate-concept",
                   f"label key {key!r} is shared by {', '.join(sorted(ids))}", "concepts")

    # Duplicate relationships: same (from, to, type); symmetric types ignore direction.
    vocab = data.get("vocabulary", {}).get("relationship_types", {})
    symmetric = {t for t, d in vocab.items() if isinstance(d, str) and d.lower().startswith("symmetric")}
    seen = {}
    for rel in data.get("relationships", []):
        ends = (rel.get("from"), rel.get("to"))
        if rel.get("type") in symmetric:
            ends = tuple(sorted(ends, key=str))
        key = ends + (rel.get("type"),)
        if key in seen:
            r.warn("duplicates", "duplicate-relationship",
                   f"{rel.get('id')} repeats {seen[key]} ({key[0]} {key[2]} {key[1]})", "relationships")
        else:
            seen[key] = rel.get("id")

    claims = defaultdict(list)
    for c in data.get("claims", []):
        claims[normalize_label(c.get("statement"))].append(c.get("id"))
    for ids in claims.values():
        if len(ids) > 1:
            r.warn("duplicates", "duplicate-claim", f"claims {', '.join(map(str, ids))} have the same statement", "claims")
    return r


# ----------------------------------------------------------------- references
def _check_relationship_semantics(r, vocab, data):
    """Types that declare relationship_semantics are checked beyond their name: the endpoint
    node types must sit in the declared domain and range, evidence may be required and a type
    may be declared acyclic. Types without semantics (the original vocabulary) are unchanged."""
    semantics = vocab.get("relationship_semantics") or {}
    types = set(vocab.get("relationship_types", {}))
    node_types = set(vocab.get("node_types", []))
    for name, spec in sorted(semantics.items()):
        if name not in types:
            r.error("references", "semantics-for-unknown-type", f"semantics declared for {name!r}, which is not a relationship type", name)
        if len(spec.get("definition") or "") < 30:
            r.error("references", "semantics-definition", "definition of at least 30 characters required", name)
        for side in ("domain", "range"):
            bad = [t for t in spec.get(side, []) if t not in node_types]
            if not spec.get(side) or bad:
                r.error("references", "semantics-node-type", f"{side} must list vocabulary node types {bad}", name)
        if not spec.get("label_th") or not spec.get("inverse_label"):
            r.error("references", "semantics-labels", "label_th and inverse_label are required for rendering", name)
    ctype = {c.get("id"): c.get("type") for c in data.get("concepts", [])}
    lineage = defaultdict(list)
    for rel in data.get("relationships", []):
        spec = semantics.get(rel.get("type"))
        if not spec:
            continue
        rid, a, b = rel.get("id"), ctype.get(rel.get("from")), ctype.get(rel.get("to"))
        ok = a in spec["domain"] and b in spec["range"]
        if spec.get("symmetric"):
            ok = ok or (b in spec["domain"] and a in spec["range"])
        if not ok:
            r.error("references", "relationship-domain-range",
                    f"{rel.get('type')} runs from {a!r} to {b!r}, outside domain {spec['domain']} and range {spec['range']}", rid)
        if spec.get("requires_evidence") and not rel.get("evidence"):
            r.error("references", "relationship-evidence-required", f"{rel.get('type')} needs at least one evidence record", rid)
        if spec.get("acyclic"):
            lineage[rel.get("type")].append((rel.get("from"), rel.get("to")))
    for name, pairs in sorted(lineage.items()):
        graph = defaultdict(list)
        for a, b in pairs:
            graph[a].append(b)
        cyc = find_cycle(graph)
        if cyc:
            r.error("references", "relationship-cycle", f"{name} cycle: {' -> '.join(cyc)}", name)


def check_references(manifest, data):
    r = Report()
    concepts = _ids(data, "concepts")
    cats = _ids(data, "categories")
    clusters = _ids(data, "clusters")
    vocab = data.get("vocabulary", {})
    node_types = set(vocab.get("node_types", []))
    rel_types = set(vocab.get("relationship_types", {}))
    origins = set(vocab.get("origin", []))
    asset_types = set(vocab.get("asset_types", []))

    def need(ok, code, msg, where):
        if not ok:
            r.error("references", code, msg, where)

    definitions = vocab.get("node_type_definitions")
    if definitions is not None:  # optional for older data; when present it must cover exactly the declared node types
        for t in sorted(node_types - set(definitions)):
            need(False, "node-type-undefined", f"node type {t!r} has no definition", "vocabulary")
        for t in sorted(set(definitions) - node_types):
            need(False, "node-type-definition-unknown", f"definition for {t!r}, which is not a node type", "vocabulary")
        for t, text in sorted(definitions.items()):
            need(isinstance(text, str) and len(text.strip()) >= 20, "node-type-definition-short", f"definition of {t!r} is missing or under 20 characters", "vocabulary")

    for c in data.get("concepts", []):
        need(c.get("type") in node_types, "unknown-concept-type", f"type {c.get('type')!r} not in vocabulary", c.get("id"))
        need(c.get("origin") in origins, "unknown-origin", f"origin {c.get('origin')!r} not in vocabulary", c.get("id"))
    aliases = {}
    for a in data.get("id_aliases", []):
        need(a.get("concept_id") in concepts, "unresolved-alias", f"{a.get('namespace')}:{a.get('legacy_id')} -> {a.get('concept_id')} does not exist", "id_aliases")
        aliases[(a.get("namespace"), a.get("legacy_id"))] = a.get("concept_id")
    for cat in data.get("categories", []):
        need(cat.get("anchor") in concepts, "broken-category-anchor", f"anchor {cat.get('anchor')} does not exist", cat.get("id"))
        for p in cat.get("parents", []):
            need(p in cats, "broken-category-parent", f"parent {p} does not exist", cat.get("id"))
    cyc = find_cycle({c.get("id"): c.get("parents", []) for c in data.get("categories", [])})
    need(cyc is None, "category-cycle", " -> ".join(cyc or []), "categories")

    primary = Counter()
    for m in data.get("memberships", []):
        where = f"{m.get('concept_id')}@{m.get('category_id')}"
        need(m.get("concept_id") in concepts, "broken-membership-concept", "concept does not exist", where)
        need(m.get("category_id") in cats, "broken-membership-category", "category does not exist", where)
        if m.get("role") == "primary":
            primary[m.get("concept_id")] += 1
    for cid in sorted(concepts):
        need(primary[cid] == 1, "primary-category-count", f"has {primary[cid]} primary categories, expected 1", cid)

    nav = defaultdict(list)
    for n in data.get("navigation", []):
        where = f"{n.get('parent')}->{n.get('child')}"
        need(n.get("parent") in concepts and n.get("child") in concepts, "broken-navigation", "endpoint does not exist", where)
        need(n.get("parent") != n.get("child"), "navigation-self-loop", "concept is its own parent", where)
        nav[n.get("child")].append(n.get("parent"))
    cyc = find_cycle(nav)
    need(cyc is None, "navigation-cycle", " -> ".join(cyc or []), "navigation")

    for rel in data.get("relationships", []):
        rid = rel.get("id")
        for end in ("from", "to"):
            need(rel.get(end) in concepts, "dangling-relationship", f"{end} {rel.get(end)} does not exist", rid)
        need(rel.get("from") != rel.get("to"), "relationship-self-loop", "from and to are the same concept", rid)
        need(rel.get("type") in rel_types, "unknown-relationship-type", f"type {rel.get('type')!r} not in vocabulary", rid)
        need(rel.get("origin") in origins, "unknown-origin", f"origin {rel.get('origin')!r} not in vocabulary", rid)
        need(rel.get("visibility") != "verified" or rel.get("scientific_status") == "verified",
             "unverified-edge-shown", "visibility is verified but scientific_status is not", rid)

    _check_relationship_semantics(r, vocab, data)

    for cl in data.get("claims", []):
        need(cl.get("subject") in concepts, "dangling-claim", f"subject {cl.get('subject')} does not exist", cl.get("id"))
        need(cl.get("related") is None or cl.get("related") in concepts, "dangling-claim", f"related {cl.get('related')} does not exist", cl.get("id"))
        if cl.get("graph_policy") == "exclude_until_review":
            pair = {cl.get("subject"), cl.get("related")}
            for rel in data.get("relationships", []):
                if rel.get("visibility") == "verified" and {rel.get("from"), rel.get("to")} == pair:
                    r.error("references", "flagged-claim-exposed", f"{rel.get('id')} shows a pair the claim excludes", cl.get("id"))

    for a in data.get("assets", []):
        aid = a.get("id")
        for node in a.get("nodes", []):
            need(node in concepts, "broken-asset-node", f"node {node} does not exist", aid)
        need(a.get("kind") in asset_types, "unknown-asset-kind", f"kind {a.get('kind')!r} not in vocabulary", aid)
        need(a.get("status") != "external_pending" or a.get("file") is None,
             "unresolved-asset-launchable", "external_pending asset must not carry a file", aid)
        lt = a.get("legacy_target")
        if lt:
            target = aliases.get((lt.get("namespace"), lt.get("legacy_id")))
            need(target is not None, "unresolved-legacy-target", f"{lt.get('namespace')}:{lt.get('legacy_id')} has no alias", aid)
            need(target is None or target in a.get("nodes", []), "legacy-target-mismatch", f"legacy target resolves to {target}, not an attached node", aid)

    for x in data.get("layout", []):
        need(x.get("concept_id") in concepts, "broken-layout", f"{x.get('concept_id')} does not exist", "layout")
    cgraph = {}
    for cl in data.get("clusters", []):
        need(cl.get("anchor") in concepts, "broken-cluster-anchor", f"anchor {cl.get('anchor')} does not exist", cl.get("id"))
        parent = cl.get("parent_cluster")
        need(parent is None or parent in clusters, "broken-cluster-parent", f"parent {parent} does not exist", cl.get("id"))
        hint = cl.get("category_hint")
        need(hint is None or hint in cats, "broken-cluster-category", f"category_hint {hint} does not exist", cl.get("id"))
        cgraph[cl.get("id")] = [parent] if parent else []
    cyc = find_cycle(cgraph)
    need(cyc is None, "cluster-cycle", " -> ".join(cyc or []), "clusters")
    placed = set()
    for s in data.get("spatial_memberships", []):
        need(s.get("concept_id") in concepts and s.get("cluster_id") in clusters, "broken-spatial-membership",
             "concept or cluster does not exist", f"{s.get('concept_id')}@{s.get('cluster_id')}")
        placed.add(s.get("concept_id"))
    for cid in sorted(concepts - placed):
        r.error("references", "missing-spatial-membership", "concept has no spatial cluster", cid)

    # Orphans are informational: a concept nobody links to in any way.
    linked = set(nav) | {p for ps in nav.values() for p in ps}
    linked |= {x for rel in data.get("relationships", []) for x in (rel.get("from"), rel.get("to"))}
    linked |= {c.get("anchor") for c in data.get("categories", [])}
    for cid in sorted(concepts - linked):
        r.warn("references", "isolated-concept", "no navigation, relationship or category anchor mentions it", cid)
    return r


# --------------------------------------------------------------- traceability
def _coverage_map(data):
    """source_id -> {pdf_page: printed_page}"""
    out = defaultdict(dict)
    for cov in data.get("coverage", []):
        printed = cov.get("printed_pages") or []
        for i, page in enumerate(cov.get("pdf_pages", [])):
            out[cov.get("source_id")][page] = printed[i] if i < len(printed) else None
        for page in cov.get("audit_excerpt_pages", []):
            out[cov.get("source_id")].setdefault(page, None)
    return out


def check_traceability(manifest, data):
    r = Report()
    sources = {s.get("id"): s for s in data.get("sources", [])}
    cov = _coverage_map(data)
    totals = {}

    def check_evidence(ev, where):
        sid = ev.get("source_id")
        if sid not in sources:
            r.error("traceability", "unknown-source", f"evidence cites unknown source {sid}", where)
            return
        page = ev.get("pdf_page")
        count = sources[sid].get("pdf_page_count")
        if isinstance(page, int) and isinstance(count, int) and not 1 <= page <= count:
            r.error("traceability", "page-out-of-range", f"{sid} p.{page} outside 1..{count}", where)
        if sid in cov:
            if page not in cov[sid]:
                r.warn("traceability", "evidence-outside-coverage", f"{sid} pdf p.{page} is not in declared coverage", where)
            else:
                expected = cov[sid][page]
                got = ev.get("printed_page")
                if expected is not None and got is not None and expected != got:
                    r.error("traceability", "printed-page-mismatch", f"{sid} pdf p.{page} is printed p.{expected} in coverage, evidence says {got}", where)
        else:
            r.warn("traceability", "evidence-outside-coverage", f"{sid} has no coverage record", where)

    for key in ("concepts", "relationships", "claims", "scientific_findings"):
        records = data.get(key, [])
        traced = 0
        for rec in records:
            ev = rec.get("evidence") or []
            where = rec.get("id")
            traced += bool(ev)
            for e in ev:
                check_evidence(e, where)
            if not ev:
                if rec.get("origin") == "source" or rec.get("record_origin") == "pilot_source":
                    r.error("traceability", "untraced-source-record", "origin is source but no evidence is attached", where)
                if key == "claims":
                    r.error("traceability", "untraced-claim", "claim has no evidence", where)
                if rec.get("scientific_status") == "verified" or rec.get("review", {}).get("scientific") == "verified":
                    r.error("traceability", "untraced-verified", "marked verified without evidence", where)
        totals[key] = {"traced": traced, "total": len(records)}
    for a in data.get("assets", []):
        if a.get("evidence"):
            check_evidence(a["evidence"], a.get("id"))
    r.stats["traceability"] = totals
    return r


# ------------------------------------------------------------------- coverage
def coverage_table(data):
    """Per-source page counts: declared in coverage.json and cited by evidence."""
    cov = _coverage_map(data)
    cited = defaultdict(set)
    for key in ("concepts", "relationships", "claims", "scientific_findings"):
        for rec in data.get(key, []):
            for e in rec.get("evidence") or []:
                cited[e.get("source_id")].add(e.get("pdf_page"))
    for a in data.get("assets", []):
        if a.get("evidence"):
            cited[a["evidence"].get("source_id")].add(a["evidence"].get("pdf_page"))
    rows = []
    for s in data.get("sources", []):
        sid = s.get("id")
        rows.append({
            "source_id": sid,
            "pdf_page_count": s.get("pdf_page_count"),
            "declared_pages": len(cov.get(sid, {})),
            "cited_pages": len(cited.get(sid, set())),
        })
    total = sum(x["pdf_page_count"] or 0 for x in rows)
    summary = {
        "total_pdf_pages": total,
        "declared_pages": sum(x["declared_pages"] for x in rows),
        "cited_pages": sum(x["cited_pages"] for x in rows),
    }
    return rows, summary


def check_coverage(manifest, data):
    r = Report()
    sources = {s.get("id"): s for s in data.get("sources", [])}
    for cov in data.get("coverage", []):
        sid = cov.get("source_id")
        if sid not in sources:
            r.error("coverage", "unknown-coverage-source", f"{sid} is not in sources", sid)
            continue
        count = sources[sid].get("pdf_page_count")
        pages = cov.get("pdf_pages", [])
        bad = [p for p in [*pages, *cov.get("audit_excerpt_pages", [])] if not (isinstance(p, int) and 1 <= p <= (count or 0))]
        if bad:
            r.error("coverage", "coverage-page-out-of-range", f"pages {bad} outside 1..{count}", sid)
        printed = cov.get("printed_pages")
        if printed is not None and len(printed) != len(pages):
            r.error("coverage", "printed-pages-length", f"{len(printed)} printed pages for {len(pages)} pdf pages", sid)
        if pages != sorted(pages):
            r.warn("coverage", "coverage-unsorted", "pdf_pages are not in ascending order", sid)
        if printed and len(printed) == len(pages):
            offsets = {pr - p for p, pr in zip(pages, printed) if isinstance(pr, int)}
            if len(offsets) > 1:
                r.warn("coverage", "printed-offset-varies", f"pdf-to-printed offsets vary: {sorted(offsets)}", sid)
    rows, summary = coverage_table(data)
    r.stats["coverage"] = {"summary": summary, "sources": rows}
    return r


ALL_CHECKS = {
    "schema": check_schema,
    "duplicates": check_duplicates,
    "references": check_references,
    "traceability": check_traceability,
    "coverage": check_coverage,
}


def check_asset_files(manifest, data, base):
    """Asset files that are launchable must exist beside the Core data folder (or its parent)."""
    r = Report()
    base = Path(base)
    for a in data.get("assets", []):
        f = a.get("file")
        if f and a.get("status") != "external_pending":
            if not any((b / f).is_file() for b in (base, base.parent)):
                r.error("references", "asset-file-missing", f"{f} not found next to {base}", a.get("id"))
    return r


def run_core_checks(manifest, data, only=None, base=None):
    """Run the selected checks. base is the Core data folder, when it is a loose folder."""
    report = Report()
    if base is not None and (not only or "references" in only):
        report.merge(check_asset_files(manifest, data, base))
    for name, fn in ALL_CHECKS.items():
        if only and name not in only:
            continue
        try:
            sub = fn(manifest, data)
        except Exception as exc:  # a malformed record should not hide other checks
            sub = Report()
            sub.error(name, "check-crashed", f"{type(exc).__name__}: {exc}")
        report.merge(sub)
    return report
