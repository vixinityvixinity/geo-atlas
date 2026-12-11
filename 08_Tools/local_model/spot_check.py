"""Reproducible spot-check sample of unflagged local-extraction records, and its error rates.

  python spot_check.py sample   # writes <run>/review/spot-sample.json
  python spot_check.py report   # needs <run>/review/spot-verdicts.json {item_id: [verdict, category, note]}
Verdicts: ok, minor (usable, imprecise), wrong (would mislead if ingested).
"""
from __future__ import annotations

import json
import math
import random
import re
import sys
from collections import Counter

import extract_local as ex
from extract_local import extract

RUN, RETRY, SEED = "night-01", "night-01-retry", 20261211
SIZE = {"prose": 45, "table_figure": 15}
CAPTION = re.compile(r"(ภาพที่|ตารางที่|Figure|Table)\s*\d")


def stratum(item):
    """table_figure: cites a caption or table markup, or mostly short or numeric lines."""
    lines = [x for x in item["source_text"].splitlines() if x.strip()]
    text = " ".join(lines)
    short = sum(len(x) for x in lines) / max(len(lines), 1) < 40
    numeric = sum(c.isdigit() for c in text) > 0.15 * max(len(text), 1)
    return "table_figure" if short or numeric or "<t" in text or CAPTION.match(text.strip()) else "prose"


def population():
    """Unflagged, undecided, content records. Retried pages come from the retry run only."""
    retried = {i["page_id"] for i in extract.load(ex.RUNS / RETRY / "inventory.json")}
    out = []
    for run in (RUN, RETRY):
        base = ex.RUNS / run
        skip = {f["id"] for f in extract.load(base / "flags.json")}
        skip |= set(extract.load(base / "review" / "excluded.json")["excluded"])
        skip |= set(extract.load(base / "review" / "decisions.json"))
        out += [dict(i, run=run) for i in extract.load(base / "inventory.json")
                if i["id"] not in skip and (run == RETRY or i["page_id"] not in retried)]
    return out


def sample(items):
    rng, picked = random.Random(SEED), []
    for name, n in SIZE.items():
        group = sorted((i for i in items if stratum(i) == name), key=lambda i: (i["id"], i["run"]))
        rng.shuffle(group)
        # even spacing over a book-ordered list keeps every book in proportion
        group = sorted(group, key=lambda i: i["volume_id"])
        step = len(group) / n
        start = rng.random() * step
        picked += [dict(group[int(start + k * step)], stratum=name) for k in range(n)]
    return picked


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(mid - half, 0), min(mid + half, 1)


def report():
    review = ex.RUNS / RUN / "review"
    picked = extract.load(review / "spot-sample.json")
    verdicts = extract.load(review / "spot-verdicts.json")
    total = picked["population"]
    weighted, var = {"wrong": 0.0, "not_ok": 0.0}, {"wrong": 0.0, "not_ok": 0.0}
    for name in SIZE:
        got = [verdicts[i["id"]] for i in picked["items"] if i["stratum"] == name]
        for label, bad in (("wrong", ("wrong",)), ("not_ok", ("wrong", "minor"))):
            k = sum(v[0] in bad for v in got)
            lo, hi = wilson(k, len(got))
            share = total[name] / sum(total.values())
            weighted[label] += k / len(got) * share
            var[label] += share ** 2 * k / len(got) * (1 - k / len(got)) / len(got)
            print(f"{name:13} {label:7} {k}/{len(got)} = {k / len(got):.0%} (95% {lo:.0%}-{hi:.0%})")
        print("  ", dict(Counter(v[1] for v in got if v[0] != "ok")))
    print("population", total, "weighted", {k: f"{v:.0%} +/- {1.96 * math.sqrt(var[k]):.0%}" for k, v in weighted.items()})


def main(command):
    if command == "report":
        return report()
    items = population()
    picked = sample(items)
    extract.write(ex.RUNS / RUN / "review" / "spot-sample.json", {
        "seed": SEED, "population": dict(Counter(stratum(i) for i in items)),
        "items": [{k: i[k] for k in ("id", "run", "page_id", "stratum")} for i in picked]})
    for i in picked:
        print(f"{i['id']}{' R' if i['run'] == RETRY else ''} [{i['stratum'][0]}] {i['gloss_en']} "
              f"|T {i['terms'].get('en') or ''} / {i['terms'].get('th') or ''} |S {' '.join(i['source_text'].split())[:420]}")


if __name__ == "__main__":
    main(sys.argv[1])
