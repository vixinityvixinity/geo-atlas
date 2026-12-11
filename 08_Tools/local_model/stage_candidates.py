"""Split a local-extraction run into staged review candidates. Deterministic, no model calls.

  python stage_candidates.py build                 # writes local-runs/night-01-staged/
  python stage_candidates.py image HUM-01-p0007    # render one scan page for a reviewer

prose/chunk-NN/  inventory.json, relationships.json, selection.json (the extraction run layout) and
                 review/NN.txt, .map.json, .out.txt (the rollout.py review format; every record is marked)
recheck/         table, figure and short-line records. Excluded until checked against the scan.
dropped.json     id -> reason
Staging only: no IDs, no Core writes, nothing marked verified. A rebuild keeps written review output.
"""
from __future__ import annotations

import sys
from collections import Counter

import extract_local as ex
import spot_check as sc
from extract_local import extract, pipeline, qc, squash

OUT = ex.RUNS / (sc.RUN + "-staged")
CHUNK = 200
BARE = 50  # a concept or term record citing fewer characters than this carries the model's own definition

HEADER = """# TGeo candidate review (local-model extraction, prose records)
Each *n record is a candidate. Check its gloss, label and terms against the cited text under it.
Lines starting ~ are the neighbouring page lines, shown where the citation may be cut short.
Records tagged NUMBER: open the scan first (stage_candidates.py image PAGE) and check every number.
Judge fidelity to the page only. Do not research and do not correct the textbook.
Output one record per line:
OK|n
ERR|n|high or low|what differs      high = a learner would learn something wrong
                                    low = usable after the fix, e.g. "widen to lines 4-7"
E|review                            last line; without it the review is incomplete
"""


def cut_short(item, lines):
    """The cited block starts or ends inside a paragraph: a full-width line runs on across its edge."""
    by_n = {x["n"]: x["text"].strip() for x in lines}
    cited = [r["n"] for r in item["provenance"]["reconstruction"]["lines"] if r["page_id"] == item["page_id"]]
    if not cited or len(cited) > 3:
        return False
    widths = sorted(len(squash(t)) for t in by_n.values())
    full = 0.85 * widths[int(len(widths) * 0.8)]

    def runs_on(first, second):
        return (first in by_n and second in by_n and len(squash(by_n[first])) >= full
                and not pipeline.SECTION.match(by_n[second]) and not pipeline.CAPTION.match(by_n[second]))

    return runs_on(min(cited) - 1, min(cited)) or runs_on(max(cited), max(cited) + 1)


def load_run(run):
    base = ex.RUNS / run / "review"
    triage = {r["id"]: r for r in extract.load(base / "triage.json")["items"]}
    excluded = extract.load(base / "excluded.json")
    return triage, extract.load(base / "decisions.json"), excluded


def dropped_reason(item, row, decision, excluded, verdict):
    if item["id"] in excluded:
        return excluded[item["id"]]
    action = decision.get("action")
    if action in ("reject", "hold"):
        return "decision_" + action
    if row.get("audit_action") == "hold":
        return "audit_hold"
    if verdict and verdict[0] == "wrong":
        return "spot_check_wrong"
    if item["kind"] in ("concept", "terminology") and len(squash(item["source_text"])) < BARE:
        return "bare_term"
    return None


def split():
    retried = {i["page_id"] for i in extract.load(ex.RUNS / sc.RETRY / "inventory.json")}
    verdicts = extract.load(ex.RUNS / sc.RUN / "review" / "spot-verdicts.json")
    sampled = {(e["id"], e["run"]) for e in extract.load(ex.RUNS / sc.RUN / "review" / "spot-sample.json")["items"]}
    prose, recheck, dropped, transcripts = [], [], {}, {}
    for run in (sc.RUN, sc.RETRY):
        triage, decisions, excluded = load_run(run)
        for item in extract.load(ex.RUNS / run / "inventory.json"):
            key = f"{run}/{item['id']}"
            if run == sc.RUN and item["page_id"] in retried:
                dropped[key] = "superseded_by_retry"
                continue
            row, decision = triage.get(item["id"], {}), decisions.get(item["id"], {})
            verdict = verdicts.get(item["id"]) if (item["id"], run) in sampled else None
            reason = dropped_reason(item, row, decision, excluded["excluded"], verdict)
            if reason:
                dropped[key] = reason
                continue
            page = (run, item["page_id"])
            if page not in transcripts:
                transcripts[page] = extract.load(ex.RUNS / run / "transcripts" / f"{item['page_id']}.json")["lines"]
            item = dict(item, terms=dict(item["terms"]))
            flags = []
            if decision.get("action") == "fix_gloss" or "gloss_en" in decision:
                item["gloss_en"] = decision.get("gloss_en", item["gloss_en"])
                flags.append("gloss_fixed")
            if "source_record_only" in (decision.get("action"), row.get("audit_action")):
                flags.append("source_record_only")
            if "drop_thai_term" in row:
                item["terms"]["th"] = None
                flags.append("thai_term_dropped")
            if item["id"] in excluded["unsure_on_those_pages"]:
                flags.append("on_reference_page")
            visual = sc.stratum(item) == "table_figure" or item["item_type"] in extract.VISUALS
            if not visual:
                if cut_short(item, transcripts[page]) or verdict and verdict[1] == "citation_too_short":
                    flags.append("short_citation")
                if qc.numbers(item["gloss_en"]):
                    flags.append("has_number")
            item["staging"] = {"run": run, "flags": flags}
            if visual:
                item["staging"]["excluded_until_rechecked"] = True
            (recheck if visual else prose).append(item)
    order = lambda i: (i["page_id"], i["id"])
    return sorted(prose, key=order), sorted(recheck, key=order), dropped, transcripts


