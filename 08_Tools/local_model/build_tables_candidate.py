"""Map the accepted and fixed table/figure records (PR 50 re-check) onto the Atlas as a candidate. Staging only.

  python build_tables_candidate.py inventory          # final records, numbered ones, held ones; no API
  python build_tables_candidate.py numbers [--cap USD]   # paid: Haiku checks every number against the scan
  python build_tables_candidate.py recheck [--cap USD]   # paid: stricter second Haiku check of the held numbers
  python build_tables_candidate.py match            # deterministic label match against current Core, no API
  python build_tables_candidate.py estimate           # batch sizes and a cost guess, no API
  python build_tables_candidate.py classify [N...]    # paid: one Sonnet call per batch (default all), resumable
  python build_tables_candidate.py assemble           # candidate-delta.json, report.json; no API
  python build_tables_candidate.py claims --out DIR   # draft claims for new concepts (text stays in DIR)

Output in night-01-staged/tables-candidate/. A saved reply is never requested again. Spend is logged in
api-review/usage.jsonl under the label "tables-candidate"; every paid step stops before --cap (default 2.00,
shared by the whole phase). No permanent IDs, no Core writes, nothing admitted. Model review is not independent.

Reuses build_candidate.py: label normalization, matching, the classification prompt, reply parsing and assembly.
Known concepts are the current Core (provisional IDs mapped onto the permanent IDs Core now holds), registry
proposals, and the night-01 candidates the resolution passes held, so no duplicate is created.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import api_review as api
import build_candidate as bc
from extract_local import qc

OUT = bc.STAGED / "tables-candidate"
RECHECK = bc.STAGED / "recheck"
LABEL = "tables-candidate"
CAP = 2.00
PAGES_PER_CALL = 6
MARGIN = {api.HAIKU: 0.05, api.SONNET: 0.35}  # more than one call can cost
BASE_KNOWN = bc.known  # build_candidate's own, before patch() points bc.known at ours

ADDENDUM = f"""
These records come from tables, figures, maps, photos, examples and short lines. Most are not new concepts:
- A photo, map, chart or table caption, a place used as an example, a statistic and any single value in a data
  table are evidence (A) about the concept they illustrate, or S. They are never N.
- A heading that covers many subtopics is one concept (N) with the heading's name; do not create its subtopics
  unless records name them as established concepts.
