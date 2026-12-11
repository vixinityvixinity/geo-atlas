"""Re-check the held table, figure and short-line records against the page scans. Staging only.

  python table_review.py dry-run          # plan and cost estimate, no API, no key
  python table_review.py control          # paid pilot: known-good and deliberately altered records, Haiku
  python table_review.py run [--calls N] [--cap USD]   # paid, resumable; Haiku all pages, then Sonnet doubts
  python table_review.py apply            # no model calls: writes recheck/decisions.json from saved replies

Non-content pages are rejected by the api_review.py script filter. Haiku checks every other record against
its scan; whatever it does not pass or reject goes to Sonnet. Replies are in recheck/review/, named by the
records they answer, so a paid reply is never requested twice. The staged records are never changed.
No IDs, no Core writes, nothing verified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter

import api_review as api
import scan_check
from extract_local import extract, qc

RECHECK = api.st.OUT / "recheck"
WORK = RECHECK / "review"
LABEL = "table-recheck"
PAGES = {api.HAIKU: 5, api.SONNET: 8}
MARGIN = {api.HAIKU: 0.03, api.SONNET: 0.12}  # more than one call can cost
MAX_TOKENS = {api.HAIKU: 8000, api.SONNET: 10000}

FORMAT = """Each image is preceded by its page id. Under it are records "*n|type|gloss|English term / Thai term".
A small local model wrote these records from table, figure, map, list and heading text. It is often wrong:
invented values, a value taken from the wrong row or column, swapped units, a misread name, a definition it
wrote itself for a bare heading or list entry, and items that are not geography (contents, index, headers,
quiz keys, credits).

Read the scan itself, never your own knowledge. For a table, find the row and the column header of every value.
Check every number, year, unit, name and relation the gloss states, and that the page really says it.
Thai years may be Buddhist Era (B.E. = C.E. + 543); an exact conversion matches. Do not correct the textbook.

Output exactly one line for every record, no other text:
OK|n                          everything in the gloss and terms is on the page and correct
F|n|g=new gloss|ev=what the scan shows          wrong but repairable from the page; add |en=term or |th=term
                                                only when a term must change
R|n|reason                    not geography content, or the gloss is invented and the page cannot repair it
U|n|why                       cannot decide from the scan
E|records                     always the last line

Write glosses and reasons in plain English; ev and reasons under 20 words. Never use | inside a value.
A corrected gloss states only what the page says.
"""
SYSTEM = {
    api.HAIKU: "You check textbook records against scanned Thai textbook pages.\n\n" + FORMAT
               + "Answer OK only when you found every stated value on the scan. When in doubt answer U.\n",
    api.SONNET: "You settle doubtful textbook records against scanned Thai textbook pages. A first checker's "
                "note follows each record after 'note:'. It may be wrong; judge from the scan yourself.\n\n"
                + FORMAT,
}


def records():
    items = extract.load(RECHECK / "inventory.json")
    kept, filtered = api.split_items(items)
    return items, kept, filtered


def batches(items, size):
    pages = {}
    for item in items:
        pages.setdefault(item["page_id"], []).append(item)
    rows = sorted(pages.items())
    return [rows[i:i + size] for i in range(0, len(rows), size)]


def line(n, item, note=None):
    terms = " / ".join(t for t in (item["terms"].get("en"), item["terms"].get("th")) if t)
    text = f"*{n}|{item['item_type']}|{item['gloss_en']}|{terms}".replace("\n", " ")
    return text + (f"\n  note: {note}" if note else "")


def numbering(batch):
    return list(enumerate((i for _, rows in batch for i in rows), 1))


def reply_path(model, batch, folder):
    key = "\n".join(f"{i['id']}\t{i['gloss_en']}" for _, i in numbering(batch))
    return folder / f"{model.split('-')[1]}-{hashlib.sha1(key.encode('utf-8')).hexdigest()[:10]}.out.txt"


def content(model, batch, notes):
    number = {i["id"]: n for n, i in numbering(batch)}
    out = []
    for page, rows in batch:
        image = api.image_block(page) if model == api.HAIKU else scan_check.image(page)
        out += [{"type": "text", "text": f"=== {page}"}, image,
                {"type": "text", "text": "\n".join(line(number[i["id"]], i, notes.get(i["id"])) for i in rows)}]
    return out


def parse(text, count):
    """{record number: verdict}. A missing, repeated or malformed record is left out, never guessed."""
    out, twice = {}, set()
    for row in (x.strip() for x in text.splitlines()):
        parts = row.split("|")
        if len(parts) < 2 or parts[0] not in ("OK", "F", "R", "U") or not parts[1].strip().isdigit():
            continue
        code, n, rest = parts[0], int(parts[1]), [p.strip() for p in parts[2:]]
        if not 1 <= n <= count:
            continue
        verdict = {"code": code}
        if code == "F":
            fields = dict(p.split("=", 1) for p in rest if p.split("=", 1)[0] in ("g", "en", "th", "ev") and "=" in p)
            if not fields.get("ev") or not set(fields) - {"ev"}:
                continue
            verdict.update(fields)
        elif code != "OK":
            verdict["why"] = " ".join(rest)
        if n in out and out[n] != verdict:
            twice.add(n)
        out[n] = verdict
    return {n: v for n, v in out.items() if n not in twice}


def replies(model, items, folder):
    """{record id: verdict} from every saved reply of this model."""
    found = {}
    for batch in batches(items, PAGES[model]):
        path = reply_path(model, batch, folder)
        if path.exists():
            rows = numbering(batch)
            verdicts = parse(path.read_text(encoding="utf-8"), len(rows))
            found.update({i["id"]: verdicts.get(n, {"code": "U", "why": "no usable verdict line"}) for n, i in rows})
    return found


def doubts(kept, first):
    """Records for Sonnet, with the first checker's note."""
    notes = {}
    for item in kept:
        v = first.get(item["id"])
        if v and v["code"] in ("F", "U"):
            notes[item["id"]] = v.get("why") or f"{v.get('ev')}; proposed: {v.get('g', 'term change')}"
    return [i for i in kept if i["id"] in notes], notes


