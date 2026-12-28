#!/usr/bin/env python3
"""Add each glossary that supports an atlas sentence to that finding's sources. No AI, no network, idempotent.

Reads proposals/sources-02/checks.jsonl (verdicts) and matches.jsonl (matched term). Only `supports` verdicts are
added, beside the sources already there. Statements are never changed and no glossary text is copied into Core.
Approved by the owner on 2026-12-28; the check is one model call per concept, so the finding stays provisional.
"""
import json

import find_sources as F
import match_glossaries as M

FINDINGS = F.ROOT / "03_Atlas_Core" / "data" / "scientific_findings.json"
EARLE = "Physical Geology 2nd ed. (Earle), glossary"
TITLES = {EARLE: "Steven Earle, Physical Geology, 2nd edition, glossary (CC BY 4.0)"}
# The match list links the file the script downloads; readers get the page that shows it.
URLS = {"NPS Geologic Resources Inventory glossary":
        "https://www.nps.gov/subjects/geology/gri-glossary-of-geologic-terms.htm"}


def apply(findings, checks, matches):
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
            have = finding.setdefault("scientific_sources", [])
            if entry not in have:
                have.append(entry)
                added += 1
    return added


def main():
    findings = json.loads(FINDINGS.read_text(encoding="utf-8"))
    checks = F.rows(M.OUT / "checks.jsonl")
    added = apply(findings, checks, F.rows(M.OUT / "matches.jsonl"))
    FINDINGS.write_bytes((json.dumps(findings, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print("added %d sources" % added)


if __name__ == "__main__":
    main()