- A set of laws or rules is folded into the law set's parent; each other named type or process is a concept.
- Reuse a listed concept before creating one, and keep about 4 to 8 children per parent (never above 10).
"""


# ---- known concepts -----------------------------------------------------------------------------------
def merge_known(out, reserved, core):
    """Drop candidate entries that Core now holds under a permanent ID; keep their labels as keys on the Core entry.

    core: list of Core concept dicts (id, provisional_id). Returns {dropped ref: permanent id}.
    """
    present = {c["id"] for c in core}
    alias = {ref: gid for gid, ref in reserved.items() if gid in present and ref != gid}
    alias.update({c["provisional_id"]: c["id"] for c in core if c.get("provisional_id")})
    alias = {a: g for a, g in alias.items() if a in out and g in out and a != g}
    for old, new in alias.items():
        out[new]["keys"] |= out[old]["keys"]
        del out[old]
    for row in out.values():
        while row["parent"] in alias:
            row["parent"] = alias[row["parent"]]
    return alias


def held_candidates():
    """Night-01 candidate concepts whose resolution outcome is 'hold': {ref: concept}."""
    final = {}
    for name in ("resolution-record", "settlement-record"):
        path = bc.STAGED / "candidate" / f"{name}.json"
        if path.exists():
            final.update({k: v.get("result") for k, v in bc.load(path)["outcomes"].items()})
    base = bc.STAGED / "candidate"
    by_claim = {m["claim_id"]: m["provisional_ref"] for m in bc.load(base / "claims-manifest.json")["claims"]}
    refs = {by_claim[k] for k, r in final.items() if r == "hold" and k in by_claim}
    return {c["provisional_id"]: c for c in bc.load(base / "candidate-clean.json")["concepts"]
            if c["provisional_id"] in refs}


def known():
    out, anchors, reserved = BASE_KNOWN()
    core = bc.load(bc.CORE / "data" / "concepts.json")
    merge_known(out, reserved, core)
    held = held_candidates()
    in_core = {c.get("provisional_id") for c in core}
    for ref, c in held.items():
        if ref in out or ref in in_core:
            continue
        found = bc.keys(c["label"]["en"], c["label"].get("th"))
        out[ref] = {"en": c["label"]["en"], "th": c["label"].get("th"), "keys": found, "parent": c.get("parent"),
                    "family": False, "source": "night01_held", "type": c["type"]}
    return out, anchors, reserved


# ---- records ------------------------------------------------------------------------------------------
def final_record(item, decision):
    """The record as the re-check settled it: a fix replaces the gloss and terms."""
    r = dict(item)
    r["terms"] = dict(item.get("terms") or {})
    if decision["action"] == "fix":
        if decision.get("gloss_en"):
            r["gloss_en"] = decision["gloss_en"]
        if decision.get("term_en"):
            r["terms"]["en"] = decision["term_en"]
            r["label"] = decision["term_en"]
        if decision.get("term_th"):
            r["terms"]["th"] = decision["term_th"]
    r["recheck"] = {"action": decision["action"], "by": decision.get("by")}
    return r


def all_final():
    items = {r["id"]: r for r in bc.load(RECHECK / "inventory.json")}
    dec = bc.load(RECHECK / "decisions.json")
    rows = [final_record(items[i], d) for i, d in sorted(dec.items()) if d["action"] in ("accept", "fix")]
    unresolved = {i: d["reason"] for i, d in dec.items() if d["action"] == "unresolved"}
    return rows, unresolved, dec


def numbered(rows):
    return [r for r in rows if qc.numbers(r["gloss_en"])]


def numbers_state():
    path = OUT / "numbers.json"
    return bc.load(path) if path.exists() else {}


def held():
    """{record id: reason} for records that must not become claims."""
    rows, unresolved, _ = all_final()
    out = {i: "recheck unresolved: " + why for i, why in unresolved.items()}
    state = numbers_state()
    path = OUT / "numbers-details.json"
    for k, v in (bc.load(path) if path.exists() else {}).items():
        state.setdefault(k, {}).update(v)
    again = {k: v for k, v in released_state().items() if k in released()}
    for r in numbered(rows):
        v = state.get(r["id"], {"result": "unchecked"})
        if r["id"] in again:  # the stricter second check replaces the first result
            v = again[r["id"]]
        if v["result"] != "match":
            out[r["id"]] = f"number check {v['result']}" + (": " + v["detail"] if v.get("detail") else "")
    return out


def records():
    rows, _, _ = all_final()
    stop = held()
    return sorted((r for r in rows if r["id"] not in stop), key=order)


def released_state():
    """{record id: {result[, detail]}} of the second, stricter number check (numbers-recheck.json plus details)."""
    path = OUT / "numbers-recheck.json"
    out = bc.load(path) if path.exists() else {}
    more = OUT / "numbers-recheck-details.json"
    for k, v in (bc.load(more) if more.exists() else {}).items():
        out.setdefault(k, {}).update(v)
    return out


def released():
    """Records the strict second check confirmed, except those manual.json keeps held: a reviewer looked at the scan
    and the first check had named a concrete discrepancy that the second check did not explain away."""
    path = OUT / "manual.json"
    keep = (bc.load(path) if path.exists() else {}).get("keep_held", {})
    return {k for k, v in released_state().items() if v["result"] == "match" and k not in keep}


def late(r):
    """Records that come last, so that earlier batches and their saved replies keep their numbers: those settled by
    the later scan read (PR 50 follow-up) and those released by the second number check."""
    return scan_read(r) or r["id"] in released()


def scan_read(r):
    return str(r["recheck"].get("by") or "").startswith("claude-scan")


def order(r):
    return (late(r), r["volume_id"], r["pdf_page"], r["id"])


def inventory():
    rows, unresolved, dec = all_final()
    nums = numbered(rows)
    summary = {"accepted": sum(d["action"] == "accept" for d in dec.values()),
               "fixed": sum(d["action"] == "fix" for d in dec.values()), "unresolved": len(unresolved),
               "records": len(rows), "with_numbers": len(nums),
               "number_pages": len({r["page_id"] for r in nums}),
               "types": dict(Counter(r["item_type"] for r in rows))}
    bc.dump(OUT / "inventory-summary.json", summary)
    print(summary)


# ---- numbers (Haiku, scan) ----------------------------------------------------------------------------
NUMBER_SYSTEM = """You check every number in textbook records against scanned Thai textbook pages.

