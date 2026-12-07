"""Bounded incremental rollout: five groups of six consecutive new pages, one smoke batch first.
Scripts decide what is read, reviewed, quarantined and passed. Readers are the `tgeo-reader` subagent.

  plan        [OUT]            choose the pages, group them and write transcripts (needs local OCR)
  quarantine                   rank the queued concerns by harm and rebuild the quarantine overlay
  review      OUT BATCH        write the image-checked quality review packet (needs Pillow)
  gate        OUT BATCH        check one batch; exit 1 if it fails
  costs       OUT SESSION      token use of a coordinating session and its readers, by category

Reading, building and retries use pipeline.py (packet, status, build, retry).
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys

import compare
import extract
import pipeline
import registry as reg
import transcript as ocr

HERE = Path(__file__).resolve().parent
ROLLOUT = HERE / "rollout1"
QUARANTINE = HERE / "quarantine"
SEED = "tgeo-phase2-rollout-1"
GROUP = 6
QUOTA = {"PHYS": 2, "HUM": 2, "TECH": 1}
SAMPLE_SHARE = 0.10
HIGH_ERROR_SHARE = 0.05
HIGH_MISSES = 1
HIGH_RELATION_ERRORS = 1  # each one is quarantined; a second fails the batch
# educational harm, worst first
TIERS = ["formula_units", "causal_process", "classification_definition", "numeric_fact", "source_inconsistency", "typo"]
BUILT = ("inventory", "relationships", "page-coverage", "build-problems", "duplicates", "id-ledger")

REVIEW = """# TGeo quality review
Check extracted items against the page images. Open each listed image once. Items marked * need exactly one
verdict line; unmarked items are shown so that you can tell what is missing. Judge: wording, numbers, operators,
super/subscripts, units, diagram or map labels, item type, and whether the gloss says what the page says.
Judge fidelity to the page only. Do not research and do not correct the textbook.
A marked relation needs a verdict too. Its evidence items are quoted after it. Answer ERR high when that evidence
does not support the relation or its direction, even if the relation is true in general.
Output one record per line:
OK|n
ERR|n|high or low|what differs from the page      high = a learner would learn something wrong
MISS|page_id|high or low|formula, figure, table or fact on the page that no item covers
E|review                                           last line; without it the review is incomplete
"""


def windows(rows, used):
    """Runs of GROUP consecutive unread content pages in one volume."""
    usable = {r["page_id"] for r in rows if r["disposition"] == "pending_extraction" and r["page_id"] not in used
              and r["signals"]["thai"] >= 150 and r["signals"]["reference_cues"] < 4}
    found = []
    for page in sorted(usable):
        group = [page]
        while len(group) < GROUP:
            group.append(pipeline.neighbour(group[-1], 1))
        if all(p in usable for p in group):
            found.append(group)
    return found


def choose(candidates, score, seed=SEED):
    """Seeded choice. The first window (smoke batch) must hold quantitative and visual pages; later windows
    fill the discipline quota from distinct volumes and never overlap."""
    order = sorted(candidates, key=lambda g: extract.sha(f"{seed}:{g[0]}".encode()))
    smoke = next((g for g in order if {"quantitative", "visual"} <= {score(p)[1] for p in g}), None)
    if smoke is None:
        sys.exit("no window holds both a quantitative and a visual page")
    chosen = [smoke]
    left = Counter(QUOTA)
    left[extract.discipline(smoke[0])] -= 1
    for group in order:
        field = extract.discipline(group[0])
        if left[field] > 0 and group[0].rsplit("-p", 1)[0] not in {g[0].rsplit("-p", 1)[0] for g in chosen}:
            chosen.append(group)
            left[field] -= 1
    if len(chosen) != sum(QUOTA.values()):
        sys.exit(f"only {len(chosen)} windows satisfy the quota")
    return chosen


def plan(out, seed=SEED):
    rows = extract.ledger()
    used = set()
    for earlier in (HERE / "pilot" / "selection.json", HERE / "pilot2" / "selection.json"):
        used |= {p["page_id"] for p in extract.load(earlier)["pages"]}
    cache = {}

    def score(page_id):
        if page_id not in cache:
            value, f = pipeline.scored(page_id)
            cache[page_id] = (f, pipeline.complexity(f))
        return cache[page_id]

    chosen = choose(windows(rows, used), score, seed)
    available = {r["page_id"] for r in rows}
    pages, batches = [], []
    for number, group in enumerate(chosen, 1):
        identifier = "r1-smoke" if number == 1 else f"r1-b{number}"
        context = [p for p in (pipeline.neighbour(group[0], -1), pipeline.neighbour(group[-1], 1)) if p in available]
        kinds = {}
        for page_id in group:
            f, kind = score(page_id)
            kinds[page_id] = kind
            pages.append({"page_id": page_id, "stratum": identifier, "mode": "new", "complexity": kind,
                          "image_reasons": pipeline.image_policy(page_id, kind, f, seed), "features": f})
        batches.append({"id": identifier, "pages": group, "context": context, "complexity": kinds})
    selection = {"run": out.name, "seed": seed, "audit_snapshot": extract.AUDIT_SNAPSHOT, "merge_version": ocr.VERSION,
                 "packet_version": pipeline.PACKET_VERSION, "image_width": pipeline.IMAGE_WIDTH,
                 "context_lines": pipeline.CONTEXT_LINES, "retrieval_limit": pipeline.RETRIEVAL_LIMIT,
                 "reader": {"model": "sonnet", "agent": "tgeo-reader"}, "smoke_batch": "r1-smoke",
                 "pages": sorted(pages, key=lambda e: e["page_id"]),
                 "context_pages": sorted({c for b in batches for c in b["context"]} - {p["page_id"] for p in pages}),
                 "batches": batches}
    extract.write(out / "selection.json", selection)
    pipeline.make_transcripts(out, [e["page_id"] for e in selection["pages"]] + selection["context_pages"])
    return selection


def read_optional(path, empty):
    return extract.load(path) if path.exists() else empty


def runs(root=HERE):
    """Every extraction run with its built inventory and relationships."""
    found = [("pilot1", root / "pilot" / "pilot-inventory.json", root / "pilot" / "pilot-relationships.json", None)]
    for folder in sorted([root / "pilot2", *root.glob("rollout*")]):
        if folder.is_dir():
            found.append((folder.name, folder / "inventory.json", folder / "relationships.json", folder / "review"))
    return found


def parse_review(text):
    verdicts, misses, bad, complete = {}, [], [], False
    for raw in text.splitlines():
        fields = [f.strip() for f in raw.strip().split("|", 3)]
        tag = fields[0]
        if tag == "OK" and len(fields) == 2 and fields[1].isdigit():
            verdicts[int(fields[1])] = None
        elif tag == "ERR" and len(fields) == 4 and fields[1].isdigit() and fields[2] in ("high", "low"):
            verdicts[int(fields[1])] = {"severity": fields[2], "problem": fields[3]}
        elif tag == "MISS" and len(fields) == 4 and fields[2] in ("high", "low"):
            misses.append({"page_id": fields[1], "severity": fields[2], "problem": fields[3]})
        elif raw.strip() == "E|review":
            complete = True
        elif raw.strip() and not raw.startswith(("#", "```")):
            bad.append(raw.strip()[:200])
    return {"verdicts": verdicts, "misses": misses, "malformed": bad, "complete": complete}


def review_reasons(item):
    """Why an item must be checked against the image; empty for items that are only sampled."""
    reasons = []
    if item["item_type"] == "formula":
        reasons.append("formula")
    if item["item_type"] in extract.VISUALS:
        reasons.append("visual")
    provenance = item["provenance"]
    unclear = any(x["agreement"] is not None and x["agreement"] < 0.5
                  and {"numbers_differ", "low_confidence"} & set(x["flags"])
                  for x in provenance.get("reconstruction", {}).get("lines", []))
    if unclear or provenance["source_text_status"] == "scan_correction_single_reader":
        reasons.append("ambiguous_text")
    if item["reader_concern"]:
        reasons.append("reader_concern")
    return reasons


def review_selection(items, seed=SEED):
    """item id -> reasons. Mandatory items plus a seeded tenth (at least one) of the others on each page."""
    marked = {i["id"]: review_reasons(i) for i in items}
    for page in sorted({i["page_id"] for i in items}):
        rest = sorted((i["id"] for i in items if i["page_id"] == page and not marked[i["id"]]),
                      key=lambda x: extract.sha(f"{seed}:review:{x}".encode()))
        for identifier in rest[:math.ceil(len(rest) * SAMPLE_SHARE)]:
            marked[identifier] = ["sample"]
    return {k: v for k, v in marked.items() if v}


def review(out, batch_id, images=True, registry_path=reg.PATH):
    selection = extract.load(out / "selection.json")
    batch = next(b for b in selection["batches"] if b["id"] == batch_id)
    items = [i for i in extract.load(out / "inventory.json") if i["page_id"] in batch["pages"]]
    marked = review_selection(items)
    relations = [r for r in extract.load(out / "relationships.json") if r["page_id"] in batch["pages"]]
    by_id = {i["id"]: i for i in items}
    names = {**{c["id"]: c["label"]["en"] for c in extract.core()["concepts"]},
             **{e["pid"]: e["en"] for e in reg.load(registry_path)["entries"]}}
    reasons = {**marked, **{r["id"]: ["relation"] for r in relations}}
    lines, numbers, n = REVIEW.rstrip("\n").split("\n"), {}, 0
    for page_id in batch["pages"]:
        mine = [i for i in items if i["page_id"] == page_id]
        if not any(i["id"] in marked for i in mine) and not any(r["page_id"] == page_id for r in relations):
            continue
        path = out / "work" / "images" / f"{page_id}.jpg"
        if images and not path.exists():
            from PIL import Image
            path.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(extract.BATCH / page_id / "scan.png") as scan:
                scan.convert("L").resize((pipeline.IMAGE_WIDTH, round(scan.height * pipeline.IMAGE_WIDTH / scan.width))).save(path, quality=80)
        lines.append(f"=== PAGE {page_id} | image: {path}")
        for item in mine:
            if item["id"] not in marked:
                lines.append(f"- {item['item_type']}: {item['gloss_en']}")
                continue
            n += 1
            numbers[str(n)] = item["id"]
            wording = " ".join(item["source_text"].split())[:400]
            lines.append(f"*{n} {item['item_type']}: {item['gloss_en']} || wording: {wording}")
            for field in ("formula", "visual"):
                if field in item:
                    lines.append(f"   {field}: {json.dumps(item[field], ensure_ascii=False)}")
        for row in (r for r in relations if r["page_id"] == page_id):
            n += 1
            numbers[str(n)] = row["id"]
            proof = "; ".join(f"{e} {by_id[e]['label']}: {by_id[e]['gloss_en']}" for e in row["evidence_item_ids"] if e in by_id)
            lines.append(f"*{n} relation: {names.get(row['from'], row['from'])} --{row['type']}--> "
                         f"{names.get(row['to'], row['to'])} || evidence: {proof}")
    extract.write(out / "review" / f"{batch_id}.txt", "\n".join(lines) + "\n")
    extract.write(out / "review" / f"{batch_id}.map.json",
                  {"items": numbers, "reasons": {k: reasons[k] for k in numbers.values()},
                   "relations": [int(k) for k, v in numbers.items() if reasons[v] == ["relation"]]})
    target = out / "review" / f"{batch_id}.out.txt"
    if not target.exists() or pipeline.unwritten(target):
        extract.write(target, pipeline.STUB + "\n")
    return {"marked": n, "items": len(items), "read": f"review/{batch_id}.txt", "write_to": f"review/{batch_id}.out.txt",
            "reasons": dict(Counter(r for k in numbers.values() for r in reasons[k]))}


def review_findings(folder):
    """item id -> review error, for every completed review file of a run."""
    found = {}
    if folder is None or not folder.exists():
        return found
    for path in sorted(folder.glob("*.map.json")):
        batch_id = path.name[:-len(".map.json")]
        output = folder / f"{batch_id}.out.txt"
        if not output.exists():
            continue
        numbers = extract.load(path)["items"]
        for n, verdict in parse_review(output.read_text(encoding="utf-8-sig"))["verdicts"].items():
            if verdict and str(n) in numbers:
                found[numbers[str(n)]] = verdict
    return found


def overlay(queue, triage, all_runs, reconciliation):
    """The quarantine overlay: pure, never rewrites a run's files. Queued concerns must all be ranked."""
    missing = sorted({q["queue_id"] for q in queue} - set(triage))
    unknown = sorted({t["tier"] for t in triage.values()} - set(TIERS))
    if missing or unknown:
        raise ValueError(f"untriaged concerns {missing}; unknown tiers {unknown}")
    assertions = {}
    for row in queue:
        assertions[row["item"]] = {"tier": triage[row["queue_id"]]["tier"], "why": triage[row["queue_id"]]["why"],
                                   "origin": "verification_queue", "concern": row["concern"]}
    for name, inventory, rows, findings in all_runs:
        edges = {row["id"] for row in rows}
        for item in inventory:
            if item.get("reader_concern") and item["id"] not in assertions:
                assertions[item["id"]] = {"tier": "untriaged", "why": f"new reader concern in {name}",
                                          "origin": "reader_concern", "concern": item["reader_concern"]}
        for identifier, verdict in findings.items():
            if identifier not in assertions and identifier not in edges:
                assertions[identifier] = {"tier": "untriaged", "why": f"quality review ({verdict['severity']}) in {name}",
                                          "origin": "quality_review", "concern": verdict["problem"]}
    withheld = {d["id"] for d in reconciliation if d["decision"] == "withhold"}
    candidates = sorted(d["id"] for d in reconciliation if d["decision"] != "withhold")
    relationships = {}
    for _, _, rows, findings in all_runs:
        for row in rows:
            cause = sorted(set(row["evidence_item_ids"]) & set(assertions))
            if row["id"] in withheld:
                relationships[row["id"]] = {"state": "withheld", "evidence": cause}
            elif row["id"] in findings:
                relationships[row["id"]] = {"state": "quarantined_pending_check", "evidence": cause,
                                            "concern": findings[row["id"]]["problem"]}
            elif cause:
                relationships[row["id"]] = {"state": "quarantined_pending_check", "evidence": cause}
    rank = {t: n for n, t in enumerate(["untriaged", *TIERS])}
    ordered = sorted(assertions, key=lambda i: (rank[assertions[i]["tier"]], i))
    return {"rule": "Assertions listed here are not established knowledge until a targeted check clears them. "
                    "This overlay is separate from, and does not change, the Fact Audit's unresolved claims. "
                    "Untriaged entries come first because their harm is unknown.",
            "items": [{"item": i, "state": "quarantined_pending_check", **assertions[i]} for i in ordered],
            "relationships": dict(sorted(relationships.items())),
            "reconciliation_editorial_candidates": candidates}


