#!/usr/bin/env python3
"""Match Wikipedia-only concept names against downloaded open glossaries. No AI, no network, no cost.

  python match_glossaries.py fetch DIR           # download the glossaries into a new folder
  python match_glossaries.py match DIR [pg.txt]  # pg.txt: pdftotext output of the Physical Geology 2nd edition PDF

Writes candidates to 03_Atlas_Core/proposals/sources-02/ and never changes Core. A name match can be the wrong sense
of a term (cephalopod "suture" for a terrane suture), so every row is a candidate to check. Definitions are stored
only for glossaries we may quote; the rest keep a link. Needs pdftotext for the PDF glossaries.
"""
import argparse
import collections
import csv
import io
import json
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from html import unescape
from pathlib import Path

import find_sources as F

OUT = F.ROOT / "03_Atlas_Core" / "proposals" / "sources-02"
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


def clean(markup):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]*>", " ", markup))).strip(" \t:;-–—.") 


def pairs(found):
    return [(t, d) for t, d in ((clean(t), clean(d)) for t, d in found) if 1 < len(t) <= 80 and len(d) >= 15]


def nws(page):
    return pairs(re.findall(r"(?s)<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>", page))


def usgs_water(page):
    return pairs(re.findall(r"(?s)<strong>(.*?)</strong>\s*(?:--|—|–)(.*?)(?=<strong>|</p>)", page))


def usgs_volcano(page):
    return pairs(re.findall(r"(?s)<b>(?:<i>)?([^<]{2,60})(?:</i></b>|</b></i>|</b>)\s*:(.*?)</p>", page))


def nps(text):
    return pairs((r["TERMS"], r["DEFINITIONS"]) for r in csv.DictReader(io.StringIO(text)))


def usgs_of1411(text):
    return pairs((t, d) for t, d in (re.findall(r"(?s)^(.{2,70}?)\.\s?—(.*)", p)[0]
                                     for p in (x.replace("\n", " ") for x in text.split("\n\n"))
                                     if re.match(r"(?s).{2,70}?\.\s?—", p)))


def blm(text):
    """'Term – definition Source: url' blocks. Entries taken from Wikipedia are no alternative to it: dropped."""
    text = re.sub(r"\n\s*SOS Landform Dictionary[^\n]*", "", text)
    found = re.findall(r"(?ms)^([A-Z][A-Za-z()/' -]{2,40}?) – (.*?)(?=^[A-Z][A-Za-z()/' -]{2,40}? – |\Z)", text)
    return pairs((t, d.split("Source:")[0]) for t, d in found if "wikipedia.org" not in d)


def libretexts(page):
    return pairs(re.findall(r'(?s)data-th="Word\(s\)"[^>]*>(.*?)</td>\s*<td data-th="Definition"[^>]*>(.*?)</td>', page))


NWS = "https://forecast.weather.gov/glossary.php?letter="
# name, licence as read on 2026-12-28, whether the definition may be stored, parser, downloaded file(s), URL(s)
# Not used: IPCC and IUCr refused automated requests (403); opentextbc.ca likewise; EBSCO and OpenStax bar this use.
SOURCES = [
    ("Physical Geology 2nd ed. (Earle), glossary", "CC BY 4.0", True, textbook_glossary, {}),
    ("US National Weather Service glossary", "US government, public domain", True, nws,
     {"nws_%s.html" % c: NWS + c for c in "abcdefghijklmnopqrstuvwxyz"}),
    ("USGS Water Science glossary", "US government, public domain", True, usgs_water,
     {"usgs_water.html": "https://www.usgs.gov/water-science-school/science/water-science-glossary"}),
    ("USGS Open-File Report 96-24 (volcanoes), glossary", "US government, public domain", True, usgs_volcano,
     {"usgs_of96.html": "https://pubs.usgs.gov/of/1996/0024/glossary.html"}),
    ("NPS Geologic Resources Inventory glossary", "partly adapted from copyrighted dictionaries", False, nps,
     {"nps.csv": "https://www.nps.gov/common/uploads/sortable_dataset/geology/"
                 "DBD85DC6-CA83-CEE3-0786454132D79FCD/nri-GlossaryTable.csv"}),
    ("USGS Open-File Report 2004-1411, glossary", "from copyrighted dictionaries", False, usgs_of1411,
     {"usgs_of1411.pdf": "https://pubs.usgs.gov/of/2004/1411/pdf/Glossary.pdf"}),
    ("BLM Seeds of Success landform dictionary", "mixed sources per entry", False, blm,
     {"blm.pdf": "https://www.blm.gov/sites/default/files/docs/2026-03/SOS_Landform_Dictionary_Images_2026.pdf"}),
    ("LibreTexts, Geology of California, glossary", "CC BY-NC", False, libretexts,
     {"lt_california.html": "https://geo.libretexts.org/Bookshelves/Geology/Geology_of_California/"
                            "zz%3A_Back_Matter/20%3A_Glossary"}),
]


