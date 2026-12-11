"""Benchmark quote_check.py against Claude-verified scan transcripts.

Ground truth: transcripts.json of a reviewed scope (each transcript was read
from the scan by Claude). Cases built deterministically from a sample:
  positive   transcript vs its own page          -> expect supported
  wrong_page transcript vs another sampled page  -> expect not supported
  number     transcript with one number changed  -> expect not supported
Writes a JSON report (ids, verdicts, scores; no source text).

  python benchmark.py --transcripts <transcripts.json> --n 20 --out report.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import quote_check as qc  # noqa: E402


def bump_number(text: str) -> str | None:
    m = re.search(r"[0-9๐-๙]+", text)
    if not m:
        return None
    d = qc.unicodedata.normalize("NFC", m.group()).translate(qc.THAI_DIGITS)
    new = str(int(d) + 7)
    return text[:m.start()] + new + text[m.end():]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--transcripts", required=True)
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default=qc.MODEL)
    a = ap.parse_args(argv)

    rows = [r for r in json.loads(Path(a.transcripts).read_text(encoding="utf-8")) if r.get("transcript")]
    rows.sort(key=lambda r: r["claim_id"])
    step = max(len(rows) // a.n, 1)
    sample = rows[::step][: a.n]

    cases = []
    for i, r in enumerate(sample):
        page = r["item_id"]
        cases.append(("positive", r["claim_id"], page, r["transcript"]))
        other = next((s["item_id"] for s in sample[i + 1:] + sample[:i]
                      if qc.parse_page(s["item_id"]) != qc.parse_page(page)), None)
        if other:
            cases.append(("wrong_page", r["claim_id"], other, r["transcript"]))
        bumped = bump_number(r["transcript"])
        if bumped:
            cases.append(("number", r["claim_id"], page, bumped))

    results, t0 = [], time.time()
    for kind, cid, page, quote in cases:
        res = qc.check(page, quote, a.model)
        ok = res["verdict"] == "supported" if kind == "positive" else res["verdict"] != "supported"
        results.append({"kind": kind, "claim_id": cid, "agree": ok, **res})
        print(kind, cid, res["verdict"], res["similarity"], "OK" if ok else "DISAGREE", file=sys.stderr)

    by = {}
    for k in ("positive", "wrong_page", "number"):
        rs = [r for r in results if r["kind"] == k]
        by[k] = {"cases": len(rs), "agree": sum(r["agree"] for r in rs),
                 "verdicts": dict(Counter(r["verdict"] for r in rs))}
    report = {
        "model": a.model, "transcripts": Path(a.transcripts).name, "sample": len(sample),
        "pages_ocr": len({qc.parse_page(r["item_id"]) for r in sample}),
        "seconds": round(time.time() - t0, 1),
        "thresholds": {"supported": qc.SUPPORTED, "unsupported": qc.UNSUPPORTED},
        "agreement": round(sum(r["agree"] for r in results) / len(results), 3),
        "by_kind": by, "results": results,
    }
    Path(a.out).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("agreement", "by_kind", "seconds", "pages_ocr")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
