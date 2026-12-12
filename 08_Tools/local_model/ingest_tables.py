"""Ingest the night-01 table/figure candidate (PR 54) into Core: new concepts and their claims only.

  python ingest_tables.py scan-run <claims dir> [--cap 1.0]   # paid Sonnet scan check of the quotes, resumable
  python ingest_tables.py scan-apply <claims dir>              # no model calls: results into claims-manifest.json
  python ingest_tables.py plan <claims dir>                    # which claims may go to the review, which are held
  python ingest_tables.py review <claims dir> [--cap 0.6]      # paid Sonnet strict review, resumable
  python ingest_tables.py ingest <claims dir>                  # no model calls: appends to 03_Atlas_Core/data

Reuses scan_check.py and ingest_night01.py on the tables candidate (`tables-candidate/claims-manifest.json`,
`candidate-delta.json`). A claim reaches the review only if the scan check read its quote as exact and supporting, it has
no flag other than `record_does_not_name_concept` (the review sees a [NOT NAMED] mark) and `number_checked_by_haiku`
(its record's numbers matched the scan), and it is not the pending `biome` proposal (overlaps Core `Terrestrial biome`;
held, not resolved here). A claim whose record carries a correction audit (`needs_correction_verdict`) is held: no
scientific verdict exists for it. Everything else is held with a reason in `ingestion-record.json`.

Evidence additions on concepts that Core already holds are NOT ingested: Core has no tested way to add evidence to an
existing concept without a claim, a verified transcript and a review per record. The review is Claude's, not independent.
"""
import argparse
import sys
from pathlib import Path

import build_candidate as bc
import build_tables_candidate as btc
import ingest_night01 as g
import scan_check as sc

SPENT_LABELS = ("tables-candidate", "tables-scan-check", "tables-science-review")
PASS_FLAGS = {"record_does_not_name_concept", "number_checked_by_haiku"}
OVERLAP = {"biome": "pending proposal overlaps Core 'Terrestrial biome'; not resolved here, owner decision"}


class TablesCandidate(g.Candidate):
    """The same view `ingest_night01.Candidate` gives, built from the tables candidate delta."""

    def __init__(self):
        delta = bc.load(bc.OUT / "candidate-delta.json")
        self.concepts = {c["provisional_id"]: c for c in delta["concepts"]}
        self.categories = {m["concept"]: m["category_id"] for m in delta["memberships"]}
        known = bc.known()[0]
        self.parent = {r: v["parent"] for r, v in known.items()}
        self.label = {r: v["en"] for r, v in known.items()}
        for ref, c in self.concepts.items():
            self.parent[ref], self.label[ref] = c["parent"], c["label"]["en"]


def configure():
    btc.patch()  # bc.OUT, known and records point at the tables candidate
    sc.LABEL, g.LABEL = "tables-scan-check", "tables-science-review"
    g.RUN, g.DATE = "night-01-tables", "2026-12-12"
    g.AUTHORIZATION = "owner, project thread, 2026-12-12: Claude review is enough to ingest, as for PR 45/49"
    g.Candidate = TablesCandidate
    eligible, held = selection()
    g.clean_entries = lambda: eligible
    g.EXTRA_HELD = held


def selection():
    """(entries that go to the review, {ref: hold record} for the rest)."""
    delta = bc.load(bc.OUT / "candidate-delta.json")
    label = {c["provisional_id"]: c["label"]["en"] for c in delta["concepts"]}
    eligible, held = [], {}
    for e in bc.load(bc.OUT / "claims-manifest.json")["claims"]:
        ref, flags, check = e["provisional_ref"], e["flags"], e.get("scan_check")
        reason = None
        if label[ref].lower() in OVERLAP:
            reason = ("overlap", OVERLAP[label[ref].lower()])
        elif not check:
            reason = ("scan", "scan check not run")
        elif check != {"match": "exact", "support": "yes"}:
            reason = ("scan", f"scan check: quote {check['match']}, support {check['support']}")
        elif "needs_correction_verdict" in flags:
            reason = ("correction", "record carries an audit correction; no scientific verdict")
        elif set(flags) - PASS_FLAGS:
            reason = ("flag", "open flags: " + ", ".join(sorted(set(flags) - PASS_FLAGS)))
        if reason:
            held[ref] = {"result": "hold", "check": reason[0], "reason": reason[1], "claim": e["claim_id"]}
        else:
            eligible.append(e)
    return eligible, held


def spent():
    import api_review as api
    import json
    path = api.st.OUT / "api-review" / "usage.jsonl"
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return sum(r["usd"] for r in rows if r["call"].startswith(SPENT_LABELS))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("scan-run", "scan-apply", "plan", "review", "ingest"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--cap", type=float)
    args = parser.parse_args(argv)
    configure()
    if args.command == "scan-run":
        sc.run(args.folder, None, args.cap or 1.0)
    elif args.command == "scan-apply":
        sc.apply(args.folder)
    elif args.command == "plan":
        eligible, held = selection()
        print(len(eligible), "to review;", len(held), "held:")
        for ref, h in held.items():
            print(" ", ref, h["check"], h["reason"])
    elif args.command == "review":
        g.review(args.folder, args.cap or 0.6)
    else:
        g.ingest(args.folder)
    print(f"total spent on the tables candidate: ${spent():.3f} of $2.00")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