def quarantine(root=HERE):
    loaded = [(name, read_optional(i, []), read_optional(r, []), review_findings(f)) for name, i, r, f in runs(root)]
    result = overlay(extract.load(root / "pilot2" / "verification-queue.json"),
                     extract.load(root / "quarantine" / "concern-triage.json"), loaded,
                     extract.load(root / "pilot2" / "relationship-reconciliation.json")["decisions"])
    extract.write(root / "quarantine" / "quarantine.json", result)
    return {"items": len(result["items"]), "relationships": len(result["relationships"]),
            "by_tier": dict(Counter(i["tier"] for i in result["items"]))}


def snapshot(out, registry_path):
    paths = [out / f"{name}.json" for name in BUILT] + [registry_path]
    return {p.name: extract.sha(p.read_bytes()) for p in paths if p.exists()}


def resume_evidence(out, batch):
    row = read_optional(out / "resume-log.json", {}).get(batch["id"])
    if not row:
        return {"pass": False, "detail": "no interruption was recorded by `pipeline.py status`"}
    main = out / "reader" / f"{batch['id']}.txt"
    kept = extract.sha(main.read_bytes()) == row["interrupted_sha256"]
    resumed = bool(pipeline.rounds(out, batch["id"], "resume"))
    partial = 0 < len(row["complete_before"]) < len(batch["pages"])
    return {"pass": kept and resumed and partial, "first_pass_unchanged": kept, "resume_written": resumed,
            "pages_complete_at_interruption": row["complete_before"], "pages_resumed": row["pages"]}


