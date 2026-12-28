#!/usr/bin/env python3
"""Match Wikipedia-only concept names against downloaded open glossaries. No AI, no network, no cost.

  pdftotext Physical-Geology-2nd-Edition.pdf pg.txt
  python match_glossaries.py pg.txt

Writes candidates to 03_Atlas_Core/proposals/sources-02/matches.jsonl and never changes Core. A name match can be
the wrong sense of a term (cephalopod "suture" for a terrane suture), so every row is a candidate to check.
"""
import argparse
import collections
import json
import re
from pathlib import Path

import find_sources as F

OUT = F.ROOT / "03_Atlas_Core" / "proposals" / "sources-02" / "matches.jsonl"
PG = {"source": "Steven Earle, Physical Geology, 2nd edition (2019), glossary", "licence": "CC BY 4.0",
      "url": "https://opentextbc.ca/physicalgeology2ed/"}
ENTRY = re.compile(r"^(.{2,80}?) \(Chapter \d+[^)]*\) (.*)$")
FURNITURE = re.compile(r"^(Physical Geology - 2nd Edition \d+|\d+ Steven Earle|[A-Z])$")


def textbook_glossary(text):
    """[(term, definition)] from the pdftotext output of the book: everything after the last 'Glossary' heading."""
    lines = text.split("\n")
    start = max(i for i, x in enumerate(lines) if x.strip() == "Glossary")
    entries, open_entry = [], False
    for line in lines[start + 1:]:
        s = line.strip()
        m = ENTRY.match(s)
        if m:
            entries.append([m[1], m[2]])
            open_entry = True
        elif re.match(r"(Appendix|Versioning|About)\b", s):
            open_entry = False
        elif open_entry and s and not FURNITURE.match(s):
            entries[-1][1] += " " + s
    return [tuple(e) for e in entries]


def key(name):
    """Comparison form: no bracketed qualifier, hyphens or punctuation, last word singular."""
    words = re.sub(r"[^a-z0-9 ]", " ", re.sub(r"\([^)]*\)", " ", name.lower()).replace("'", "")
                   .replace("-", " ").replace("–", " ")).split()
    if words:
        w = words[-1]
        if w.endswith("ies") and len(w) > 4:
            w = w[:-3] + "y"
        elif re.search(r"(ches|shes|sses|xes)$", w):
            w = w[:-2]
        elif w.endswith("s") and not re.search(r"(ss|us|is)$", w):
            w = w[:-1]
        words[-1] = w
    return " ".join(words)


def match(items, concepts, entries, provisional=()):
    """One row per item whose label, or else reviewed alias, is a glossary term. Provisional synonyms are skipped."""
    terms = collections.defaultdict(list)
    for term, definition in entries:
        terms[key(term)].append({"term": term, "definition": definition})
    by_id = {c["id"]: c for c in concepts}
    out = []
    for item in items:
        c = by_id[item["concept"]]
        names = [c["label"]["en"]] + [a for a in c.get("aliases") or [] if (c["id"], a.lower()) not in provisional]
        for n, name in enumerate(names):
            if key(name) in terms:
                out.append(dict(item, via="label" if n == 0 or key(name) == key(names[0]) else "alias",
                                matched=name, entries=terms[key(name)]))
                break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("textbook_text", type=Path)
    a = ap.parse_args()
    concepts = F.load_data("concepts")
    items = F.wikipedia_only(F.load_data("scientific_findings"), F.load_data("claims"), concepts)
    path = F.ROOT / "03_Atlas_Core" / "ingestion" / "aliases" / "alias-provenance.json"
    provisional = {(x["concept"], x["alias"].lower())
                   for x in json.loads(path.read_text(encoding="utf-8"))["aliases"]}
    entries = textbook_glossary(a.textbook_text.read_text(encoding="utf-8"))
    rows = [dict(r, **PG) for r in match(items, concepts, entries, provisional)]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sorted(rows, key=lambda r: r["concept"])),
                   encoding="utf-8")
    print("%d glossary entries, %d Wikipedia-only concepts, %d matched (%d by alias)"
          % (len(entries), len(items), len(rows), sum(r["via"] == "alias" for r in rows)))


if __name__ == "__main__":
    main()