def spent():
    path = api.st.OUT / "api-review" / "usage.jsonl"
    if not path.exists():
        return 0.0
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return sum(r["usd"] for r in rows if r["call"].startswith(LABEL))


def ask(client, model, items, notes, folder, cap, calls=None):
    """Send every batch without a saved reply. Returns (calls made, True if none is left)."""
    made = 0
    for k, batch in enumerate(batches(items, PAGES[model]), 1):
        target = reply_path(model, batch, folder)
        if target.exists():
            continue
        if calls is not None and made >= calls:
            return made, False
        if spent() + MARGIN[model] > cap:
            raise SystemExit(f"stopped: ${spent():.3f} spent, the next call could pass the ${cap:.2f} cap")
        extra = {"output_config": {"effort": "low"}} if model == api.SONNET else {}
        api.call(client, model, SYSTEM[model], content(model, batch, notes), target,
                 f"{LABEL} {folder.name} {model.split('-')[1]} {k:03d}", MAX_TOKENS[model], **extra)
        made += 1
    return made, True


def client():
    import anthropic
    return anthropic.Anthropic(max_retries=0)  # a rate limit stops the run; saved replies are kept


def run(calls, cap):
    _, kept, _ = records()
    api_client = client()
    made, finished = ask(api_client, api.HAIKU, kept, {}, WORK, cap, calls)
    if finished:
        again, notes = doubts(kept, replies(api.HAIKU, kept, WORK))
        print(f"Haiku done; {len(again)} records on {len({i['page_id'] for i in again})} pages go to Sonnet")
        ask(api_client, api.SONNET, again, notes, WORK, cap, None if calls is None else calls - made)
    print(f"${spent():.3f} spent in total")
    apply()


def decide(item, filtered, first, second):
    if item["id"] in filtered:
        return {"action": "reject", "by": "rule", "reason": "non-content page: " + filtered[item["id"]]}
    v, by = first.get(item["id"]), "haiku"
    if v and v["code"] in ("F", "U"):
        v, by = second.get(item["id"]), "sonnet"
    if not v:
        return {"action": "unresolved", "by": None, "reason": "not checked yet"}
    if v["code"] == "OK":
        return {"action": "accept", "by": by}
    if v["code"] == "R":
        return {"action": "reject", "by": by, "reason": v["why"]}
    if v["code"] == "U":
        return {"action": "unresolved", "by": by, "reason": v["why"]}
    out = {"action": "fix", "by": by, "evidence": v["ev"]}
    for short, name in (("g", "gloss_en"), ("en", "term_en"), ("th", "term_th")):
        if short in v:
            out[name] = v[short]
    return out


