#!/usr/bin/env python3
"""Add each glossary that supports an atlas sentence to that finding's sources. No AI, no network, idempotent.

  python apply_matches.py DIR   # DIR: the glossaries from `match_glossaries.py fetch DIR`

Reads proposals/sources-02/checks.jsonl (verdicts) and matches.jsonl (matched term). Only `supports` verdicts are
added, beside the sources already there. Statements are never changed and no glossary text is copied into Core; like
every finding source, an entry carries the sha256 of the text that was checked.
Approved by the owner on 2026-12-28; the check is one model call per concept, so the finding stays provisional.
"""
import hashlib
import json
import sys
from pathlib import Path

import check_matches as C
import find_sources as F
import match_glossaries as M

FINDINGS = F.ROOT / "03_Atlas_Core" / "data" / "scientific_findings.json"
EARLE = "Physical Geology 2nd ed. (Earle), glossary"
TITLES = {EARLE: "Steven Earle, Physical Geology, 2nd edition, glossary (CC BY 4.0)"}
# The match list links the file the script downloads; readers get the page that shows it.
URLS = {"NPS Geologic Resources Inventory glossary":
        "https://www.nps.gov/subjects/geology/gri-glossary-of-geologic-terms.htm"}


def apply(findings, checks, matches, definitions):
    """Returns the number of sources added. A finding is the one with the checked concept and statement."""
    terms = {(m["concept"], m["source"]): m["matched"] for m in matches}
    by = {(f["subject"], f["statement"]): f for f in findings}
    added = 0
    for row in checks:
        for s in row["sources"]:
            if s["verdict"] != "supports":
                continue
            finding = by[(row["concept"], row["statement"])]
            entry = {"locator": "Glossary entry: %s" % terms[(row["concept"], s["source"])],
                     "title": TITLES.get(s["source"], s["source"]), "url": URLS.get(s["source"], s["url"])}
            entry["quote_sha256"] = hashlib.sha256(definitions[(row["concept"], s["source"])].encode()).hexdigest()
            have = finding.setdefault("scientific_sources", [])
            if entry not in have:
                have.append(entry)
                added += 1
    return added


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    findings = json.loads(FINDINGS.read_text(encoding="utf-8"))
    checks = F.rows(M.OUT / "checks.jsonl")
    matches = F.rows(M.OUT / "matches.jsonl")
    items, _ = C.concepts_to_check(matches, M.load(Path(sys.argv[1])))  # the same text the model was shown
    definitions = {(i["concept"], s["source"]): s["definition"] for i in items for s in i["sources"]}
    added = apply(findings, checks, matches, definitions)
    FINDINGS.write_bytes((json.dumps(findings, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print("added %d sources" % added)


if __name__ == "__main__":
    main()