def chunks(items, size=CHUNK):
    """Whole pages, in book order, up to `size` records each."""
    pages = {}
    for item in items:
        pages.setdefault(item["page_id"], []).append(item)
    out, current = [], []
    for page in sorted(pages):
        if current and len(current) + len(pages[page]) > size:
            out.append(current)
            current = []
        current += pages[page]
    return out + [current] if current else out


def packet(items, transcripts):
    lines, numbers, page = HEADER.rstrip("\n").split("\n"), {}, None
    for n, item in enumerate(items, 1):
        if item["page_id"] != page:
            page = item["page_id"]
            lines.append(f"=== PAGE {page} | full page text: local-runs/{item['staging']['run']}/transcripts/{page}.json")
        numbers[str(n)] = item["id"]
        flags = item["staging"]["flags"]
        tags = [t for f, t in (("has_number", "NUMBER"), ("short_citation", "SHORT"),
                               ("source_record_only", "SOURCE-ONLY")) if f in flags]
        terms = " / ".join(t for t in (item["terms"].get("en"), item["terms"].get("th")) if t)
        lines.append(f"*{n} {item['item_type']}{' [' + ' '.join(tags) + ']' if tags else ''}: "
                     f"{item['gloss_en']} | {terms}")
        cited = [r["n"] for r in item["provenance"]["reconstruction"]["lines"] if r["page_id"] == page]
        text = " ".join(item["source_text"].split())
        if "short_citation" in flags and cited:
            by_n = {x["n"]: x["text"] for x in transcripts[item["staging"]["run"], page]}
            before, after = by_n.get(min(cited) - 1), by_n.get(max(cited) + 1)
            lines += ([f"  ~{before}"] if before else []) + [f"  {min(cited)}-{max(cited)}: {text}"]
            lines += [f"  ~{after}"] if after else []
        else:
            lines.append(f"  {text}")
    return "\n".join(lines) + "\n", numbers


def build():
    prose, recheck, dropped, transcripts = split()
    plan = []
    for number, items in enumerate(chunks(prose), 1):
        name = f"{number:02d}"
        folder = OUT / "prose" / f"chunk-{name}"
        pages = sorted({i["page_id"] for i in items})
        extract.write(folder / "inventory.json", items)
        extract.write(folder / "relationships.json", [])
        extract.write(folder / "selection.json", {"run": folder.name,
                                                  "pages": [{"page_id": p} for p in pages],
                                                  "batches": [{"id": name, "pages": pages, "context": []}]})
        text, numbers = packet(items, transcripts)
        extract.write(folder / "review" / f"{name}.txt", text)
        extract.write(folder / "review" / f"{name}.map.json", {"items": numbers, "relations": []})
        target = folder / "review" / f"{name}.out.txt"
        if not target.exists():
            extract.write(target, pipeline.STUB + "\n")
        counts = Counter(f for i in items for f in i["staging"]["flags"])
        plan.append({"chunk": folder.name, "records": len(items), "pages": len(pages), "packet_chars": len(text),
                     "has_number": counts["has_number"], "short_citation": counts["short_citation"]})
    extract.write(OUT / "recheck" / "inventory.json", recheck)
    queue = {}
    for item in recheck:
        queue.setdefault(f"{item['staging']['run']}/{item['page_id']}", []).append(item["id"])
    extract.write(OUT / "recheck" / "queue.json", queue)
    extract.write(OUT / "dropped.json", dropped)
    counts = {"prose_candidates": len(prose), "recheck_required": len(recheck), "recheck_pages": len(queue),
              "dropped": dict(sorted(Counter(dropped.values()).items())),
              "prose_flags": dict(sorted(Counter(f for i in prose for f in i["staging"]["flags"]).items()))}
    extract.write(OUT / "summary.json", {"counts": counts, "chunks": plan})
    return counts, plan


def image(page_id):
    path = OUT / "work" / f"{page_id}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(qc.render(*qc.parse_page(page_id)))
    return path


if __name__ == "__main__":
    if sys.argv[1] == "image":
        print(image(sys.argv[2]))
    else:
        counts, plan = build()
        print(counts)
        for row in plan:
            print(row)
