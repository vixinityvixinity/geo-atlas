"""Compact one-shot review of a staged prose chunk. Deterministic, no model calls. Staging only.

  python compact_review.py build 01    # review/NN.compact.txt: each OCR line once, then the page's records
  python compact_review.py apply 01    # review/NN.compact.out.txt -> review/NN.decisions.json, NN.reviewed.json

Reviewer output lists exceptions only (records not listed are accepted):
  F|n|g=new gloss|l=4-7|en=term|th=term|s=1    fix; give only what changes (l = cited lines, s = also source-only)
  R|n|reason    reject
  S|n|reason    source record only (faithful to the page, but the claim is doubtful or wrong)
  N|n|reason    needs the scan
  E|review      last line
"""
from __future__ import annotations

import sys
from collections import Counter

import stage_candidates as st
from extract_local import extract

HEADER = """Review. Lines are page OCR; records follow their page as n lines type [N=has number, S=source-only] | gloss | en / th.
Check gloss and terms against the cited lines. List exceptions only (F/R/S/N), end with E|review.
"""
ACTIONS = {"F": "fix", "R": "reject", "S": "source_only", "N": "needs_scan"}


def paths(name):
    folder = st.OUT / "prose" / f"chunk-{name}"
    return folder, folder / "review" / f"{name}"


def transcript(item):
    path = st.ex.RUNS / item["staging"]["run"] / "transcripts" / f"{item['page_id']}.json"
    return {x["n"]: x["text"].strip() for x in extract.load(path)["lines"]}


def cited(item):
    return [r["n"] for r in item["provenance"]["reconstruction"]["lines"] if r["page_id"] == item["page_id"]]


def spans(numbers):
    out = []
    for n in sorted(set(numbers)):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ",".join(str(a) if a == b else f"{a}-{b}" for a, b in out)


def packet(items):
    pages = {}
    for n, item in enumerate(items, 1):
        pages.setdefault(item["page_id"], []).append((n, item))
    text = [HEADER.rstrip("\n")]
    for page, rows in pages.items():
        lines, want = transcript(rows[0][1]), set()
        for _, item in rows:
            own = cited(item)
            want.update(own)
            if own and "short_citation" in item["staging"]["flags"]:
                want.update((min(own) - 1, max(own) + 1))
        text.append(f"=== {page}")
        text += [f"{n}:{lines[n]}" for n in sorted(want) if lines.get(n)]
        text.append("--")
        for n, item in rows:
            flags = item["staging"]["flags"]
            tags = "".join(t for f, t in (("has_number", "N"), ("source_record_only", "S")) if f in flags)
            en, th = item["terms"].get("en"), item["terms"].get("th")
            terms = f"{en or ''}" + (f" / {th}" if th else "")
            text.append(f"*{n} {spans(cited(item))} {item['item_type']}{' ' + tags if tags else ''}"
                        f"|{item['gloss_en']}|{terms}")
    return "\n".join(text) + "\n"


def parse(text, count):
    rows = [x.strip() for x in text.splitlines() if x.strip()]
    if not rows or rows[-1] != "E|review":
        raise ValueError("review is incomplete: no E|review last line")
    out = {}
    for row in rows[:-1]:
        code, number, *rest = row.split("|")
        n = int(number)
        if code not in ACTIONS or not 1 <= n <= count or n in out or not rest:
            raise ValueError("bad decision line: " + row)
        entry = {"action": ACTIONS[code]}
        if code == "F":
            fields = dict(part.split("=", 1) for part in rest)
            if set(fields) - {"g", "l", "en", "th", "s"}:
                raise ValueError("unknown fix field: " + row)
            entry["fields"] = fields
        else:
            entry["reason"] = "|".join(rest)
        out[n] = entry
    return out


def apply(items, found):
    decisions, reviewed = {}, []
    for n, item in enumerate(items, 1):
        entry = found.get(n, {"action": "accept"})
        decisions[item["id"]] = entry
        if entry["action"] == "reject":
            continue
        item = dict(item, terms=dict(item["terms"]), staging=dict(item["staging"]))
        fields = entry.get("fields", {})
        if "g" in fields:
            item["gloss_en"] = fields["g"]
        for lang in ("en", "th"):
            if lang in fields:
                item["terms"][lang] = fields[lang] or None
        if "l" in fields:
            first, _, last = fields["l"].partition("-")
            wanted = range(int(first), int(last or first) + 1)
            lines = transcript(item)
            item["source_text"] = "\n".join(lines[i] for i in wanted if i in lines)
            old = item["provenance"]["reconstruction"]
            refs = [{"page_id": item["page_id"], "n": i, "engine": "typhoon", "agreement": None, "flags": []}
                    for i in wanted if i in lines]
            item["provenance"] = dict(item["provenance"], reconstruction=dict(old, lines=refs))
            item["locator"] = f"merged OCR lines {item['page_id']} " + ",".join(str(r["n"]) for r in refs)
        item["staging"]["review"] = entry["action"]
        flags = item["staging"]["flags"]
        if (entry["action"] == "source_only" or fields.get("s")) and "source_record_only" not in flags:
            item["staging"]["flags"] = flags + ["source_record_only"]
        reviewed.append(item)
    return decisions, reviewed


def main(command, name):
    folder, stem = paths(name)
    items = extract.load(folder / "inventory.json")
    if command == "build":
        text = packet(items)
        extract.write(stem.with_name(name + ".compact.txt"), text)
        print(len(items), "records", len(text), "chars")
    else:
        found = parse(stem.with_name(name + ".compact.out.txt").read_text(encoding="utf-8"), len(items))
        decisions, reviewed = apply(items, found)
        extract.write(stem.with_name(name + ".decisions.json"), decisions)
        extract.write(stem.with_name(name + ".reviewed.json"), reviewed)
        print(dict(Counter(d["action"] for d in decisions.values())), len(reviewed), "kept")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
