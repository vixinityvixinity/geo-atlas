"""Resolve the night-01 claims that were held or flagged, then ingest the ones that pass.

  python resolve_held.py resolve <claims dir> [--cap 1.65]  # paid Sonnet calls with page images, resumable
  python resolve_held.py gate <claims dir> [--cap 2.0]      # paid: Haiku number check, strict Sonnet review
  python resolve_held.py ingest <claims dir>                # no model calls

Order: held by the science review, quote differs, minor slips, partly supported, concept not named, rest.
`resolve` corrects the quotation from the scan and restates, or marks the claim source-only or rejected. A revised
record enters Core only if it also passes the same strict review the first ingestion used. Both are Claude reviews,
not independent. Quotes and model replies stay on the workspace. Caps are totals for this run's calls.
"""
import argparse
import difflib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import api_review as api
import build_candidate as bc
import ingest_night01 as ing
import scan_check as sc

LABEL = "resolve"
MARGIN = 0.15
NOTE = "Claude model review of a revised record, not independent; the quotation is held on the workspace."
THAI_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")

SYSTEM = """You repair draft records from Thai geography textbooks before they may enter a knowledge base.
Each image is preceded by its page id. Then each record gives: ancestors (top down), English name, Thai name, type,
the draft statement, why it was held or flagged, and the OCR quote.

Judge the quote from the scan and the science from established geography and earth science, not from the textbook.
Answer one JSON object per line, one per record, nothing else:
{"n":1,"v":"admit","q":"=","s":"...","en":"...","th":"...","type":"...","up":0}

v   admit        a real geographic concept, and a correct statement about it can be made from the printed passage
    source_only  the printed passage is scientifically wrong or outdated, so no correct statement follows from it
    reject       not a concept (exercise, example, heading, list item), passage absent or unreadable, the passage
                 never defines or describes this concept, or it only names it
q   "=" if the OCR quote is exactly as printed; otherwise the passage copied exactly from the scan. Extend it to
    take in the printed name of the concept if needed. Copy only, never translate, correct or complete the print.
s   one English sentence saying only what the quote says about the concept and what is scientifically right. Drop
    wrong, loose or unsupported parts. Never add facts. No "The textbook presents" prefix.
en, th  the standard name of the concept (th: Thai academic term)
type    one of TYPES
up  0 if the concept is a kind or part of its last ancestor; otherwise how many nearest ancestors to drop until true.
For source_only and reject give only n, v and "why" (at most 15 words)."""

NUMBERS = """For each item decide whether every number in the statement is given by the Thai quote (same value and
unit meaning; Thai numerals and number words count). Output one line per item: n|YES or n|NO. Nothing else."""


def paths(folder):
    work = folder / "resolve"
    work.mkdir(parents=True, exist_ok=True)
    return work


def spent():
    path = api.st.OUT / "api-review" / "usage.jsonl"
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return sum(r["usd"] for r in rows if r["call"].startswith(LABEL))


def tier(entry, held):
    scan = entry.get("scan_check") or {}
    if entry["provisional_ref"] in held:
        return 0, "held by review: {check}: {reason}".format(**held[entry["provisional_ref"]])
    why = "; ".join(entry["flags"]) or "not clean"
    if scan.get("match") == "differs":
        return 1, why
    if scan.get("match") == "minor":
        return 2, why
    if scan.get("support") == "partly":
        return 3, why
    if "record_does_not_name_concept" in entry["flags"]:
        return 4, why
    return 5, why


def targets(work):
    """Fixed on the first call, so that batches stay the same after ingestion changes the records."""
    path = work / "targets.json"
    if not path.exists():
        record = bc.load(bc.OUT / "ingestion-record.json")
        done = {x["source_claim"] for x in record["ids"]}
        rows = [(tier(e, record["held"]), e) for e in bc.load(bc.OUT / "claims-manifest.json")["claims"]
                if e["claim_id"] not in done]
        bc.dump(path, [{"claim_id": e["claim_id"], "tier": t, "why": why} for (t, why), e in rows])
    return bc.load(path)


