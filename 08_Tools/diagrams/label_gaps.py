#!/usr/bin/env python3
"""Which unlinked diagram labels are really missing concepts? Output: a deduped candidate list, nothing ingested.

  python label_gaps.py prepare             # free: collect unlinked labels, drop non-terms, match Core + discovery candidates
  python label_gaps.py classify [--limit N] [--dry-run]   # API, Haiku in batches: plain text vs concept, canonical name, parent branch
  python label_gaps.py report              # free: gaps/candidates.json + gaps/SUMMARY.md
  python label_gaps.py run                 # prepare, classify, report
  --out DIR (default 03_Atlas_Core/visuals/annotate/gaps), --cap DOLLARS (default 3.0)

Input: annotate/matches.jsonl (PR 95).  API needs ANTHROPIC_API_KEY, resumes where it stopped, stops at the cap
(usage.jsonl).  Everything is a proposal: status candidate_not_ingested, for the normal sourced concept fill.
"""
import argparse
import collections
import difflib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import annotate as A  # noqa: E402

ROOT = A.ROOT
DEFAULT_OUT = ROOT / "03_Atlas_Core/visuals/annotate/gaps"
DISCOVERY = ROOT / "03_Atlas_Core/proposals/discovery-01/candidates.json"
BATCH = 50
FUZZY = 0.95

UNIT = r"(?:ma|ka|ga|m|km|cm|mm|kg|g|mg|°?c|°?f|k|mb|hpa|kpa|pa|%|ppm|yr|yrs|years?|days?|h|s|å|angstroms?|mya|bya)"
NUMERIC = re.compile(r"^[\s+\-−–±~<>=.,:/()\d]*(?:%s)?[\s.,:)]*$" % UNIT, re.I)
SENTENCE = re.compile(r"\b(?:is|are|was|were|shown|measured|use|used|that|which|where|when|will|can|has|have)\b", re.I)

CLASSIFY_SYSTEM = """You triage text labels read off geography and earth-science diagrams, for an atlas of geography and earth science.
For each numbered label you get the diagram id and a few other labels from the same diagram as context.
Decide:
- TEXT: not a concept an atlas would have an entry for (caption fragment, instruction, value, unit, key letter, generic word, a tool or test item used only inside this figure, a person or place name that is not a geographic concept).
- CONCEPT: a geographic or earth-science concept, term, feature, process, material, mineral, rock, organism group, unit of time, instrument or method that deserves its own atlas entry.
For CONCEPT give the canonical English name (Wikipedia style title: singular, sentence case unless a proper name) and the best parent branch id from this list:
%s
Output one line per label and nothing else: no preamble, no markdown, no reasoning, no blank lines, no repeated labels.
1|TEXT
2|CONCEPT|Canonical name|cat-geo"""


def norm(s):
    return A.norm(s)


def is_nonterm(t):
    t = t.strip()
    if len(t) < 3 or len(t) > 60 or len(t.split()) > 6:
        return "length"
    if NUMERIC.match(t) or not re.search(r"[A-Za-z]{3}", t):
        return "numeric"
    if re.search(r"[.!?]$", t) and len(t.split()) > 2:
        return "sentence"
    if len(t.split()) > 3 and SENTENCE.search(t):
        return "sentence"
    if re.search(r"\d", t) and len(re.sub(r"[^A-Za-z]", "", t)) < 5:
        return "numeric"
    return None


def best(key, pool):
    """exact normalised hit, else the closest name at or above FUZZY; pool = {norm name: (id, name)}"""
    if key in pool:
        return pool[key], 1.0
    m = difflib.get_close_matches(key, pool, n=1, cutoff=FUZZY)
    return (pool[m[0]], round(difflib.SequenceMatcher(None, key, m[0]).ratio(), 3)) if m else (None, 0)


def pools():
    core = {}
    for cid, c in A.Core().concepts.items():
        for n in [c["label"]["en"]] + [x for x in c.get("aliases", []) if isinstance(x, str) and x.isascii()]:
            core.setdefault(norm(n), (cid, c["label"]["en"]))
    disc = {}
    if DISCOVERY.exists():
        for c in A.read_json(DISCOVERY)["candidates"]:
            disc.setdefault(norm(c["label"]["en"]), ("discovery", c["label"]["en"]))
    return core, disc