def apply():
    items, kept, filtered = records()
    first = replies(api.HAIKU, kept, WORK)
    again, _ = doubts(kept, first)
    second = replies(api.SONNET, again, WORK)
    out = {}
    for item in items:
        d = decide(item, filtered, first, second)
        d.update(page_id=item["page_id"], has_number=bool(qc.numbers(item["gloss_en"])))
        if "source_record_only" in item["staging"]["flags"]:
            d["source_record_only"] = True
        out[item["id"]] = d
    summary = {"records": len(out), "actions": dict(sorted(Counter(d["action"] for d in out.values()).items())),
               "by": dict(sorted(Counter(f"{d['by']}/{d['action']}" for d in out.values()).items())),
               "numbered": dict(sorted(Counter(d["action"] for d in out.values() if d["has_number"]).items())),
               "usd": round(spent(), 4)}
    extract.write(RECHECK / "decisions.json", out)
    extract.write(RECHECK / "decisions-summary.json", summary)
    print(summary)


# ---- control --------------------------------------------------------------------------------------------
# Spot-verdict "ok" records whose number or wording is altered, to see whether Haiku notices.
def alter(gloss):
    numbers = qc.numbers(gloss)
    if not numbers:
        return None
    old = numbers[-1]
    digit = str((int(old[-1]) + 3) % 10)
    return gloss[::-1].replace(old[::-1], (old[:-1] + digit)[::-1], 1)[::-1]


def control_set(kept):
    verdicts = extract.load(api.st.ex.RUNS / "night-01" / "review" / "spot-verdicts.json")
    good = [i for i in kept if verdicts.get(i["id"], [""])[0] == "ok"]
    numbered = [i for i in kept if len(qc.numbers(i["gloss_en"])) >= 2 and i["id"] not in verdicts]
    chosen = numbered[:: max(1, len(numbered) // 6)][:6]
    planted = [dict(i, gloss_en=alter(i["gloss_en"]), planted=True) for i in chosen]
    return sorted(good[:6] + planted, key=lambda i: (i["page_id"], i["id"]))


def control(cap):
    _, kept, _ = records()
    items = control_set(kept)
    folder = WORK / "control"
    ask(client(), api.HAIKU, items, {}, folder, cap)
    found = replies(api.HAIKU, items, folder)
    rows = [{"id": i["id"], "planted": bool(i.get("planted")), "gloss": i["gloss_en"], **found[i["id"]]}
            for i in items]
    extract.write(folder / "result.json", rows)
    for row in rows:
        print(json.dumps(row, ensure_ascii=False))
    planted = [r for r in rows if r["planted"]]
    good = [r for r in rows if not r["planted"]]
    print(f"altered records not passed: {sum(r['code'] != 'OK' for r in planted)} of {len(planted)}; "
          f"known-good records passed: {sum(r['code'] == 'OK' for r in good)} of {len(good)}")
    dry_run()


def dry_run():
    _, kept, filtered = records()
    plan = batches(kept, PAGES[api.HAIKU])
    pages = len({i["page_id"] for i in kept})
    per_page, source = 3000, "guess"
    path = api.st.OUT / "api-review" / "usage.jsonl"
    seen = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if LABEL + " control" in x]
    if seen:
        control_pages = len({i["page_id"] for i in control_set(kept)})
        per_page = sum(r["input"] + r["cache_write"] + r["cache_read"] for r in seen) / control_pages
        source = "measured in the control"
    zero = {"cache_write": 0, "cache_read": 0}
    haiku = api.cost(api.HAIKU, {"input": per_page * pages, "output": 50 * len(kept), **zero})
    print(f"{len(kept)} records on {pages} pages ({len(filtered)} rejected by rule); {len(plan)} Haiku calls; "
          f"{per_page:.0f} input tokens a page ({source}); Haiku about ${haiku:.2f}")
    for share in (0.2, 0.35, 0.5):
        count = int(len(kept) * share)
        sonnet = api.cost(api.SONNET, {"input": 2300 * min(pages, count // 2), "output": 110 * count, **zero})
        print(f"  if {share:.0%} go to Sonnet: about ${haiku + sonnet:.2f} in total")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("dry-run", "control", "run", "apply"))
    parser.add_argument("--calls", type=int)
    parser.add_argument("--cap", type=float, default=1.0)
    args = parser.parse_args(argv)
    if args.command == "dry-run":
        dry_run()
    elif args.command == "control":
        control(args.cap)
    elif args.command == "run":
        run(args.calls, args.cap)
    else:
        apply()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