Each image is preceded by its page id. Under it are records "*n|gloss". A small model wrote each gloss from a
table, figure, map or text on that page and has often misread values. For each record find every number, year,
percentage, quantity, unit and row/column or item the number belongs to, and compare it with the scan.
Thai years may be Buddhist Era (B.E. = C.E. + 543); an exact conversion matches.
Read the scan itself. Never fill in a value you cannot read. When in doubt answer U.

Output exactly one line for every record, no other text:
OK|n                          every number, its unit, year and the row or item it belongs to are on the scan
X|n|what the scan shows       a number, unit, year or attribution differs or is not on the page
U|n|why                       the scan cannot be read well enough to decide
E|numbers                     always the last line
"""


def number_batches(rows):
    out = []
    for group in (False, True):
        pages = {}
        for r in sorted((r for r in numbered(rows) if scan_read(r) == group), key=lambda r: (r["page_id"], r["id"])):
            pages.setdefault(r["page_id"], []).append(r)
        items = sorted(pages.items())
        out += [items[i:i + PAGES_PER_CALL] for i in range(0, len(items), PAGES_PER_CALL)]
    return out


def number_index(batch):
    return [(n, r) for n, r in enumerate((r for _, rows in batch for r in rows), 1)]


def number_reply(batch):
    key = "\n".join(f"{r['id']}\t{r['gloss_en']}" for _, r in number_index(batch))
    return OUT / "numbers" / f"haiku-{hashlib.sha1(key.encode('utf-8')).hexdigest()[:10]}.out.txt"


def number_content(batch):
    number = {r["id"]: n for n, r in number_index(batch)}
    out = []
    for page, rows in batch:
        text = "\n".join(f"*{number[r['id']]}|{' '.join(r['gloss_en'].replace('|', ' ').split())}" for r in rows)
        out += [{"type": "text", "text": f"=== {page}"}, api.image_block(page), {"type": "text", "text": text}]
    return out


def spent():
    path = api.st.OUT / "api-review" / "usage.jsonl"
    if not path.exists():
        return 0.0
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return sum(r["usd"] for r in rows if r["call"].startswith(LABEL))


def guard(model, cap):
    if spent() + MARGIN[model] > cap:
        raise SystemExit(f"stopped: ${spent():.3f} spent, the next call could pass the ${cap:.2f} cap; ask the owner")


def parse_numbers(text, wanted):
    """{n: {result, detail}} tolerant of a repeated or out-of-range line; a conflicting repeat stays 'unchecked'."""
    out, bad = {}, set()
    for row in (x.strip() for x in text.splitlines() if x.strip()):
        code, _, rest = row.partition("|")
        number, _, detail = rest.partition("|")
        if code not in ("OK", "X", "U") or not number.strip().isdigit() or int(number) not in wanted:
            continue
        n, result = int(number), {"OK": "match", "X": "mismatch", "U": "unreadable"}[code]
        if n in out and out[n]["result"] != result:
            bad.add(n)
        out.setdefault(n, {"result": result, **({"detail": detail} if detail else {})})
    if not any(x.startswith("E|") for x in text.splitlines()):
        raise ValueError("no E| last line")
    return {n: ({"result": "unchecked", "detail": "conflicting lines"} if n in bad
                else out.get(n, {"result": "unchecked"})) for n in wanted}


def collect_numbers(rows):
    """{record id: {result, detail}} from the saved Haiku replies; a reply that cannot be read leaves 'unchecked'."""
    state = {}
    for batch in number_batches(rows):
        path = number_reply(batch)
        index = number_index(batch)
        for _, r in index:
            state[r["id"]] = {"result": "unchecked"}
        if path.exists():
            try:
                found = parse_numbers(path.read_text(encoding="utf-8"), {n for n, _ in index})
            except ValueError as err:
                for _, r in index:
                    state[r["id"]] = {"result": "unchecked", "detail": "unusable reply: " + str(err)[:60]}
                continue
            for n, r in index:
                state[r["id"]] = found[n]
    return state


def run_numbers(cap):
    import anthropic

    rows, _, _ = all_final()
    client = anthropic.Anthropic(max_retries=0)
    for k, batch in enumerate(number_batches(rows), 1):
        target = number_reply(batch)
        if target.exists():
            continue
        guard(api.HAIKU, cap)
        api.call(client, api.HAIKU, NUMBER_SYSTEM, number_content(batch), target, f"{LABEL} numbers {k:03d}", 6000)
    state = collect_numbers(rows)
    bc.dump(OUT / "numbers.json", {k: {"result": v["result"]} for k, v in state.items()})
    bc.dump(OUT / "numbers-details.json", {k: v for k, v in state.items() if v.get("detail")})  # workspace only
    print(dict(Counter(v["result"] for v in state.values())), f"${spent():.3f} spent in total")


# ---- matching and classification (build_candidate machinery) -----------------------------------------
RECHECK_SYSTEM = """You are the strict second checker of numbers in textbook records. Compare each record with its
scanned Thai textbook page. The record was written by a small model from a table, figure, map or text and an
earlier check doubted it.

