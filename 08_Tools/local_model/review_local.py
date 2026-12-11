"""Local first-pass review of staged prose records, calibrated on already-reviewed records.

  python review_local.py judge --model qwen3.5:9b     # gold set + probes, resumable, GPU capped at 77 C
  python review_local.py judge --model gemma4:12b
  python review_local.py measure                      # routing options, error rates, projected Claude payload

Gold: Claude's earlier verdicts (decisions.json accept/fix_gloss, spot-verdicts.json). A short citation counts
as good, because the payload always shows the neighbouring lines. Probes: real records whose gloss is swapped
with another from the same page, or has a number changed. They measure recall only, never the error rate.
Staging only: nothing here changes an inventory.
"""
from __future__ import annotations

import argparse
import json
import random
import re

import extract_local as ex
import spot_check as sc
import stage_candidates as st
import triage_flags as tf
from extract_local import extract, qc, squash

WORK = ex.RUNS / (sc.RUN + "-staged") / "local-review"
HOT = 77
CONTEXT = 3  # neighbouring lines either side of the citation
SYSTEM = """You check one record extracted from a Thai geography textbook against the textbook lines.
The CLAIM is wrong if it says anything the lines do not say, changes a number, unit, year, name, place,
direction or cause, mistranslates a term, or describes a different thing. Buddhist era year minus 543 is the
same year. Missing detail is fine. Do not use outside knowledge. Quote the Thai words that support the claim,
then answer. verdict is "ok" only if every part of the claim is in the lines, otherwise "error"."""
SCHEMA = {"type": "object", "required": ["support", "verdict", "problem"], "properties": {
    "support": {"type": "string"}, "verdict": {"type": "string", "enum": ["ok", "error"]},
    "problem": {"type": "string"}}}

_pages: dict = {}


def page_lines(run, page_id):
    if (run, page_id) not in _pages:
        _pages[run, page_id] = extract.load(ex.RUNS / run / "transcripts" / f"{page_id}.json")["lines"]
    return _pages[run, page_id]


def window(item, run, context=CONTEXT):
    lines = page_lines(run, item["page_id"])
    cited = [r["n"] for r in item["provenance"]["reconstruction"]["lines"] if r["page_id"] == item["page_id"]]
    if not cited:
        return item["source_text"]
    return "\n".join(x["text"] for x in lines if min(cited) - context <= x["n"] <= max(cited) + context)


def claim(item):
    terms = " = ".join(t for t in (item["terms"].get("th"), item["terms"].get("en")) if t)
    return item["gloss_en"] + (f"\nTERM: {terms}" if item["terms"].get("th") else "")


def det_flags(item, run):
    """Cheap checks. number: unexplained number in the gloss. thai_term: not on the page."""
    text = window(item, run)
    page = "".join(squash(x["text"]) for x in page_lines(run, item["page_id"]))
    cited, flags = qc.numbers(text), []
    if any(n not in cited and tf.number_status(n, cited, page, text) is None for n in qc.numbers(item["gloss_en"])):
        flags.append("number")
    term = item["terms"].get("th")
    if term and squash(term) not in page:
        flags.append("thai_term")
    return flags


def gold():
    """[(key, run, item, label)] with label good or bad, from the ORIGINAL record text."""
    out, seen = [], set()
    verdicts = extract.load(ex.RUNS / sc.RUN / "review" / "spot-verdicts.json")
    sampled = extract.load(ex.RUNS / sc.RUN / "review" / "spot-sample.json")["items"]
    for run in (sc.RUN, sc.RETRY):
        items = {i["id"]: i for i in extract.load(ex.RUNS / run / "inventory.json")}
        labels = {}
        for key, d in extract.load(ex.RUNS / run / "review" / "decisions.json").items():
            if d.get("action") in ("accept", "fix_gloss"):
                labels[key] = ("good" if d["action"] == "accept" else "bad", "flagged")
        for entry in sampled:
            if entry["run"] == run:
                verdict, category = verdicts[entry["id"]][:2]
                good = verdict == "ok" or category == "citation_too_short"
                labels[entry["id"]] = ("good" if good else "bad", "spot")
        for key, (label, source) in sorted(labels.items()):
            item = items.get(key)
            if item and f"{run}/{key}" not in seen:
                seen.add(f"{run}/{key}")
                visual = sc.stratum(item) == "table_figure" or item["item_type"] in extract.VISUALS
                out.append({"key": f"{run}/{key}", "run": run, "item": item, "label": label,
                            "source": source, "visual": visual})
    return out


def probes(n=40):
    """Known-wrong records made from real ones."""
    prose = st.split()[0]
    rng = random.Random(sc.SEED)
    rng.shuffle(prose)
    swaps, numbers = [], []
    for item in prose:
        run = item["staging"]["run"]
        key = f"{run}/{item['id']}"
        found = re.search(r"(?<![\d.,])\d{2,}(?![\d.,])", item["gloss_en"])
        if found and len(numbers) < n:
            value = int(found.group())
            gloss = item["gloss_en"][:found.start()] + str(value + rng.choice((3, 7, 11))) + item["gloss_en"][found.end():]
            numbers.append({"key": "number:" + key, "run": run, "item": dict(item, gloss_en=gloss),
                            "label": "bad", "source": "probe_number", "visual": False})
            continue
        others = [o for o in prose if o["page_id"] == item["page_id"] and o["id"] != item["id"]
                  and not set(window(o, o["staging"]["run"], 0).split()) & set(window(item, run, CONTEXT).split())]
        if others and len(swaps) < n:
            other = rng.choice(others)
            swaps.append({"key": "swap:" + key, "run": run,
                          "item": dict(item, gloss_en=other["gloss_en"], terms=other["terms"]),
                          "label": "bad", "source": "probe_swap", "visual": False})
        if len(swaps) >= n and len(numbers) >= n:
            break
    return swaps + numbers