def get(url):
    """urllib honours the proxy settings. (gapfill's downloader resolves names itself, which fails behind a proxy.)"""
    request = urllib.request.Request(url, headers={"User-Agent": F.G.AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read(20_000_000)


def allowed(url, rules={}):
    parts = urllib.parse.urlsplit(url)
    root = "%s://%s" % (parts.scheme, parts.netloc)
    if root not in rules:
        rules[root] = urllib.robotparser.RobotFileParser()
        try:
            rules[root].parse(get(root + "/robots.txt").decode("utf-8", errors="replace").splitlines())
        except urllib.error.HTTPError as e:  # no robots file means no rules; a server error means stay away
            rules[root].parse([] if 400 <= e.code < 500 else ["User-agent: *", "Disallow: /"])
    return rules[root].can_fetch(F.G.AGENT, url)


def fetch(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for source in SOURCES:
        for name, url in source[4].items():
            if not allowed(url):
                print("robots.txt refuses", url)
                continue
            try:
                (folder / name).write_bytes(get(url))
            except OSError as e:
                print("not downloaded:", url, e)
                continue
            time.sleep(5 if "libretexts" in url else 1)
            print(name)


def read(path):
    if path.suffix == ".pdf":
        if not shutil.which("pdftotext"):
            return ""  # that glossary is then left out
        return subprocess.run(["pdftotext", str(path), "-"], check=True, capture_output=True).stdout.decode()
    return path.read_text(encoding="utf-8-sig", errors="replace")


def load(folder, textbook=None):
    """[(source, [(term, definition)])] for every glossary that is present."""
    out = []
    for source in SOURCES:
        paths = [textbook] if source[3] is textbook_glossary else [folder / n for n in source[4]]
        entries = [e for p in paths if p and p.exists() for e in source[3](read(p))]
        if entries:
            out.append((source, entries))
    return out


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


SAMPLE = """## Accuracy sample (2026-12-28, read by Claude in the session, not reviewed by anyone else)

Does the glossary definition support the atlas sentence?

| Sample | Supports | Partly or not stated | Contradicts | Wrong sense |
|---|---|---|---|---|
| 54 quotable matches | 34 | 17 | 1 | 2 |
| 20 link-only matches | 15 | 5 | 0 | 0 |

The misses: cephalopod suture for a terrane suture, ice agglomerate for volcanic agglomerate, and an arkose
definition with a different feldspar threshold."""


def combine(glossaries, items, concepts, provisional):
    """One row per concept and glossary. Definitions are kept only where the licence lets us quote them."""
    rows = []
    for (name, licence, quotable, _, urls), entries in glossaries:
        for row in match(items, concepts, entries, provisional):
            found = row.pop("entries")
            if quotable:
                row["definitions"] = list(dict.fromkeys(e["definition"] for e in found))
            url = next(iter(urls.values()), "https://opentextbc.ca/physicalgeology2ed/")
            if url.startswith(NWS):
                url = NWS + key(row["matched"])[:1]
            rows.append(dict(row, source=name, licence=licence, quotable=quotable, url=url))
    return sorted(rows, key=lambda r: (r["concept"], r["source"]))


def report(glossaries, rows, total):
    any_match = {r["concept"] for r in rows}
    quotable = {r["concept"] for r in rows if r["quotable"]}
    lines = ["# Open glossaries matched to Wikipedia-only concepts (candidates, not applied)", "",
             "%d of %d concepts have a glossary entry with the same name: %d quotable, %d link-only."
             % (len(any_match), total, len(quotable), len(any_match - quotable)), "",
             "| Glossary | Reuse | Entries | Concepts |", "|---|---|---|---|"]
    for (name, licence, quotable_, _, _), entries in glossaries:
        lines.append("| %s | %s, %s | %d | %d |" % (name, "quotable" if quotable_ else "link only", licence,
                     len(entries), sum(r["source"] == name for r in rows)))
    lines += ["", SAMPLE]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["fetch", "match"])
    ap.add_argument("folder", type=Path)
    ap.add_argument("textbook_text", type=Path, nargs="?")
    a = ap.parse_args()
    if a.command == "fetch":
        return fetch(a.folder)
    concepts = F.load_data("concepts")
    items = F.wikipedia_only(F.load_data("scientific_findings"), F.load_data("claims"), concepts)
    path = F.ROOT / "03_Atlas_Core" / "ingestion" / "aliases" / "alias-provenance.json"
    provisional = {(x["concept"], x["alias"].lower())
                   for x in json.loads(path.read_text(encoding="utf-8"))["aliases"]}
    glossaries = load(a.folder, a.textbook_text)
    rows = combine(glossaries, items, concepts, provisional)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "matches.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                       encoding="utf-8")
    (OUT / "report.md").write_text(report(glossaries, rows, len(items)), encoding="utf-8")
    print(report(glossaries, rows, len(items)))


if __name__ == "__main__":
    main()