def plan(work, claims):
    """(n, target) in tier then page order, packed into calls of at most ten page images and 20 records."""
    rows = sorted(targets(work), key=lambda t: (t["tier"], sc.pages_of(claims[t["claim_id"]]), t["claim_id"]))
    out, pages, group = [], [], []
    for n, row in enumerate(rows, 1):
        mine = sc.pages_of(claims[row["claim_id"]])
        new = [p for p in mine if p not in pages]
        if group and (len(pages) + len(new) > 10 or len(group) == 20):
            out.append((pages, group))
            pages, group, new = [], [], mine
        pages += new
        group.append((n, row))
    return out + ([(pages, group)] if group else [])


def body(statement):
    return re.sub(r"^The textbook presents .*?\): |^The textbook presents [^:]*: ", "", statement)


def content(cand, claims, entries, pages, group):
    out = []
    for page in pages:
        out += [{"type": "text", "text": f"=== {page}"}, sc.image(page)]
    text = []
    for n, row in group:
        claim, ref = claims[row["claim_id"]], entries[row["claim_id"]]["provisional_ref"]
        c = cand.concepts[ref]
        path = " > ".join(cand.label[r] for r in reversed(cand.ancestors(ref)))
        text.append(f"n={n} pages={','.join(sc.pages_of(claim))}\nancestors: {path}\n"
                    f"name: {c['label']['en']} | {c['label']['th'] or '?'} | {c['type']}\n"
                    f"statement: {body(claim['statement'])}\nflagged: {row['why']}\nquote: {claim['quote']}")
    return out + [{"type": "text", "text": "\n\n".join(text)}]


def parse(text, wanted):
    out = {}
    for line in text.splitlines():
        try:
            row = json.loads(line.strip().rstrip(","))
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("n") in wanted and row.get("v") in ("admit", "source_only", "reject"):
            out.setdefault(row["n"], row)
    return out


def load_all(folder):
    claims = {c["id"]: c for c in bc.load(folder / "claims.json")}
    entries = {e["claim_id"]: e for e in bc.load(bc.OUT / "claims-manifest.json")["claims"]}
    return claims, entries


def client():
    import anthropic
    return anthropic.Anthropic()


def types():
    return bc.load(bc.CORE / "data" / "vocabulary.json")["node_types"]


def resolve(folder, cap, limit):
    work, cand = paths(folder), ing.Candidate()
    claims, entries = load_all(folder)
    api_client, made = client(), 0
    batches = plan(work, claims)
    for k, (pages, group) in enumerate(batches, 1):
        target = work / f"batch-{k:02d}.out.txt"
        if target.exists():
            continue
        if made == limit:
            break
        if spent() + MARGIN > cap:
            print(f"stopped before batch {k}: ${spent():.2f} spent, cap ${cap:.2f}")
            break
        api.call(api_client, api.SONNET, SYSTEM.replace("TYPES", ", ".join(types())),
                 content(cand, claims, entries, pages, group), target, f"{LABEL} {k:02d}", 16000,
                 output_config={"effort": "low"})
        made += 1
    print(f"{len(list(work.glob('batch-*.out.txt')))} of {len(batches)} batches, ${spent():.2f} spent")


def numbers(text):
    return {x.replace(",", "") for x in re.findall(r"\d+(?:[,.]\d+)*", text.translate(THAI_DIGITS))}


def kept(old, new):
    """Share of `old` found in `new` (guards against a quote from somewhere else)."""
    squash = lambda s: re.sub(r"\s+", "", s)
    a, b = squash(old), squash(new)
    blocks = difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()
    return sum(x.size for x in blocks) / max(len(a), 1)