For each record list every number, year, percentage, quantity and unit it states, and for each find where it is on
the page: the exact row and column of a table, the exact label of a figure or map, or the sentence of the text.
Confirm that the value, its unit, its year and the item it is attached to are all on the scan. Thai years may be
Buddhist Era (B.E. = C.E. + 543); an exact conversion is a match. A name that is a correct translation or
transliteration of the printed name is a match. Judge only numbers, units, years and what they belong to, not the
wording. Read the scan itself; never fill in a value you cannot read, and when any one value is unclear, wrong,
attached to another row, column or panel, or missing, do not answer OK.

Output exactly one line for every record, no other text:
OK|n                          every value, unit, year and its row, column or item is on the scan
X|n|what the scan shows       something differs, or belongs elsewhere, or is not on the page
U|n|why                       the scan cannot be read well enough to decide
E|numbers                     always the last line
"""
HIGH_DPI = 170


def recheck_targets(rows):
    state = numbers_state()
    return [r for r in numbered(rows) if state.get(r["id"], {}).get("result") != "match"]


def recheck_reply(batch):
    key = "\n".join(f"{r['id']}\t{r['gloss_en']}" for _, r in number_index(batch))
    return OUT / "numbers-recheck" / f"haiku-{hashlib.sha1(key.encode('utf-8')).hexdigest()[:10]}.out.txt"


def recheck_content(batch):
    import base64

    import fitz

    number = {r["id"]: n for n, r in number_index(batch)}
    out = []
    for page, rows in batch:
        vol, n = qc.parse_page(page)
        data = fitz.open(qc.PDF_DIR / qc.PDFS[vol])[n - 1].get_pixmap(dpi=HIGH_DPI).tobytes("png")
        image = {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                             "data": base64.standard_b64encode(data).decode("ascii")}}
        text = "\n".join(f"*{number[r['id']]}|{' '.join(r['gloss_en'].replace('|', ' ').split())}" for r in rows)
        out += [{"type": "text", "text": f"=== {page}"}, image, {"type": "text", "text": text}]
    return out


def run_recheck(cap):
    import anthropic

    rows, _, _ = all_final()
    targets = recheck_targets(rows)
    pages = {}
    for r in sorted(targets, key=lambda r: (r["page_id"], r["id"])):
        pages.setdefault(r["page_id"], []).append(r)
    items = sorted(pages.items())
    batches = [items[i:i + 4] for i in range(0, len(items), 4)]
    client = anthropic.Anthropic(max_retries=0)
    state = {}
    for k, batch in enumerate(batches, 1):
        target = recheck_reply(batch)
        if not target.exists():
            guard(api.HAIKU, cap)
            api.call(client, api.HAIKU, RECHECK_SYSTEM, recheck_content(batch), target,
                     f"{LABEL} recheck {k:02d}", 6000)
        index = number_index(batch)
        try:
            found = parse_numbers(target.read_text(encoding="utf-8"), {n for n, _ in index})
        except ValueError:
            found = {n: {"result": "unchecked", "detail": "unusable reply"} for n, _ in index}
        state.update({r["id"]: found[n] for n, r in index})
    bc.dump(OUT / "numbers-recheck.json", {k: {"result": v["result"]} for k, v in state.items()})
    bc.dump(OUT / "numbers-recheck-details.json", {k: v for k, v in state.items() if v.get("detail")})
    print(dict(Counter(v["result"] for v in state.values())), f"${spent():.3f} spent in total")


def batches_with_released():
    """150-record batches as before; records released by the second number check are a batch of their own."""
    ids = [x["id"] for x in bc.load(OUT / "match.json")["unresolved"]]
    out = {i for i in released()}
    main = [i for i in ids if i not in out]
    rel = [i for i in ids if i in out]
    return [main[i:i + bc.BATCH] for i in range(0, len(main), bc.BATCH)] + ([rel] if rel else [])


def patch():
    bc.batches = batches_with_released
    bc.OUT = OUT
    bc.known = known
    bc.records = records
    bc.SYSTEM = bc.SYSTEM + ADDENDUM


def classify(names, cap):
    import anthropic

    patch()
    client = anthropic.Anthropic()
    concepts, _, _ = known()
    rows_by_id = {r["id"]: r for r in records()}
    total = len(bc.batches())
    wanted = range(1, total + 1) if not names or names == ["all"] else [int(x) for x in names]
    for number in wanted:
        stem = OUT / f"batch-{number:02d}"
        if stem.with_suffix(".decisions.json").exists():
            print(f"batch {number:02d}: already done, skipped")
            continue
        system, content, ids, numbers = bc.prompt(number, concepts, rows_by_id)
        reply, saved = stem.with_suffix(".out.txt"), stem.with_suffix(".map.json")
        if reply.exists() and saved.exists():
            numbers = {int(k): v for k, v in bc.load(saved).items()}
        if not reply.exists():
            guard(api.SONNET, cap)
            bc.dump(saved, numbers)
            api.call(client, api.SONNET, system, content, reply, f"{LABEL} classify batch-{number:02d}", 32000,
                     output_config={"effort": "medium"})
        decisions, problems = bc.parse(reply.read_text(encoding="utf-8"), ids, numbers, bc.lifted(concepts))
        bc.dump(stem.with_suffix(".decisions.json"), {"decisions": decisions, "problems": problems})
        print(f"batch {number:02d}: {dict(Counter(d['action'] for d in decisions.values()))}, "
              f"{len(ids) - len(decisions)} undecided")
    print(f"${spent():.3f} spent in total")


def correct(decisions, manual):
    """manual.json {"self_parent": {English name: ref}, "override": {English name: ref}}. A new concept whose parent
    is itself or missing takes the self_parent entry; an override entry always replaces the model's parent.

    Returns the names changed. Saved model replies are never edited; only the derived decisions files are.
    """
    changed = []
    for d in decisions.values():
        if d["action"] != "new":
            continue
        if d["en"] in manual.get("override", {}):  # a reviewed placement replaces the model's
            parent = manual["override"][d["en"]]
        elif d.get("parent") in (None, d["ref"]) and d["en"] in manual.get("self_parent", {}):
            parent = manual["self_parent"][d["en"]]
        else:
            continue
        if parent != d.get("parent"):
            d["parent"] = parent
            changed.append(d["en"])
    return changed


def apply_manual():
    path = OUT / "manual.json"
    manual = bc.load(path) if path.exists() else {}
    for file in sorted(OUT.glob("batch-*.decisions.json")):
        saved = bc.load(file)
        if correct(saved["decisions"], manual):
            bc.dump(file, saved)


def assemble():
    patch()
    apply_manual()
    bc.assemble()
    stop = held()
    delta = bc.load(OUT / "candidate-delta.json")
    concepts, _, _ = known()
    core = {c["id"] for c in bc.load(bc.CORE / "data" / "concepts.json")}
    pending = {ref for ref, row in concepts.items() if row["source"] in ("night01_held", "proposal", "pr37_candidate")}
    attach_core = {k: v for k, v in delta["evidence_additions"].items() if k in core}
    attach_pending = {k: v for k, v in delta["evidence_additions"].items() if k in pending}
    bc.dump(OUT / "held-details.json", dict(sorted(stop.items())))  # reasons quote the scan: workspace only
    delta.update(run="night-01-tables", held_records={k: v.split(":")[0] for k, v in sorted(stop.items())},
                 evidence_additions_core={k: v for k, v in sorted(attach_core.items())},
                 evidence_additions_pending_candidate={k: v for k, v in sorted(attach_pending.items())})
    del delta["evidence_additions"]
    bc.dump(OUT / "candidate-delta.json", delta)
    report = bc.load(OUT / "report.json")
    before = Counter(row["parent"] for row in concepts.values() if row["source"] == "core" and row["parent"])
    fresh = [c for c in delta["concepts"] if c["provisional_id"] not in concepts or concepts[c["provisional_id"]]["source"] != "core"]
    added_under = Counter(c["parent"] for c in fresh)
    report["new_parent_fanout"] = {
        (concepts.get(p, {}).get("en") or p): {"core_children": before.get(p, 0), "added": n,
                                              "after": before.get(p, 0) + n}
        for p, n in sorted(added_under.items(), key=lambda x: -x[1])}
    report["parents_over_10_caused_here"] = sorted(
        (v["after"] and k) for k, v in report["new_parent_fanout"].items() if v["after"] > 10)
    report.update(
        evidence_records_on_core=sum(map(len, attach_core.values())),
        evidence_records_on_pending=sum(map(len, attach_pending.values())),
        concepts_with_evidence_on_core=len(attach_core),
        held={"total": len(stop), "number_failed": sum(v.startswith("number check") for v in stop.values()),
              "unresolved": sum(v.startswith("recheck") for v in stop.values())},
        spend_usd=round(spent(), 4))
    bc.dump(OUT / "report.json", report)
    print({k: report[k] for k in ("evidence_records_on_core", "evidence_records_on_pending", "held", "spend_usd")})


# ---- claims (candidate_claims logic, no model calls) --------------------------------------------------
def claims(out_dir):
    import candidate_claims as cc
    from atlas_ingest import digest, encode

    patch()
    delta = bc.load(OUT / "candidate-delta.json")
    concepts, _, _ = known()
    rows = {r["id"]: r for r in records()}
    core = {c["id"] for c in bc.load(bc.CORE / "data" / "concepts.json")}
    parent = {ref: row["parent"] for ref, row in concepts.items()}
    parent.update({c["provisional_id"]: c["parent"] for c in delta["concepts"]})
    made, manifest = [], []
    for c in delta["concepts"]:
        ref, en, th = c["provisional_id"], c["label"]["en"], c["label"].get("th")
        record = cc.pick([rows[e["record"]] for e in c["evidence"]], en, th)
        up, seen, subject = c["parent"], set(), None
        while up and up not in seen:
            seen.add(up)
            if up in core:
                subject = up
                break
            up = parent.get(up)
        claim, entry = cc.draft(ref, (en, th), record, subject)
        claim["id"] = claim["id"].replace("ENRC-", "ENRT-", 1)
        entry["claim_id"] = claim["id"]
        entry["claim_sha256"] = digest(encode(claim))  # the hash covers the renamed id
        entry["flags"] += ["number_checked_by_haiku"] if qc.numbers(record["gloss_en"]) else []
        made.append(claim)
        manifest.append(entry)
    summary = {"new_concepts": len(delta["concepts"]), "claims_drafted": len(made), "excerpt_verifications": 0,
               "scientific_verdicts": 0,
               "flags": dict(sorted(Counter(f for m in manifest for f in m["flags"]).items()))}
    bc.dump(Path(out_dir) / "claims.json", made)
    bc.dump(OUT / "claims-manifest.json", {
        "schema": 1, "run": "night-01-tables", "stage": "evidence-claims", "summary": summary,
        "note": "Claim text stays on the workspace (claims.json). Quotes are unverified merged OCR and the "
                "classification is Claude review, not independent; nothing here is admitted.", "claims": manifest})
    print(summary)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("inventory", "numbers", "recheck", "match", "estimate", "classify",
                                            "assemble", "claims"))
    parser.add_argument("batches", nargs="*")
    parser.add_argument("--cap", type=float, default=CAP)
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    if args.command == "inventory":
        inventory()
    elif args.command == "numbers":
        run_numbers(args.cap)
    elif args.command == "recheck":
        run_recheck(args.cap)
    elif args.command == "match":
        patch()
        bc.match()
    elif args.command == "estimate":
        patch()
        bc.estimate()
    elif args.command == "classify":
        classify(args.batches, args.cap)
    elif args.command == "assemble":
        assemble()
    else:
        if not args.out:
            raise SystemExit("claims needs --out <workspace-only dir>")
        claims(args.out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
