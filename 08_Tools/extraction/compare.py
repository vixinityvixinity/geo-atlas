"""Deterministic Pilot 2 measurements: token use from reader transcripts, comparison with Pilot 1 on
the re-read pages, the targeted verification queue and the relationships awaiting audit reconciliation.

  tokens   RUNS.json   RUNS maps batch id -> reader transcript .jsonl (local files, numbers only are kept)
  recall               Pilot 1 knowledge items not found in Pilot 2 on the re-read pages, and the reverse
  queue                suspected scientific problems (both pilots) for targeted verification
  levels   FILE        apply screened concept levels (pid|level|reason) to registry entries without one
"""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import statistics
import sys

import extract
import registry as reg

HERE = Path(__file__).resolve().parent
PILOT1, PILOT2 = HERE / "pilot", HERE / "pilot2"
KEYS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
# a 1000 px wide page image, from width * height / 750
IMAGE_TOKENS = 1890


def usage(path):
    """Per-request usage of one agent transcript; repeated rows of one message are counted once."""
    messages, tools, errors, times = {}, Counter(), 0, []
    for line in Path(path).read_text("utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("timestamp"):
            times.append(row["timestamp"])
        message = row.get("message") or {}
        content = message.get("content") if isinstance(message.get("content"), list) else []
        if row.get("type") == "assistant" and message.get("usage"):
            messages[message.get("id")] = (message["usage"], message.get("model"))
            for block in content:
                if block.get("type") == "tool_use":
                    tools[block.get("id")] = block.get("name")
        if row.get("type") == "user":
            errors += sum(1 for block in content if isinstance(block, dict) and block.get("is_error"))
    ordered = [u for u, _ in messages.values()]
    context = lambda u: sum(u.get(k) or 0 for k in KEYS)
    return {"requests": len(ordered), "models": sorted({m for _, m in messages.values()}),
            **{k: sum(u.get(k) or 0 for u in ordered) for k in KEYS},
            "first_request_context": context(ordered[0]) if ordered else 0,
            "final_request_context": context(ordered[-1]) if ordered else 0,
            "tool_calls": dict(sorted(Counter(tools.values()).items())), "tool_errors": errors,
            "start": min(times) if times else None, "end": max(times) if times else None}


def percentile(values, share):
    ordered = sorted(values)
    position = (len(ordered) - 1) * share
    low, high = math.floor(position), math.ceil(position)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def spread(values):
    return {"pages": len(values), "mean": round(statistics.mean(values)), "median": round(statistics.median(values)),
            "p90": round(percentile(values, 0.9)), "max": round(max(values))}


def apportion(run, batch, selection, out):
    """Split one batch's measured final context into page estimates. Totals are measured; the split
    is an estimate: fixed baseline shared equally, output by the page's output characters, the rest by
    the page's packet characters plus its image."""
    text = (out / "packets" / f"{batch['id']}.txt").read_text(encoding="utf-8")
    import pipeline
    ranges = pipeline.page_ranges(text)
    lines = text.split("\n")
    weights, produced = {}, {}
    pages, _ = pipeline.parse((out / "reader" / f"{batch['id']}.txt").read_text(encoding="utf-8-sig"))
    entries = {e["page_id"]: e for e in selection["pages"]}
    for page_id in batch["pages"]:
        first, last = ranges[page_id]
        weights[page_id] = len("\n".join(lines[first - 1:last])) + (IMAGE_TOKENS if entries[page_id]["image_reasons"] else 0)
        produced[page_id] = sum(len("|".join(r)) for r in pages.get(page_id, {}).get("records", [])) or 1
    base, final, output = run["first_request_context"], run["final_request_context"], run["output_tokens"]
    variable = max(final - base - output, 0)
    return {p: base / len(weights) + variable * weights[p] / sum(weights.values())
            + output * produced[p] / sum(produced.values()) for p in weights}


def tokens(runs_file, out=PILOT2):
    selection = extract.load(out / "selection.json")
    entries = {e["page_id"]: e for e in selection["pages"]}
    runs, pages = {}, {}
    for batch_id, source in extract.load(runs_file).items():
        batch = next(b for b in selection["batches"] if b["id"] == batch_id)
        run = usage(source)
        run["pages"] = batch["pages"]
        run["transcript"] = Path(source).name
        runs[batch_id] = run
        pages.update(apportion(run, batch, selection, out))
    total = lambda key: sum(r[key] for r in runs.values())
    count = len(pages)
    billed = sum(total(k) for k in KEYS)
    by = lambda group: {name: spread([pages[p] for p in pages if group(p) == name])
                        for name in sorted({group(p) for p in pages})}
    report = {
        "basis": "context = final request context of each reader (same basis as Pilot 1's 15,800 per page); "
                 "cumulative = every request's input, cache write, cache read and output added up",
        "measured": {"batches": len(runs), "pages": count, "requests": total("requests"),
                     "context_tokens_per_page": round(total("final_request_context") / count),
                     "fixed_baseline_per_page": round(total("first_request_context") / count),
                     "input_tokens": total("input_tokens"), "cache_write_tokens": total("cache_creation_input_tokens"),
                     "cache_read_tokens": total("cache_read_input_tokens"), "output_tokens": total("output_tokens"),
                     "output_per_page": round(total("output_tokens") / count),
                     "cumulative_tokens_per_page": round(billed / count),
                     "tool_errors": total("tool_errors")},
        "per_page_estimate": {"note": "estimated split of measured batch totals", "all": spread(list(pages.values())),
                              "by_complexity": by(lambda p: entries[p]["complexity"]),
                              "by_mode": by(lambda p: entries[p]["mode"]),
                              "by_image": by(lambda p: "image" if entries[p]["image_reasons"] else "text_only"),
                              "pages": {p: round(v) for p, v in sorted(pages.items())}},
        "runs": runs}
    return report


def matches(item, others):
    """Is this knowledge item represented among the others on the same page?"""
    mine = extract.squash(item["source_text"])
    labels = {reg.norm(item["terms"]["en"]) if item.get("terms") else reg.norm(item.get("label")),
              reg.norm(item["terms"]["th"]) if item.get("terms") else ""} - {""}
    best = 0.0
    for other in others:
        theirs = extract.squash(other["source_text"])
        overlap = max(extract.contained(item["source_text"], other["source_text"]),
                      extract.contained(other["source_text"], item["source_text"]) if len(theirs) >= 0.3 * len(mine) else 0)
        terms = other.get("terms") or {}
        if labels & ({reg.norm(terms.get("en")), reg.norm(terms.get("th"))} - {""}):
            overlap = max(overlap, 0.6)
        best = max(best, overlap)
    return round(best, 3)


def recall(out=PILOT2):
    selection = extract.load(out / "selection.json")
    old = extract.load(PILOT1 / "pilot-inventory.json")
    new = extract.load(out / "inventory.json")
    old_rel = extract.load(PILOT1 / "pilot-relationships.json")
    new_rel = extract.load(out / "relationships.json")
    result = {}
    for entry in selection["pages"]:
        if entry["mode"] != "rerun":
            continue
        page = entry["page_id"]
        a = [i for i in old if i["page_id"] == page]
        b = [i for i in new if i["page_id"] == page]
        missed = [{"id": i["id"], "type": i["item_type"], "label": i["label"], "score": matches(i, b)} for i in a]
        added = [{"id": i["id"], "type": i["item_type"], "label": i["label"], "score": matches(i, a)} for i in b]
        result[page] = {"stratum": entry["stratum"], "image": bool(entry["image_reasons"]),
                        "pilot1_items": len(a), "pilot2_items": len(b),
                        "pilot1_found_in_pilot2": sum(x["score"] >= 0.5 for x in missed),
                        "pilot1_unmatched": [x for x in missed if x["score"] < 0.5],
                        "pilot2_unmatched": [x for x in added if x["score"] < 0.5],
                        "relationships": [sum(r["page_id"] == page for r in old_rel), sum(r["page_id"] == page for r in new_rel)],
                        "formulas": [sum(i["item_type"] == "formula" for i in a), sum(i["item_type"] == "formula" for i in b)],
                        "visuals": [sum(i["item_type"] in extract.VISUALS for i in a), sum(i["item_type"] in extract.VISUALS for i in b)]}
    return result


def models(out=PILOT2, other="reader-haiku"):
    """Run the second model's output for the same packets through the same assembly and compare."""
    import copy
    import shutil
    import tempfile
    import pipeline
    selection = extract.load(out / "selection.json")
    found = sorted(p.stem for p in (out / other).glob("*.txt"))
    batches = [b for b in selection["batches"] if b["id"] in found]
    wanted = {p for b in batches for p in b["pages"]}
    subset = {**selection, "run": "pilot2-haiku-check", "batches": batches,
              "pages": [e for e in selection["pages"] if e["page_id"] in wanted]}
    core, audit = extract.core(), extract.audit_index()[0]
    results = {}
    with tempfile.TemporaryDirectory() as temp:
        for name, folder in (("sonnet", "reader"), ("haiku", other)):
            target = Path(temp) / name
            shutil.copytree(out / "transcripts", target / "transcripts")
            shutil.copytree(out / "packets", target / "packets")
            (target / "reader").mkdir()
            for batch in batches:
                shutil.copy(out / folder / f"{batch['id']}.txt", target / "reader")
            # first-pass output of both models: retries are excluded so the error rates are comparable
            results[name] = pipeline.assemble(target, subset, core, audit, copy.deepcopy(reg.load()), {})
    report = {"batches": found, "pages": sorted(wanted)}
    for name, result in results.items():
        items = result["inventory"]
        report[name] = {"items": len(items), "relationships": len(result["relationships"]),
                        "rejected_records": len(result["problems"]),
                        "formulas": sum(i["item_type"] == "formula" for i in items),
                        "visuals": sum(i["item_type"] in extract.VISUALS for i in items),
                        "scan_corrections": sum(i["provenance"]["source_text_status"].startswith("scan_") for i in items),
                        "concerns": sum(bool(i["reader_concern"]) for i in items),
                        "mean_line_coverage": round(statistics.mean([c["line_coverage"] for c in result["coverage"]
                                                                     if c["status"] == "read"]), 3),
                        "errors": Counter(e for p in result["problems"] for e in p["errors"]).most_common(8)}
    for a, b in (("sonnet", "haiku"), ("haiku", "sonnet")):
        scores = [matches(i, [o for o in results[b]["inventory"] if o["page_id"] == i["page_id"]]) for i in results[a]["inventory"]]
        report[f"{a}_items_also_in_{b}"] = round(sum(s >= 0.5 for s in scores) / max(len(scores), 1), 3)
    report["sonnet_only"] = [[i["page_id"], i["item_type"], i["label"]] for i in results["sonnet"]["inventory"]
                             if matches(i, [o for o in results["haiku"]["inventory"] if o["page_id"] == i["page_id"]]) < 0.5]
    report["formula_notation"] = {name: [[i["page_id"], i["formula"]["notation"]] for i in result["inventory"] if "formula" in i]
                                  for name, result in results.items()}
    return report


def queue(out=PILOT2):
    rows = []
    for run, items in (("pilot1", extract.load(PILOT1 / "pilot-inventory.json")),
                       ("pilot2", extract.load(out / "inventory.json") if (out / "inventory.json").exists() else [])):
        for item in items:
            if item.get("reader_concern"):
                rows.append({"queue_id": f"V-{item['id']}", "run": run, "item": item["id"], "page_id": item["page_id"],
                             "pdf_page": item["pdf_page"], "label": item["label"], "source_text": item["source_text"],
                             "concern": item["reader_concern"], "linked_claims": [a["claim_id"] for a in item["audit"]],
                             "status": "pending_targeted_verification", "knowledge_state": "pending_review"})
    return rows


def apply_levels(path):
    registry = reg.load()
    given = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 2 and parts[0].startswith("TGP-") and parts[1] in ("2", "3", "4"):
            given[parts[0]] = (int(parts[1]), parts[2] if len(parts) > 2 and parts[2] != "-" else None)
    for entry in registry["entries"]:
        if not entry.get("level") and entry["pid"] in given:
            entry["level"], note = given[entry["pid"]]
            entry["level_basis"] = "haiku_screen_unreviewed"
            if note:
                entry["level_note"] = note
    reg.save(registry)
    return {"screened": len(given), "levels": dict(sorted(Counter(str(e.get("level")) for e in registry["entries"]).items()))}


if __name__ == "__main__":
    command = sys.argv[1]
    if command == "tokens":
        report = tokens(Path(sys.argv[2]))
        extract.write(PILOT2 / "tokens.json", report)
        print(json.dumps({"measured": report["measured"], "estimate": {k: v for k, v in report["per_page_estimate"].items()
                                                                        if k != "pages"}}, indent=1))
    elif command == "recall":
        result = recall()
        extract.write(PILOT2 / "pilot1-comparison.json", result)
        print(json.dumps(result, ensure_ascii=False, indent=1))
    elif command == "models":
        report = models()
        extract.write(PILOT2 / "haiku-vs-sonnet.json", report)
        print(json.dumps(report, ensure_ascii=False, indent=1))
    elif command == "queue":
        rows = queue()
        extract.write(PILOT2 / "verification-queue.json", rows)
        print(json.dumps(Counter(r["run"] for r in rows)))
    else:
        print(json.dumps(apply_levels(sys.argv[2])))