def collect(matches):
    """unique unlinked labels with count, diagrams and a few sibling labels for context"""
    terms = collections.OrderedDict()
    for row in matches:
        sibs = [p["text"] for p in row["parts"] if len(p["text"]) > 2][:14]
        for p in row["parts"]:
            if p.get("concept"):
                continue
            t = " ".join(p["text"].split())
            k = norm(t) or t.lower()
            e = terms.setdefault(k, {"text": t, "variants": collections.Counter(), "count": 0, "diagrams": [], "context": sibs})
            e["variants"][t] += 1
            e["count"] += 1
            if row["key"] not in e["diagrams"]:
                e["diagrams"].append(row["key"])
    for e in terms.values():
        e["text"] = e["variants"].most_common(1)[0][0]
        e["variants"] = sorted(e["variants"])
    return terms


def prepare(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    terms = collect(A.jsonl(Path(a.matches)))
    core, disc = pools()
    res = {"dropped": [], "core_match": [], "queued": [], "todo": []}
    for k, e in terms.items():
        why = is_nonterm(e["text"])
        if why:
            res["dropped"].append(dict(e, reason=why)); continue
        hit, r = best(k, core)
        if hit:
            res["core_match"].append(dict(e, concept=hit[0], concept_name=hit[1], ratio=r)); continue
        hit, r = best(k, disc)
        if hit:
            res["queued"].append(dict(e, discovery_name=hit[1], ratio=r)); continue
        res["todo"].append(e)
    (out / "prepared.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print("unique unlinked labels %d: dropped %d, near Core name %d, already in discovery list %d, for Haiku %d" % (
        len(terms), *(len(res[k]) for k in ("dropped", "core_match", "queued", "todo"))))


def parse(text, n):
    got = {}
    for line in (text or "").splitlines():
        line = re.sub(r"^[\s>*`#-]*(\d+)[.):]?\s*\|", r"\1|", line.replace("**", "").strip())
        p = [x.strip(" `") for x in line.split("|")]
        if len(p) >= 2 and p[0].isdigit() and 1 <= int(p[0]) <= n:
            kind = p[1].upper()
            if kind == "TEXT":
                got[int(p[0])] = {"kind": "TEXT"}
            elif kind == "CONCEPT" and len(p) >= 4 and p[2]:
                got[int(p[0])] = {"kind": "CONCEPT", "name": p[2], "parent": p[3]}
    return got