def revised(folder):
    """Return (candidate with fixes, entries, claims, outcome by claim id) from the saved resolve replies."""
    work, cand = paths(folder), ing.Candidate()
    claims, entries = load_all(folder)
    allowed, outcome, new_entries, new_claims = set(types()), {}, [], {}
    for k, (_, group) in enumerate(plan(work, claims), 1):
        reply = work / f"batch-{k:02d}.out.txt"
        found = parse(reply.read_text(encoding="utf-8"), {n for n, _ in group}) if reply.exists() else {}
        for n, row in group:
            cid, got = row["claim_id"], found.get(n)
            ref = entries[cid]["provisional_ref"]
            if not got:
                outcome[cid] = {"result": "unchecked"}
            elif got["v"] != "admit":
                outcome[cid] = {"result": got["v"], "reason": str(got.get("why", ""))}
            else:
                old = claims[cid]
                quote = old["quote"] if got.get("q") in (None, "", "=") else got["q"]
                statement = str(got.get("s", "")).strip()
                chain, up = cand.ancestors(ref), got.get("up", 0)
                if not statement or got.get("type") not in allowed or not got.get("en") or not got.get("th"):
                    outcome[cid] = {"result": "hold", "reason": "incomplete answer"}
                elif max(kept(old["quote"], quote), kept(quote, old["quote"])) < 0.6:  # a trim is fine
                    outcome[cid] = {"result": "hold", "reason": "corrected quote too far from the OCR quote"}
                elif not isinstance(up, int) or not 0 <= up < len(chain):
                    outcome[cid] = {"result": "hold", "reason": "no valid place"}
                else:
                    c = cand.concepts[ref]
                    c["label"] = {"en": got["en"], "th": got["th"]}
                    c["type"] = got["type"]
                    cand.label[ref] = got["en"]
                    if up:
                        cand.parent[ref] = chain[up]
                    claim = dict(old, quote=quote,
                                 statement=f"The textbook presents {got['en']} ({got['th']}): {statement}")
                    new_claims[cid] = claim
                    new_entries.append(dict(entries[cid], claim_sha256=sc.digest(sc.encode(claim)),
                                            quote_sha256=sc.digest(quote.encode("utf-8"))))
                    outcome[cid] = {"result": "revised", "quote_corrected": quote != old["quote"]}
    return cand, new_entries, new_claims, outcome


def gate_rows(entries):
    rows = list(enumerate(entries, 1))
    return [rows[i:i + ing.BATCH] for i in range(0, len(rows), ing.BATCH)]


def unmatched_numbers(entries, claims):
    return [(n, e) for n, e in enumerate(entries, 1)
            if numbers(body(claims[e["claim_id"]]["statement"])) - numbers(claims[e["claim_id"]]["quote"])]


def gate(folder, cap):
    work = paths(folder)
    cand, entries, claims, _ = revised(folder)
    api_client = client()
    odd = unmatched_numbers(entries, claims)
    if odd and not (work / "numbers.out.txt").exists():
        text = "\n\n".join(f"{n}|{body(claims[e['claim_id']]['statement'])}\n{claims[e['claim_id']]['quote']}"
                           for n, e in odd)
        api.call(api_client, api.HAIKU, NUMBERS, text, work / "numbers.out.txt", f"{LABEL} numbers", 4000)
    for k, rows in enumerate(gate_rows(entries), 1):
        target = work / f"gate-{k:02d}.out.txt"
        if target.exists():
            continue
        if spent() + 0.08 > cap:
            print(f"stopped before gate batch {k}: ${spent():.2f} spent")
            break
        api.call(api_client, api.SONNET, ing.SYSTEM.replace("TYPES", ", ".join(types())),
                 ing.prompt(cand, claims, rows), target, f"{LABEL} gate {k:02d}", 16000,
                 output_config={"effort": "medium"})
    print(f"{len(entries)} revised, {len(odd)} number checks, ${spent():.2f} spent")


def final(folder):
    """Entries and gate verdicts, plus the outcome of every target."""
    work = paths(folder)
    cand, entries, claims, outcome = revised(folder)
    results = {}
    for k, rows in enumerate(gate_rows(entries), 1):
        reply = work / f"gate-{k:02d}.out.txt"
        found = ing.parse(reply.read_text(encoding="utf-8"), {n for n, _ in rows}) if reply.exists() else {}
        for n, entry in rows:
            results[entry["claim_id"]] = found.get(n, {"result": "unchecked"})
    reply = work / "numbers.out.txt"
    yes = set(re.findall(r"^(\d+)\|YES", reply.read_text(encoding="utf-8"), re.M)) if reply.exists() else set()
    for n, entry in unmatched_numbers(entries, claims):
        if str(n) not in yes:
            results[entry["claim_id"]] = {"result": "hold", "check": "number", "reason": "number not in quote"}
    return cand, entries, claims, results, outcome