def review_result(out, batch_id):
    mapping, output = out / "review" / f"{batch_id}.map.json", out / "review" / f"{batch_id}.out.txt"
    if not mapping.exists() or not output.exists() or pipeline.unwritten(output):
        return {"pass": False, "detail": "review not run"}
    numbers = {int(n) for n in extract.load(mapping)["items"]} - set(extract.load(mapping).get("relations", []))
    found = parse_review(output.read_text(encoding="utf-8-sig"))
    errors = {n: v for n, v in found["verdicts"].items() if v and n in numbers}
    high = sum(v["severity"] == "high" for v in errors.values())
    misses = [m for m in found["misses"] if m["severity"] == "high"]
    unjudged = sorted(numbers - set(found["verdicts"]))
    share = high / max(len(numbers), 1)
    return {"pass": found["complete"] and not unjudged and not found["malformed"] and share <= HIGH_ERROR_SHARE
            and len(misses) <= HIGH_MISSES,
            "reviewed": len(numbers), "unjudged": unjudged, "errors": len(errors), "high_errors": high,
            "high_error_share": round(share, 3), "misses": len(found["misses"]), "high_misses": len(misses),
            "malformed": found["malformed"]}


def relation_result(out, batch_id):
    """Relations are judged apart from items, so they cannot dilute the item error share."""
    mapping, output = out / "review" / f"{batch_id}.map.json", out / "review" / f"{batch_id}.out.txt"
    saved = read_optional(mapping, {})
    if "relations" not in saved or not output.exists() or pipeline.unwritten(output):
        return {"pass": False, "detail": "relationship review not run"}
    found = parse_review(output.read_text(encoding="utf-8-sig"))
    unjudged = [n for n in saved["relations"] if n not in found["verdicts"]]
    errors = {saved["items"][str(n)]: found["verdicts"][n] for n in saved["relations"] if found["verdicts"].get(n)}
    high = sum(v["severity"] == "high" for v in errors.values())
    return {"pass": found["complete"] and not unjudged and high <= HIGH_RELATION_ERRORS,
            "reviewed": len(saved["relations"]), "unjudged": unjudged, "high_errors": high, "quarantined": sorted(errors)}


