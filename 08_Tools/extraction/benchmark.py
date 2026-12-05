"""Benchmark Paddle, Tesseract and the merged transcript against wording checked on the scans.

Truth sets: Fact Audit register passages marked visually_verified, and the wording Pilot 1 readers
took from the page image. Pages split by hash into a development half (used to tune the merge
constants) and a test half (reported). Measure: edit distance of each passage to the closest
substring of each page reading, after NFC and whitespace removal.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import extract
import transcript

TABLE = str.maketrans({"|": "", "–": "-", "—": "-", "’": "'", "“": '"', "”": '"'})


def key(text):
    return transcript.squash(text).translate(TABLE)


def truth():
    rows = []
    _, claims = extract.audit_index()
    for claim_id, claim in sorted(claims.items()):
        if claim.get("scan_status") == "visually_verified" and claim.get("original_thai"):
            rows.append(("fact_audit_scan_checked", claim["page_id"], claim["original_thai"]))
    inventory = extract.load(extract.TOOLS / "extraction" / "pilot" / "pilot-inventory.json")
    for item in inventory:
        if item["provenance"].get("ocr_text") is not None:
            rows.append(("pilot1_reader_from_scan", item["page_id"], item["source_text"]))
    return rows


def half(page_id):
    return "development" if int(hashlib.sha256(page_id.encode()).hexdigest(), 16) % 2 else "test"


def measure(rows):
    cache, totals = {}, {}
    for source, page_id, passage in rows:
        if page_id not in cache:
            folder = extract.BATCH / page_id
            merged = transcript.merge_page(folder)
            readings = {"paddle": (folder / "paddle.txt").read_text(encoding="utf-8-sig"),
                        "tesseract": (folder / "tesseract.txt").read_text(encoding="utf-8-sig"),
                        "merged": transcript.text(merged)}
            cache[page_id] = {name: (key(value), value) for name, value in readings.items()}
        target = key(passage)
        if len(target) < 12:
            continue
        for group in ((source, half(page_id)), ("all", half(page_id))):
            bucket = totals.setdefault(group, {})
            for name, (squashed, raw) in cache[page_id].items():
                t = bucket.setdefault(name, Counter())
                errors = min(transcript.distance(target, squashed), len(target))
                t["passages"] += 1
                t["characters"] += len(target)
                t["errors"] += errors
                t["near_exact"] += errors <= 0.03 * len(target)
                t["failed"] += errors > 0.2 * len(target)
                digits = Counter(transcript.numbers(passage))
                t["numbers"] += sum(digits.values())
                t["numbers_found"] += sum((digits & Counter(transcript.numbers(raw))).values())
                words = Counter(transcript.latin_words(passage))
                t["latin"] += sum(words.values())
                t["latin_found"] += sum((words & Counter(transcript.latin_words(raw))).values())
                marks = sum(1 for c in target if c in transcript.MARKS)
                t["marks"] += marks
    result = {}
    for group, bucket in sorted(totals.items()):
        result["/".join(group)] = {name: {
            "passages": t["passages"], "cer": round(t["errors"] / t["characters"], 4),
            "near_exact_share": round(t["near_exact"] / t["passages"], 3),
            "failed_share": round(t["failed"] / t["passages"], 3),
            "number_recall": round(t["numbers_found"] / max(t["numbers"], 1), 3),
            "latin_word_recall": round(t["latin_found"] / max(t["latin"], 1), 3)} for name, t in sorted(bucket.items())}
    return {"merge_version": transcript.VERSION, "pages": len(cache), "results": result}


if __name__ == "__main__":
    report = measure(truth())
    if len(sys.argv) > 1:
        extract.write(Path(sys.argv[1]), report)
    for group, engines in report["results"].items():
        print(group)
        for name, values in engines.items():
            print("  ", name.ljust(10), json.dumps(values))
