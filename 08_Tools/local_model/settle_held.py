"""Settle the claims that the night-01 resolution pass left held (2026-12-11, second pass).

  python settle_held.py plan <claims dir>                 # no model calls: groups the holds, writes settle/targets.json
  python settle_held.py resolve <claims dir> [--cap 0.7]  # paid Sonnet calls with page images, resumable
  python settle_held.py gate <claims dir> [--cap 1.0]     # paid: Haiku number check, the same strict Sonnet review
  python settle_held.py ingest <claims dir>               # no model calls: appends to 03_Atlas_Core/data

Reuses resolve_held with its own work folder (<claims dir>/settle) and label, so the spend is counted apart. The
objection that held a claim is shown to the model; a revised record enters Core only if it passes the same strict
review as before. Duplicates are settled without a model call. Claude review, not independent. Quotes and model
replies stay on the workspace; Core gets hashes. Idempotent: records already ingested are not added twice.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import api_review as api  # noqa: F401  (resolve_held uses it)
import build_candidate as bc
import ingest_night01 as ing
import resolve_held as rh

LABEL = "settle"
RECORD = bc.OUT / "settlement-record.json"
PRIOR = bc.OUT / "resolution-record.json"
NOTE = "Claude model review of a revised record, second pass, not independent; the quotation is held on the workspace."
ADDENDUM = """

In this pass "flagged" is the objection of a strict reviewer who held the previous attempt. Repair the statement so
that the objection no longer applies (narrower, restated correctly, or with the right name, type or place via "up"),
using only what the quote supports. If the objection is that the printed passage itself is wrong, use source_only;
if the passage does not define or describe the concept, use reject. Do not admit a statement you cannot defend."""


def configure(folder):
    """Point resolve_held at this pass's folder and label."""
    work = folder / "settle"
    work.mkdir(parents=True, exist_ok=True)
    rh.paths = lambda _folder: work
    rh.LABEL = LABEL
    if ADDENDUM not in rh.SYSTEM:
        rh.SYSTEM += ADDENDUM
    rh.NOTE = NOTE
    return work


def holds():
    return {c: r for c, r in bc.load(PRIOR)["outcomes"].items() if r["result"] == "hold"}


def group(row):
    """Why a claim is held: the strict review's check, or a mechanical reason."""
    if row.get("check"):
        return row["check"]
    return "quote_far" if "quote" in row["reason"] else "place_invalid"


def plan(work):
    held = holds()
    rows = []
    for cid, row in sorted(held.items()):
        if row.get("check") == "duplicate":
            continue
        rows.append({"claim_id": cid, "tier": 0, "why": f"held by review: {group(row)}: {row['reason']}"})
    bc.dump(work / "targets.json", rows)
    counts = Counter(group(r) for r in held.values())
    print(json.dumps({"held": len(held), "for the model": len(rows), "by group": dict(counts)}))
    return rows


def ingest(folder):
    sys.path.insert(0, str(bc.CORE))
    from validate import validate
    data = bc.CORE / "data"
    files = ing.load(data / "manifest.json")["files"]
    core = {k: ing.load(data / v) for k, v in files.items()}
    cand, entries, claims, results, outcome = rh.final(folder)
    prior_hold = holds()
    before = bc.load(RECORD) if RECORD.exists() else {"ids": [], "reparented": [], "outcomes": {}}
    done = {c for c, r in before["outcomes"].items() if r["result"] == "ingested"}
    entries = [e for e in entries if e["claim_id"] not in done]
    new, mapping, held = ing.build(core, cand, entries, claims, results, ing.first_free(core))
    added = {m["claim"] for m in mapping}
    for claim in new["claims"]:
        if claim["id"] in added:
            claim["qualification"] = NOTE
    moves = rh.reparent(new, cand) if mapping else []
    stats = validate(new)
    if mapping:
        for key in ("concepts", "claims", "memberships", "navigation", "spatial_memberships", "coverage"):
            ing.save(data / files[key], new[key])
    got = {m["source_claim"] for m in mapping}
    refs = {e["claim_id"]: e["provisional_ref"] for e in entries}
    final_outcome = dict(before["outcomes"])
    for cid, row in prior_hold.items():
        if cid in done:
            continue
        if row.get("check") == "duplicate":
            final_outcome[cid] = {"result": "duplicate", "reason": row["reason"]}
        elif cid in got:
            final_outcome[cid] = {"result": "ingested", "quote_corrected": outcome.get(cid, {}).get("quote_corrected", False)}
        elif outcome.get(cid, {}).get("result") in ("reject", "source_only"):
            final_outcome[cid] = outcome[cid]
        elif cid in refs and refs[cid] in held:
            final_outcome[cid] = {k: v for k, v in held[refs[cid]].items() if k != "th"} | {"result": "hold"}
        elif outcome.get(cid, {}).get("result") == "hold":
            final_outcome[cid] = outcome[cid]
        elif results.get(cid, {}).get("result") not in (None, "ok"):
            final_outcome[cid] = {"result": "hold", **{k: v for k, v in results[cid].items() if k not in ("result", "th")}}
        else:
            final_outcome[cid] = {"result": "hold", "reason": "not settled (no reply)"}
    mapping, moves = before["ids"] + mapping, before["reparented"] + moves
    summary = {"targets": len(prior_hold), "results": dict(Counter(r["result"] for r in final_outcome.values())),
               "ingested": len(mapping), "usd": round(rh.spent(), 2), "core_after": stats}
    if mapping:
        summary.update({"first": mapping[0]["permanent"], "last": mapping[-1]["permanent"]})
    bc.dump(RECORD, {
        "schema": 1, "run": "night-01-prose-settle", "date": "2026-12-11",
        "review": "Claude Sonnet 5.5 second pass and strict review, not independent",
        "summary": summary, "ids": mapping, "reparented": moves, "outcomes": dict(sorted(final_outcome.items())),
        "rollback": "remove the listed concept IDs, their claims and their rows; restore the reparented parents"})
    print(json.dumps(summary, ensure_ascii=False))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("plan", "resolve", "gate", "ingest"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--cap", type=float, default=0.7)
    parser.add_argument("--calls", type=int, default=-1)
    args = parser.parse_args(argv)
    work = configure(args.folder)
    if args.command == "plan":
        plan(work)
        return
    if not (work / "targets.json").exists():
        plan(work)
    if args.command == "resolve":
        rh.resolve(args.folder, args.cap, args.calls)
    elif args.command == "gate":
        rh.gate(args.folder, args.cap)
    else:
        ingest(args.folder)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