def results_path(model):
    return WORK / (re.sub(r"\W+", "-", model) + ".json")


def judge(model, limit=None):
    ex.ABORT_C = HOT
    ex.ensure_ollama()
    path = results_path(model)
    done = extract.load(path) if path.exists() else {}
    todo = [r for r in gold() + probes() if r["key"] not in done][:limit]
    for number, row in enumerate(todo, 1):
        item = row["item"]
        messages = [{"role": "system", "content": SYSTEM},
                    {"role": "user", "content": f"LINES:\n{window(item, row['run'])}\n\nCLAIM: {claim(item)}"}]
        text, stats = ex.chat(model, messages, SCHEMA)
        try:
            answer = json.loads(text)
        except ValueError:
            answer = {"verdict": "error", "problem": "unreadable answer"}
        done[row["key"]] = {"verdict": answer.get("verdict", "error"), "problem": answer.get("problem", ""),
                            "peak_c": stats["peak_c"]}
        extract.write(path, done)
        if number % 20 == 0 or number == len(todo):
            print(f"{model} {number}/{len(todo)} peak {max(v['peak_c'] for v in done.values())} C", flush=True)


def policies(models):
    """Name -> rule deciding whether a record is settled as acceptable without Claude."""
    out = {"checks only": lambda r: not r["flags"]}
    for name, answers in models.items():
        out[f"checks + {name}"] = lambda r, a=answers: not r["flags"] and a[r["key"]]["verdict"] == "ok"
    if len(models) > 1:
        both = lambda r: not r["flags"] and all(a[r["key"]]["verdict"] == "ok" for a in models.values())
        out["checks + both agree"] = both
        out["both agree, numbers to Claude"] = lambda r: both(r) and not qc.numbers(r["item"]["gloss_en"])
    return out


def measure():
    rows = gold() + probes()
    models = {p.stem: extract.load(p) for p in sorted(WORK.glob("*.json")) if p.stem != "measure"}
    models = {k: v for k, v in models.items() if all(r["key"] in v for r in rows)}
    for row in rows:
        row["flags"] = det_flags(row["item"], row["run"])
    prose = st.split()[0]
    for item in prose:
        item_flags = det_flags(item, item["staging"]["run"])
        item["staging"]["det"] = item_flags
    report = {"gold": {}, "probes": {}, "projection": {}}
    natural = [r for r in rows if not r["source"].startswith("probe") and not r["visual"]]
    for name, settle in policies(models).items():
        for group, subset in (("all prose gold", natural),
                              ("spot sample only", [r for r in natural if r["source"] == "spot"])):
            settled = [r for r in subset if settle(r)]
            wrong = sum(r["label"] == "bad" for r in settled)
            bad = sum(r["label"] == "bad" for r in subset)
            lo, hi = sc.wilson(wrong, len(settled)) if settled else (0, 1)
            report["gold"][f"{name} | {group}"] = {
                "records": len(subset), "bad": bad, "settled": len(settled), "bad_settled": wrong,
                "settled_share": round(len(settled) / len(subset), 2),
                "error_on_settled": round(wrong / len(settled), 3) if settled else None,
                "error_95": [round(lo, 3), round(hi, 3)]}
        for kind in ("probe_swap", "probe_number"):
            subset = [r for r in rows if r["source"] == kind]
            report["probes"][f"{name} | {kind}"] = f"caught {sum(not settle(r) for r in subset)}/{len(subset)}"
    # projection: share of gold escalated, applied to the real staged records and their real payload size
    sizes = [len(claim(i)) + len(window(i, i["staging"]["run"], 1)) + 20 for i in prose]
    for name, settle in policies(models).items():
        spot = [r for r in natural if r["source"] == "spot"]
        share = 1 - sum(settle(r) for r in spot) / len(spot)
        chars = int(share * sum(sizes))
        report["projection"][name] = {"escalated_share": round(share, 2), "records": int(share * len(prose)),
                                      "payload_chars": chars, "input_tokens_low_high": [chars // 2, int(chars / 1.2)]}
    report["projection"]["no local filter, compact payload"] = {"records": len(prose), "payload_chars": sum(sizes),
                                                                "input_tokens_low_high": [sum(sizes) // 2, int(sum(sizes) / 1.2)]}
    report["staged_prose_det_flags"] = {f: sum(f in i["staging"]["det"] for i in prose) for f in ("number", "thai_term")}
    core = {squash(c["label"]["th"]) for c in extract.load(ex.TOOLS.parent / "03_Atlas_Core" / "data" / "concepts.json")
            if c["label"].get("th")}
    report["records_whose_thai_term_is_in_core"] = sum(squash(i["terms"].get("th") or "") in core for i in prose)
    extract.write(WORK / "measure.json", report)
    print(json.dumps(report, indent=1, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["judge", "measure"])
    parser.add_argument("--model")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    judge(args.model, args.limit) if args.command == "judge" else measure()


if __name__ == "__main__":
    main()
