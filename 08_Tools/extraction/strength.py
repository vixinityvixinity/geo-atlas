"""Semantic relationship strength assessment, rubric version 1.

A relationship carries four separate dimensions. They are recorded side by side and are never averaged:

  relevance            how tightly the two concepts are coupled in understanding (ordinal 1..4, from two yes/no judgments
                       plus one computed fact). Independent of the relationship type, the evidence and the exam.
  type                 the Core vocabulary type. It is a category, not a weight. It only cross-checks the judgments
                       (a structural type that is not judged definitional is flagged for a second look).
  evidence_confidence  low / medium / high, from the strength of support and the independence of the review.
  exam_importance      0..3 or unassessed. It needs cited syllabus or past-paper evidence and never reaches the layout.

The only number the renderer receives is `layout_strength`:

  layout_strength = SCORE[relevance]      when evidence_confidence is medium or high
                  = min(SCORE[relevance], LOW_CAP) when it is low (the edge may only pull weakly until confirmed)

Confidence therefore decides whether an edge may shape the map, never how strongly, so confirming a provisional
review later does not move nodes. Exam importance and type never change the number. The script never calls a model
and never writes Core. Output is byte-stable for the same inputs.

  python strength.py assess --input scope-input.json --candidates candidates.json --decisions review-decisions.json
                            --core DATA --judgments strength-judgments.json [--exam exam-importance.json] --out-dir DIR
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import enrich as E

RUBRIC = 1
SCHEMA = 1

# relevance level -> (name, layout score). The scale matches Core's existing 0.5..0.8 range.
LEVELS = {
    4: ("definitional", 0.80, "One endpoint is a constituent, subtype or defining contrast of the other: without it the concept is not the same thing."),
    3: ("explanatory", 0.65, "The textbook's explanation of one endpoint uses the other (a cause, mechanism, model or account), but it is not part of the definition."),
    2: ("stated in context", 0.50, "Stated, and both endpoints are treated on a page that the link's own evidence cites, with no explanatory dependence."),
    1: ("cross-passage", 0.35, "Stated or inferred across passages: no page treats both endpoints, and neither judgment applies."),
}
LOW_CAP = 0.35
TYPE_CLASS = {
    "structural": {"includes", "is_type_of", "part_of", "composes", "exemplifies", "exemplified_by"},
    "causal": {"drives", "contributes_to", "modulates", "counteracts", "depends_on"},
    "explanatory": {"explains", "builds_on", "measures", "maps", "observed_using"},
    "associative": {"associated_with", "contrasts_with", "overlaps", "occurs_in", "studied_by"},
}
CONF_ORDER = {"low": 0, "medium": 1, "high": 2}
AUTHORITATIVE = {"academic", "agency", "textbook_cited"}
EXAM_EVIDENCE = {"syllabus", "past_paper", "official_guidance"}


def type_class(t):
    return next((k for k, v in TYPE_CLASS.items() if t in v), "unclassified")


def page_of(item_id):
    return item_id.rsplit("-x", 1)[0]


def live_edges(ctx, ledger):
    """Every semantic edge the dry run would project: live candidates plus editorially approved relationships."""
    flagged = {c["ref"] for c in (ledger or {}).get("confirmations", []) if c.get("level") == "flagged"}
    independent = bool(((ledger or {}).get("reviewer") or {}).get("independent"))
    out = []
    for r in ctx.cand["relationships"]:
        if r["review_status"] not in E.LIVE:
            continue
        ev = r["evidence"]
        out.append({"id": r["id"], "from": r["from"], "to": r["to"], "type": r["type"], "origin": "candidate", "tier": r["tier"],
                    "items": list(ev["items"]), "citations": list(ev.get("citations", [])), "review_status": r["review_status"],
                    "flagged": r["id"] in flagged,
                    "review": "independent" if r["review_status"] == "accepted" or (independent and r["review_status"] == "accepted_provisional") else "provisional"})
    for r in E.approved_relationships(ctx):
        out.append({"id": r["id"], "from": r["from"], "to": r["to"], "type": r["type"], "origin": "approved_editorial",
                    "tier": "inferred" if r["basis"] == "inferred" else "textbook", "items": list(r["evidence_item_ids"]), "citations": [],
                    "review_status": "approved_editorial", "flagged": False, "review": "independent"})
    return sorted(out, key=lambda e: e["id"])


def endpoint_pages(ctx, ref):
    items = []
    if ref in ctx.concepts:
        items = ctx.concepts[ref].get("items", [])
    elif ref in ctx.classes:
        items = ctx.classes[ref]["evidence"]["items"]
    return {page_of(i) for i in items}


def support(e):
    """strong / moderate / weak, from the evidence alone."""
    if e["tier"] == "external":
        return "moderate" if any(c.get("source_class") in AUTHORITATIVE for c in e["citations"]) else "weak"
    n = len(set(e["items"]))
    if e["tier"] == "inferred":
        return "moderate" if n >= 2 else "weak"
    return "strong" if (n >= 2 or e["origin"] == "approved_editorial") else "moderate"


def confidence(e):
    sup = support(e)
    cap = "low" if e["flagged"] else ("medium" if e["review"] == "provisional" else "high")
    base = {"strong": "high", "moderate": "medium", "weak": "low"}[sup]
    return sup, cap, min(base, cap, key=CONF_ORDER.get)


def relevance(e, judgment, ctx):
    pages = {page_of(i) for i in e["items"]}
    same_page = any(p in endpoint_pages(ctx, e["from"]) and p in endpoint_pages(ctx, e["to"]) for p in pages)
    if judgment["definitional"]:
        return 4, same_page
    if judgment["explanatory"]:
        return 3, same_page
    return (2 if same_page else 1), same_page


def validate_judgments(edges, jd, exam):
    problems = []
    ids = {e["id"] for e in edges}
    j = jd.get("judgments", {})
    if jd.get("rubric") != RUBRIC:
        problems.append(f"judgments are for rubric {jd.get('rubric')}, this script implements rubric {RUBRIC}")
    for i in sorted(ids - set(j)):
        problems.append(f"{i}: no relevance judgment")
    for i in sorted(set(j) - ids):
        problems.append(f"{i}: judgment for an edge that is not live (stale or renamed after a change)")
    for i, x in sorted(j.items()):
        if not isinstance(x.get("definitional"), bool) or not isinstance(x.get("explanatory"), bool):
            problems.append(f"{i}: definitional and explanatory must be true or false")
        if len(x.get("reason", "")) < 20:
            problems.append(f"{i}: reason is required (20 characters or more)")
    for i, x in sorted((exam or {}).get("entries", {}).items()):
        if i not in ids:
            problems.append(f"{i}: exam importance for an edge that is not live")
        if x.get("level") not in (0, 1, 2, 3):
            problems.append(f"{i}: exam level must be 0..3")
        if not x.get("evidence") or any(ev.get("kind") not in EXAM_EVIDENCE or not ev.get("locator") for ev in x["evidence"]):
            problems.append(f"{i}: exam importance needs evidence with kind {sorted(EXAM_EVIDENCE)} and a locator")
    return problems


def consistency(e, judgment):
    """Cross-checks between independent dimensions. Findings are for the reviewer, not errors."""
    cls, d, x = type_class(e["type"]), judgment["definitional"], judgment["explanatory"]
    out = []
    if cls == "structural" and not d:
        out.append("structural type but not judged definitional: confirm it is not merely one of many members")
    if cls == "associative" and e["type"] != "contrasts_with" and d:
        out.append("associative type judged definitional: a narrower type may apply")
    if cls == "causal" and not (d or x):
        out.append("causal type without an explanatory judgment: confirm the cause is used in the explanation")
    if d and x:
        out.append("both judgments true: relevance counts once, at the definitional level")
    return out


def assess(ctx, ledger, jd, exam=None):
    reviewer = jd.get("reviewer") or {}
    edges = live_edges(ctx, ledger)
    problems = validate_judgments(edges, jd, exam)
    if problems:
        return None, problems
    rows = []
    for e in edges:
        j = jd["judgments"][e["id"]]
        lvl, same_page = relevance(e, j, ctx)
        sup, cap, conf = confidence(e)
        score = LEVELS[lvl][1]
        strength = score if conf != "low" else min(score, LOW_CAP)
        ex = (exam or {}).get("entries", {}).get(e["id"])
        rows.append({
            "id": e["id"], "from": e["from"], "to": e["to"], "type": e["type"], "type_class": type_class(e["type"]),
            "relevance": {"level": lvl, "name": LEVELS[lvl][0], "score": score, "definitional": j["definitional"], "explanatory": j["explanatory"],
                          "same_page": same_page, "reason": j["reason"]},
            "evidence_confidence": {"level": conf, "support": sup, "review": e["review"], "flagged_for_independent_review": e["flagged"],
                                    "tier": e["tier"], "items": len(set(e["items"])), "review_status": e["review_status"]},
            "exam_importance": ({"level": ex["level"], "evidence": ex["evidence"]} if ex else {"level": None, "basis": "unassessed"}),
            "judgment_review": "pending_independent_review" if not reviewer.get("independent") else "independent",
            "layout_strength": strength, "layout_gate": "full" if conf != "low" else "capped",
            "consistency": consistency(e, j)})
    return rows, []


def summary(rows):
    def count(f):
        out = {}
        for r in rows:
            k = f(r)
            out[k] = out.get(k, 0) + 1
        return dict(sorted(out.items()))
    return {"edges": len(rows), "by_relevance": count(lambda r: r["relevance"]["name"]), "by_confidence": count(lambda r: r["evidence_confidence"]["level"]),
            "by_type_class": count(lambda r: r["type_class"]), "capped": sum(1 for r in rows if r["layout_gate"] == "capped"),
            "strength_values": count(lambda r: f"{r['layout_strength']:.2f}"), "exam_assessed": sum(1 for r in rows if r["exam_importance"]["level"] is not None),
            "consistency_findings": sum(len(r["consistency"]) for r in rows),
            "judgments_pending_independent_review": sum(1 for r in rows if r["judgment_review"] != "independent")}


def report_md(ctx, rows, s, ledger):
    prov = not ((ledger or {}).get("reviewer") or {}).get("independent")
    lines = ["# Relationship strength assessment (rubric 1)", "",
             "Generated by `strength.py assess`. " + ("**Provisional: the relevance judgments are Claude's self-review and are not independent.** " if prov else "")
             + "Core was not modified. The only value for the renderer is `layout_strength`; the other three dimensions are recorded, not combined.", "",
             "## Rubric", "", "| Level | Name | Score | Meaning |", "|---|---|---|---|"]
    for lvl in (4, 3, 2, 1):
        n, sc, m = LEVELS[lvl]
        lines.append(f"| {lvl} | {n} | {sc:.2f} | {m} |")
    lines += ["", f"Relevance is level 4 if judged definitional, else 3 if judged explanatory, else 2 if the evidence page treats both endpoints (computed), else 1. "
              f"Evidence confidence is the lower of support (strong, moderate, weak) and the review cap (independent: high, provisional: medium, flagged for independent review: low). "
              f"A low-confidence edge is capped at {LOW_CAP:.2f}. Type and exam importance never change the number.", "",
              "## Result", "", f"- Edges: {s['edges']}; relevance {s['by_relevance']}", f"- Evidence confidence: {s['by_confidence']}; capped by low confidence: {s['capped']}",
              f"- Strength values: {s['strength_values']}", f"- Exam importance assessed: {s['exam_assessed']} of {s['edges']} (no syllabus or past-paper evidence is in the repository)",
              f"- Consistency findings for the reviewer: {s['consistency_findings']}",
              f"- Relevance judgments awaiting independent review: {s['judgments_pending_independent_review']} of {s['edges']}", "", "## Edges", "",
              "| Id | Type | From | To | Relevance | Confidence | Strength | Notes |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        notes = []
        if r["evidence_confidence"]["flagged_for_independent_review"]:
            notes.append("flagged")
        if r["layout_gate"] == "capped":
            notes.append("capped")
        notes += r["consistency"]
        lines.append(f"| {r['id']} | {r['type']} | {ctx.label(r['from'])} | {ctx.label(r['to'])} | {r['relevance']['level']} {r['relevance']['name']} | "
                     f"{r['evidence_confidence']['level']} | {r['layout_strength']:.2f} | {'; '.join(notes)} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["assess"])
    for k in ("--input", "--candidates", "--decisions", "--core", "--judgments", "--out-dir"):
        ap.add_argument(k, required=True)
    ap.add_argument("--exam")
    a = ap.parse_args(argv)
    ledger, jd = E.load(a.decisions), E.load(a.judgments)
    exam = E.load(a.exam) if a.exam else None
    ctx, problems, _, _ = E.build(E.load(a.input), E.load(a.candidates), a.core, ledger)
    if problems:
        print("\n".join(problems))
        return 1
    rows, problems = assess(ctx, ledger, jd, exam)
    if problems:
        print("\n".join(problems))
        return 1
    s = summary(rows)
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest() if p else None
    E.dump(Path(a.out_dir) / "strength-assessment.json", {
        "schema": SCHEMA, "rubric": RUBRIC, "stage": "relationship-strength-assessment",
        "provisional": not ((ledger.get("reviewer") or {}).get("independent")),
        "reviewer": jd.get("reviewer"), "levels": {str(k): {"name": v[0], "score": v[1]} for k, v in LEVELS.items()}, "low_confidence_cap": LOW_CAP,
        "inputs_sha256": {"candidates": sha(a.candidates), "decisions": sha(a.decisions), "judgments": sha(a.judgments), "exam": sha(a.exam)},
        "summary": s, "edges": rows})
    E.write(Path(a.out_dir) / "STRENGTH_ASSESSMENT.md", report_md(ctx, rows, s, ledger))
    print(json.dumps(s["by_relevance"]), json.dumps(s["by_confidence"]), s["strength_values"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
