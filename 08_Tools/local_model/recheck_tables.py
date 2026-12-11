"""Local re-read of pages with table, figure or short-line records (queue from stage_candidates.py).

  python recheck_tables.py --limit 5      # next 5 pages, local Ollama, heat guarded, resumable

This only sorts the queue. It re-reads each page as two halves and reports records whose gloss numbers
do not appear in the new reading. A number that does appear may still sit in the wrong column or row, so
no record is ever released here: all stay excluded until someone checks them against the scan image.
"""
from __future__ import annotations

import argparse
from collections import Counter

import extract_local as ex
from extract_local import extract, qc
from stage_candidates import OUT


def judge(gloss, reading):
    plain = lambda values: {v.replace(",", "") for v in values}
    wanted, found = plain(qc.numbers(gloss)), plain(qc.numbers(reading))
    if not wanted:
        return {"status": "no_numbers"}
    missing = sorted(wanted - found - {str(int(v) - 543) for v in found if v.isdigit()})
    return {"status": "numbers_missing", "missing": missing} if missing else {"status": "numbers_reread"}


def main(limit):
    queue = extract.load(OUT / "recheck" / "queue.json")
    glosses = {(i["staging"]["run"], i["id"]): i["gloss_en"] for i in extract.load(OUT / "recheck" / "inventory.json")}
    path = OUT / "recheck" / "results.json"
    results = extract.load(path) if path.exists() else {}
    todo = [key for key in queue if key not in results][:limit]
    for key in todo:
        run, page_id = key.split("/")
        halves = []
        if any(qc.numbers(glosses[run, i]) for i in queue[key]):  # no numbers, nothing to compare
            ex.ensure_ollama()
            for part in "ab":
                ex.wait_cool()
                halves.append(qc.ocr_page(*qc.parse_page(page_id), part=part))
        reading = "\n".join(halves)
        results[key] = {i: judge(glosses[run, i], reading) for i in queue[key]}
        extract.write(path, results)  # after every page, so a stopped run resumes
        print(key, dict(Counter(r["status"] for r in results[key].values())), flush=True)
    print(f"pages done {len(results)} of {len(queue)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--limit", type=int, default=5)
    main(ap.parse_args().limit)