def gate(out, batch_id, registry_path=reg.PATH, *, require_smoke_resume=True):
    selection = extract.load(out / "selection.json")
    batch = next(b for b in selection["batches"] if b["id"] == batch_id)
    smoke = selection["smoke_batch"] if require_smoke_resume else None
    checks = {}
    pipeline.build(out, registry_path)
    first = snapshot(out, registry_path)
    pipeline.build(out, registry_path)
    second = snapshot(out, registry_path)
    checks["idempotent_rebuild"] = {"pass": first == second, "changed": sorted(k for k in second if first.get(k) != second[k])}
    result = {key: extract.load(out / f"{name}.json") for key, name in
              (("inventory", "inventory"), ("relationships", "relationships"), ("coverage", "page-coverage"),
               ("problems", "build-problems"))}
    errors, warnings = pipeline.check(selection, extract.core(), reg.load(registry_path), result)
    others = [p for b in selection["batches"] if b["id"] != batch_id for p in b["pages"]]
    mine = [e for e in errors if not any(p in e for p in others)]
    checks["validator"] = {"pass": not mine, "errors": mine,
                           "warnings": [w for w in warnings if not any(p in w for p in others)]}
    if batch_id == smoke:
        checks["interrupt_resume"] = resume_evidence(out, batch)
    elif smoke is not None:
        passed = read_optional(out / "gate" / f"{smoke}.json", {}).get("pass", False)
        checks["smoke_gate_passed_first"] = {"pass": passed}
    checks["quality_review"] = review_result(out, batch_id)
    checks["relationship_review"] = relation_result(out, batch_id)
    report = {"batch": batch_id, "pass": all(c["pass"] for c in checks.values()),
              "thresholds": {"high_error_share": HIGH_ERROR_SHARE, "high_misses": HIGH_MISSES,
                             "high_relation_errors": HIGH_RELATION_ERRORS, "sample_share": SAMPLE_SHARE},
              "checks": checks}
    extract.write(out / "gate" / f"{batch_id}.json", report)
    return report


