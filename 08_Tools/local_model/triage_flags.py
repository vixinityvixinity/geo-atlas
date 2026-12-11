"""Deterministic triage of an extraction run's flags.json. No model calls except `--ocr`.

Writes <run>/review/triage.json: one disposition per flagged item. The run's inventory is not changed
and nothing is marked verified: a disposition says what a later reviewer still has to do.

  python triage_flags.py --run night-01 [--ocr]
`--ocr` re-reads the pages of second_ocr_disagrees items as two half pages (local OCR, heat guarded).
Human or Claude decisions go in <run>/review/decisions.json ({item_id: {action, note, ...}}) and win.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from difflib import SequenceMatcher

import extract_local as ex
from extract_local import extract, qc, squash

AUDIT_ACTION = {"quarantined": "hold", "audit_finding_awaiting_mapping": "hold",
                "has_reviewed_correction": "source_record_only", "pending_editorial": "audit_supported"}
THAI_WORDS = {2: "สอง", 3: "สาม", 4: "สี่", 5: "ห้า", 6: "หก", 7: "เจ็ด", 8: "แปด", 9: "เก้า", 10: "สิบ"}
SCALE_WORDS = ("พัน", "หมื่น", "แสน", "ล้าน")


def plain(n):
    return n.replace(",", "")


def number_status(n, cited, page, source):
    """Why a number in the gloss is not literally in the cited lines. None = unexplained."""
    value = float(plain(n))
    have = [float(plain(x)) for x in cited]
    if value + 543 in have or value - 543 in have:
        return "buddhist_era"
    # a C.E. year next to a cited B.E. year that does not convert to it is a likely conversion error
    if re.fullmatch(r"(19|20)\d\d", n) and any(2400 <= x <= 2700 for x in have):
        return None
    if any(w in source for w in SCALE_WORDS) and any(
            x and any(abs(value / x - 10 ** k) < 1e-9 or abs(x / value - 10 ** k) < 1e-9 for k in range(2, 7))
            for x in have if value):
        return "thai_scale_word"
    if re.search(rf"(?<![\d.]){re.escape(n)}\.\d", source):
        return "section_number"
    if value in THAI_WORDS and THAI_WORDS[value] in source:
        return "thai_number_word"
    # a lone digit occurs on almost any page, so only longer numbers count as found elsewhere
    if len(plain(n)) > 1 and plain(n) in page:
        return "elsewhere_on_page"
    return None


def find_term(term, lines):
    """Line numbers of a Thai term elsewhere on the page: exact (also across a line break), else near match."""
    joined = [(x["n"], squash(x["text"])) for x in lines]
    for i, (n, text) in enumerate(joined):
        if term in text:
            return [n], 1.0
        if i + 1 < len(joined) and term in text + joined[i + 1][1]:
            return [n, joined[i + 1][0]], 1.0
    if len(term) < 8:
        return [], 0.0
    best = (0.0, 0)
    for n, text in joined:
        m = SequenceMatcher(None, term, text, autojunk=False)
        score = sum(b.size for b in m.get_matching_blocks() if b.size >= 3) / len(term)
        best = max(best, (score, n))
    return ([best[1]], round(best[0], 2)) if best[0] >= 0.9 else ([], round(best[0], 2))


REF_LINE = re.compile(r"\[(online|ออนไลน์)\]|available (from|at)|เข้าถึง(ได้)?จาก|retrieved (on|from|\d)", re.I)
REF_ITEM = re.compile(REF_LINE.pattern + r"|https?://|www\.|\b(1[89]|20|24|25)\d\d[a-z]?\.\s|\((19|20)\d\d\)\.|"
                      r"\bn\.d\.|\bpp?\.\s?\d|\bVol\.|University Press|สำนักพิมพ์|โรงพิมพ์|พิมพ์ครั้งที่", re.I)


def page_kind(lines):
    """'contents', 'references' or None, from the page transcript."""
    text = [x["text"].strip() for x in lines]
    if any(t.lstrip("# ").startswith("สารบัญ") for t in text[:4]):
        return "contents"
    heading = any(re.match(r"#*\s*(เอกสารและสิ่งอ้างอิง|บรรณานุกรม|เอกสารอ้างอิง)\s*$", t) for t in text)
    return "references" if heading or sum(bool(REF_LINE.search(t)) for t in text) >= 4 else None


def exclusions(run):
    """Every contents or reference-list record, flagged or not. Mixed pages: what looks like text is only listed."""
    out = ex.RUNS / run
    kinds, excluded, check = {}, {}, []
    for item in extract.load(out / "inventory.json"):
        page = item["page_id"]
        if page not in kinds:
            kinds[page] = page_kind(extract.load(out / "transcripts" / f"{page}.json")["lines"])
        if kinds[page] == "contents" or kinds[page] == "references" and REF_ITEM.search(item["source_text"]):
            excluded[item["id"]] = kinds[page]
        elif kinds[page]:
            check.append(item["id"])
    extract.write(out / "review" / "excluded.json", {"run": run, "excluded": excluded, "unsure_on_those_pages": check})
    return len(excluded), len(check)


def half_page_agreement(page_id, source):
    vol, number = qc.parse_page(page_id)
    halves = []
    for part in "ab":
        ex.wait_cool()
        halves.append(qc.ocr_page(vol, number, part=part))
    return round(ex.span_overlap(source, squash("\n".join(halves))) / max(len(source), 1), 2)


def triage(run, ocr=False):
    out = ex.RUNS / run
    inventory = {i["id"]: i for i in extract.load(out / "inventory.json")}
    previous = {}
    if (out / "review" / "triage.json").exists():
        previous = {r["id"]: r for r in extract.load(out / "review" / "triage.json")["items"]}
    decided = extract.load(out / "review" / "decisions.json") if (out / "review" / "decisions.json").exists() else {}
    pages, rows = {}, []
    if ocr:
        ex.ensure_ollama()
    for flag in extract.load(out / "flags.json"):
        item = inventory[flag["id"]]
        page_id = item["page_id"]
        if page_id not in pages:
            lines = extract.load(out / "transcripts" / f"{page_id}.json")["lines"]
            pages[page_id] = (lines, {plain(n) for x in lines for n in qc.numbers(x["text"])})
        lines, page_numbers = pages[page_id]
        row = {"id": item["id"], "why": flag["why"], "checks": [], "open": []}
        for why in flag["why"]:
            kind, _, detail = why.partition(":")
            if kind in AUDIT_ACTION:
                row["audit_action"] = AUDIT_ACTION[kind]
                row["claims"] = [a["claim_id"] for a in item["audit"]]
            elif kind == "gloss_number_not_in_source":
                cited = qc.numbers(item["source_text"])
                for n in qc.numbers(item["gloss_en"]):
                    if plain(n) in {plain(x) for x in cited}:
                        continue
                    status = number_status(n, cited, page_numbers, item["source_text"])
                    row["checks"].append(f"{n}:{status}") if status else row["open"].append(f"number:{n}")
            elif kind == "thai_term_not_in_cited_lines":
                found, score = find_term(squash(item["terms"]["th"]), lines)
                if found:
                    row["checks"].append(f"thai_term_on_lines:{','.join(map(str, found))}:{score}")
                else:
                    row["drop_thai_term"] = item["terms"]["th"]
            elif kind == "second_ocr_disagrees":
                old = previous.get(item["id"], {}).get("half_page_agreement")
                agreement = half_page_agreement(page_id, squash(item["source_text"])) if ocr else old
                row["half_page_agreement"] = agreement
                if agreement is None or agreement < 0.8:
                    row["open"].append("ocr_text")
                else:
                    row["checks"].append(f"half_page_reread:{agreement}")
        if item["id"] in decided:
            row["decision"], row["open"] = decided[item["id"]], []
        rows.append(row)
    counts = Counter()
    for row in rows:
        counts["flagged"] += 1
        counts["open" if row["open"] else "decided" if "decision" in row else "resolved_by_script"] += 1
        counts.update("open_" + o.split(":")[0] for o in row["open"])
        counts.update("number_" + c.split(":")[1] for c in row["checks"] if c.split(":")[1] in
                      ("buddhist_era", "thai_scale_word", "elsewhere_on_page", "section_number", "thai_number_word"))
        counts["thai_term_found_on_page"] += any(c.startswith("thai_term_on") for c in row["checks"])
        counts["thai_term_dropped"] += "drop_thai_term" in row
        if "audit_action" in row:
            counts["audit_" + row["audit_action"]] += 1
    extract.write(out / "review" / "triage.json", {"run": run, "counts": dict(counts), "items": rows})
    return counts, rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--ocr", action="store_true")
    a = ap.parse_args()
    print(json.dumps(triage(a.run, a.ocr)[0], indent=1))
    print("excluded as contents or references: %d, unsure on those pages: %d" % exclusions(a.run))