def reparent(core, cand):
    """Move ingested concepts under a nearer ancestor that is now in Core. Returns the moves."""
    ids = {c["provisional_id"]: c["id"] for c in core["concepts"] if c.get("provisional_id")}
    refs = {v: k for k, v in ids.items()}
    in_core = {c["id"] for c in core["concepts"]}
    moves = []
    grouped = {m for h in core.get("headings", []) for m in h["members"]}  # a heading holds its members in place
    for row in core["navigation"]:
        ref = refs.get(row["child"])
        if ref is None or row.get("origin") != "ingestion" or row["child"] in grouped:
            continue
        parent = next((ids.get(r, r) for r in cand.ancestors(ref) if r in ids or r in in_core), row["parent"])
        if parent != row["parent"]:
            moves.append({"child": row["child"], "from": row["parent"], "to": parent})
            row["parent"] = parent
    return moves


def ingest(folder):
    sys.path.insert(0, str(bc.CORE))
    from validate import validate
    data = bc.CORE / "data"
    files = ing.load(data / "manifest.json")["files"]
    core = {k: ing.load(data / v) for k, v in files.items()}
    cand, entries, claims, results, outcome = final(folder)
    record = bc.OUT / "resolution-record.json"
    before = bc.load(record) if record.exists() else {"ids": [], "reparented": [], "outcomes": {}}
    settled = {c: r for c, r in before["outcomes"].items() if r["result"] != "unchecked"}  # earlier verdicts stand
    entries = [e for e in entries if e["claim_id"] not in settled]
    new, mapping, held = ing.build(core, cand, entries, claims, results, ing.first_free(core))
    if not mapping:
        print("nothing to add", validate(new))
        return
    added = {m["claim"] for m in mapping}
    for claim in new["claims"]:
        if claim["id"] in added:
            claim["qualification"] = NOTE
    moves = reparent(new, cand)
    stats = validate(new)
    for key in ("concepts", "claims", "memberships", "navigation", "spatial_memberships", "coverage"):
        ing.save(data / files[key], new[key])
    got = {m["source_claim"] for m in mapping}
    tiers = {t["claim_id"]: t["tier"] for t in targets(paths(folder))}
    outcome.update(settled)
    for cid, row in outcome.items():
        if row["result"] == "revised":
            gate_result = results[cid]
            row.update({"result": "ingested"} if cid in got else
                       {k: v for k, v in held.get(next(e["provisional_ref"] for e in entries
                                                      if e["claim_id"] == cid), gate_result).items() if k != "th"})
            if row["result"] == "ok":
                row["result"] = "unchecked"
    mapping, moves = before["ids"] + mapping, before["reparented"] + moves
    got = {m["source_claim"] for m in mapping}
    summary = {"targets": len(outcome), "results": dict(Counter(r["result"] for r in outcome.values())),
               "ingested_by_tier": dict(sorted(Counter(tiers[c] for c in got).items())),
               "quotes_corrected_ingested": sum(outcome[c].get("quote_corrected", False) for c in got),
               "ingested": len(mapping), "first": mapping[0]["permanent"], "last": mapping[-1]["permanent"],
               "reparented": len(moves), "usd": round(spent(), 2), "core_after": stats}
    bc.dump(bc.OUT / "resolution-record.json", {
        "schema": 1, "run": "night-01-prose-resolve", "date": "2026-12-11",
        "review": "Claude Sonnet 5.5 resolve and strict review, not independent",
        "tiers": "0 held, 1 quote differs, 2 minor, 3 partly supported, 4 concept not named, 5 other",
        "summary": summary, "ids": mapping, "reparented": moves,
        "outcomes": dict(sorted(outcome.items())),
        "rollback": "remove the listed concept IDs, their claims and their rows; restore the reparented parents"})
    print(json.dumps(summary, ensure_ascii=False))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("resolve", "gate", "ingest"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--cap", type=float, default=1.65)
    parser.add_argument("--calls", type=int, default=-1)
    args = parser.parse_args(argv)
    if args.command == "resolve":
        resolve(args.folder, args.cap, args.calls)
    elif args.command == "gate":
        gate(args.folder, args.cap)
    else:
        ingest(args.folder)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