def categories(run):
    return {"requests": run["requests"], "input_tokens": run["input_tokens"],
            "cache_write_tokens": run["cache_creation_input_tokens"],
            "cache_read_tokens": run["cache_read_input_tokens"], "output_tokens": run["output_tokens"]}


def total(rows):
    return {k: sum(r[k] for r in rows) for k in ("requests", "input_tokens", "cache_write_tokens",
                                                 "cache_read_tokens", "output_tokens")}


def costs(out, session):
    """The coordinating session's own transcript plus every subagent it started."""
    session = Path(session)
    coordinator = categories(compare.usage(session))
    readers = []
    for path in sorted((session.with_suffix("") / "subagents").glob("agent-*.jsonl")):
        meta = read_optional(path.with_name(path.stem + ".meta.json"), {})
        run = compare.usage(path)
        readers.append({"task": meta.get("description"), "agent_type": meta.get("agentType"), "models": run["models"],
                        "first_request_context": run["first_request_context"],
                        "final_request_context": run["final_request_context"], **categories(run)})
    pages = sum(c["status"] == "read" for c in read_optional(out / "page-coverage.json", []))
    all_readers = total(readers)
    combined = total([all_readers, coordinator])
    per = lambda row: {k: round(v / pages) for k, v in row.items() if k != "requests"} if pages else None
    report = {"pages_read": pages, "coordinator": coordinator, "readers_total": all_readers, "combined": combined,
              "per_page": {"readers": per(all_readers), "coordinator": per(coordinator), "combined": per(combined),
                           "reader_final_context": round(sum(r["final_request_context"] for r in readers) / pages) if pages else None},
              "readers": readers,
              "note": "measured up to the moment this command ran; the coordinator's closing report is not included"}
    extract.write(out / "costs.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["plan", "quarantine", "review", "gate", "costs"])
    parser.add_argument("out", type=Path, nargs="?", default=ROLLOUT)
    parser.add_argument("target", nargs="?", help="batch id, or the session transcript for costs")
    args = parser.parse_args()
    out = args.out.resolve()
    if args.command == "plan":
        if (out / "selection.json").exists():
            sys.exit("selection.json exists; delete it to replan")
        for b in plan(out)["batches"]:
            print(b["id"], b["pages"][0], "..", b["pages"][-1], " ".join(b["complexity"].values()))
    elif args.command == "quarantine":
        print(json.dumps(quarantine()))
    elif args.command == "review":
        print(json.dumps(review(out, args.target)))
    elif args.command == "gate":
        report = gate(out, args.target)
        quarantine()  # concerns and review findings of this batch join the overlay whether or not it passed
        print(json.dumps(report, ensure_ascii=False, indent=1))
        sys.exit(0 if report["pass"] else 1)
    else:
        print(json.dumps(costs(out, args.target), indent=1))


if __name__ == "__main__":
    main()
