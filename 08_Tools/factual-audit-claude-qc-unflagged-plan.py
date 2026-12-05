"""Phase B plan: seeded stratified sample of unflagged pages that have no claim review.

Population: pages with coverage status 'awaiting_claim_review' (tgeo-audit-coverage.json) AND
screening-v2 status 'screened_no_validated_flags' (pages.json). Strata: textbook series HUM, PHYS, TECH.
Sample: random.Random(SEED).sample(sorted(stratum), min(N, len)). Writes a NEW plan file only.
Usage: factual-audit-claude-qc-unflagged-plan.py OUT.json [SEED] [N]
"""
import json, random, sys
from collections import defaultdict
from pathlib import Path

T = Path(__file__).resolve().parent
C = T / "factual-audit-cutover-2026-12-04"


def load(p):
    return json.loads(Path(p).read_text("utf-8-sig"))


def main(out, seed=20261206, n=5):
    seed, n = int(seed), int(n)
    cov = {p["page_id"]: p["status"] for p in load(C / "staged-outputs/tgeo-audit-coverage.json")["pages"]}
    scr = {p["page_id"]: p for p in load(C / "screening-v2/pages.json")["pages"]}
    strata = defaultdict(list)
    for pid, p in scr.items():
        if cov.get(pid) == "awaiting_claim_review" and p["screening_status"] == "screened_no_validated_flags":
            strata[pid.split("-")[0]].append(pid)
    sample = {s: sorted(random.Random(seed).sample(sorted(ids), min(n, len(ids)))) for s, ids in sorted(strata.items())}
    plan = {"seed": seed, "per_stratum": n,
            "method": "random.Random(seed).sample(sorted(stratum_ids), min(n, len)) per series",
            "population_rule": "coverage status awaiting_claim_review AND screening_status screened_no_validated_flags",
            "population": {s: len(ids) for s, ids in sorted(strata.items())},
            "population_ids": {s: sorted(ids) for s, ids in sorted(strata.items())},
            "sample": sample}
    out = Path(out)
    if out.exists():
        sys.exit(f"Refusing to overwrite {out}")
    out.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"population": plan["population"], "sample": sample}))


if __name__ == "__main__":
    main(*sys.argv[1:])