def classify(a):
    out = Path(a.out)
    A.CAP = a.cap
    todo = A.read_json(out / "prepared.json")["todo"]
    done = {json.loads(l)["key"] for l in (out / "classified.jsonl").open()} if (out / "classified.jsonl").exists() else set()
    cats = [c["id"] + " " + c["label"] for c in A.read_json(A.DATA / "categories.json")]
    system = CLASSIFY_SYSTEM % "\n".join(cats)
    valid = {c.split()[0] for c in cats}
    todo = [e for e in todo if norm(e["text"]) not in done]
    if a.limit:
        todo = todo[:a.limit * BATCH]
    for i in range(0, len(todo), BATCH):
        chunk = todo[i:i + BATCH]
        lines = ["%d|%s|diagram %s|with: %s" % (j, e["text"], e["diagrams"][0], "; ".join(c for c in e["context"] if c != e["text"])[:160])
                 for j, e in enumerate(chunk, 1)]
        text = A.ask(out, system, "\n".join(lines), sum(len(l) for l in lines) // 3 + len(system) // 3, a.dry_run, max_out=BATCH * 80)
        if text is None:
            continue
        A.append(out / "raw.jsonl", {"first": chunk[0]["text"], "n": len(chunk), "text": text})
        got = parse(text, len(chunk))
        for j, e in enumerate(chunk, 1):
            g = got.get(j)
            if g is None:
                continue  # unanswered: stays in the todo list for the next run
            if g["kind"] == "CONCEPT" and g["parent"] not in valid:
                g["parent"] = None
            A.append(out / "classified.jsonl", dict(g, key=norm(e["text"]), text=e["text"]))
        print("batch %d/%d  answered %d/%d  spent $%.3f" % (i // BATCH + 1, -(-len(todo) // BATCH), len(got), len(chunk), A.spent(out)))


def report(a):
    out = Path(a.out)
    prep = A.read_json(out / "prepared.json")
    by_key = {norm(e["text"]): e for e in prep["todo"]}
    core, disc = pools()
    cls = {r["key"]: r for r in A.jsonl(out / "classified.jsonl")}
    cands, plain, dup_core, dup_disc = {}, [], [], []
    for k, r in cls.items():
        e = by_key.get(k)
        if not e:
            continue
        if r["kind"] == "TEXT":
            plain.append(e["text"]); continue
        nk = norm(r["name"])
        hit, _ = best(nk, core)
        if hit:
            dup_core.append({"text": e["text"], "name": r["name"], "concept": hit[0]}); continue
        hit, _ = best(nk, disc)
        if hit:
            dup_disc.append({"text": e["text"], "name": r["name"]}); continue
        c = cands.setdefault(nk, {"name": r["name"], "parent": r["parent"], "variants": set(), "count": 0, "diagrams": set()})
        c["variants"].update(e["variants"]); c["count"] += e["count"]; c["diagrams"].update(e["diagrams"])
        c["parent"] = c["parent"] or r["parent"]
    rows = sorted(({"name": c["name"], "parent": c["parent"], "count": c["count"], "variants": sorted(c["variants"]),
                    "diagrams": sorted(c["diagrams"])} for c in cands.values()), key=lambda c: (-len(c["diagrams"]), -c["count"], c["name"]))
    unanswered = [e["text"] for k, e in by_key.items() if k not in cls]
    (out / "candidates.json").write_text(json.dumps({
        "schema": "diagram-label-gaps/1", "status": "candidate_not_ingested", "note": "model-proposed, unreviewed; for the sourced concept fill",
        "counts": {"candidates": len(rows), "plain_text": len(plain), "already_core": len(dup_core), "already_discovery": len(dup_disc),
                   "unanswered": len(unanswered)},
        "candidates": rows, "already_core": dup_core, "already_discovery": dup_disc}, indent=1, ensure_ascii=False))
    bycat = collections.Counter(r["parent"] or "(none)" for r in rows)
    md = ["# Diagram label gaps (candidates, not ingested)\n",
          "Source: unlinked labels of %d diagrams (annotate/matches.jsonl).\n" % len({d for e in by_key.values() for d in e["diagrams"]}),
          "| Stage | Unique labels |\n|---|---|",
          "| Dropped as non-terms (numbers, units, sentences) | %d |" % len(prep["dropped"]),
          "| Near-identical to a Core name/alias | %d |" % len(prep["core_match"]),
          "| Already in the missing-concepts discovery list | %d |" % len(prep["queued"]),
          "| Sent to Haiku | %d |" % len(prep["todo"]),
          "| Haiku: plain text | %d |" % len(plain),
          "| Haiku: concept already in Core after naming | %d |" % len(dup_core),
          "| Haiku: concept already in discovery list | %d |" % len(dup_disc),
          "| **New concept candidates (deduped)** | **%d** |" % len(rows),
          "| Unanswered (rerun classify) | %d |\n" % len(unanswered),
          "Spent: $%.3f\n" % A.spent(out), "## By parent branch\n"] + ["- %s: %d" % kv for kv in bycat.most_common()] + \
         ["\n## Most widespread (first 40)\n"] + ["- %s (%s) x%d in %d diagram(s): %s" % (r["name"], r["parent"], r["count"], len(r["diagrams"]), ", ".join(r["diagrams"][:3])) for r in rows[:40]]
    (out / "SUMMARY.md").write_text("\n".join(md) + "\n")
    print("\n".join(md[:16]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["prepare", "classify", "report", "run"])
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--matches", default=str(ROOT / "03_Atlas_Core/visuals/annotate/matches.jsonl"))
    ap.add_argument("--cap", type=float, default=3.0)
    ap.add_argument("--limit", type=int, default=0, help="max batches")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    steps = ["prepare", "classify", "report"] if a.step == "run" else [a.step]
    if a.step == "run" and (Path(a.out) / "prepared.json").exists():
        steps = steps[1:]  # resume: keep the earlier preparation and answers
    try:
        for s in steps:
            {"prepare": prepare, "classify": classify, "report": report}[s](a)
    except BaseException:
        if a.step == "run" and (Path(a.out) / "classified.jsonl").exists():
            report(a)  # partial results are still written
        raise


if __name__ == "__main__":
    main()
