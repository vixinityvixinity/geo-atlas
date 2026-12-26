"""Build concept-to-concept links inside description text. Deterministic, no model calls.

Writes 03_Atlas_Core/text_links/description-links.json:
  {"schema": "tgeo-text-links-0.1", "links": {concept_id: {"h": text hash, "l": [[start, end, target_id], ...]}}}
Offsets index description.en as stored, so the sourced text is never altered. These links are reading aids only;
they are separate from the typed relationships in Core. Rules:
  * longest match first, first mention of each target only, never the concept itself;
  * a name that fits one concept is linked when it has two or more words, or when the target is near the source
    (a typed relationship within two steps, or the same or a sibling heading);
  * a name that fits several concepts is linked only when exactly one of them is near the source;
  * single common words that are not near stay unlinked.
Usage: text_links.py build | check | sample N
"""
import hashlib, json, re, sys, zlib
from collections import defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "03_Atlas_Core" / "data"
OUT = ROOT / "03_Atlas_Core" / "text_links" / "description-links.json"
SCHEMA = "tgeo-text-links-0.1"
MIN_LEN = 4
# Words that name a concept but are ordinary English elsewhere: linked only when near, never as a loose match.
HOPS = 2


def load(name):
    return json.loads((DATA / (name + ".json")).read_text(encoding="utf-8"))


def text_hash(text):
    return format(zlib.crc32(text.encode("utf-8")), "08x")


def names_of(concept):
    out = set()
    label = (concept.get("label") or {}).get("en") or ""
    for raw in [label] + list(concept.get("aliases") or []):
        raw = re.sub(r"\s*\([^)]*\)", "", raw).strip()
        if not raw or not re.fullmatch(r"[A-Za-z][A-Za-z0-9 '\-/]*", raw) or len(raw) < MIN_LEN:
            continue
        out.add(raw.lower())
    return out


def neighbourhood(concepts, relationships, headings):
    adj = defaultdict(set)
    for r in relationships:
        adj[r["from"]].add(r["to"]); adj[r["to"]].add(r["from"])
    head_of = defaultdict(set)  # concept -> heading ids
    parent = {h["id"]: h.get("parent") for h in headings}
    for h in headings:
        for m in h.get("members", []):
            head_of[m].add(h["id"])
    # a heading that is itself a concept id (parent) links its members
    siblings = defaultdict(set)
    for h in headings:
        group = set(h.get("members", [])) | ({h["parent"]} if h.get("parent") else set())
        for m in group:
            siblings[m] |= group - {m}
    return adj, siblings


def near_set(src, adj, siblings):
    seen = {src}; frontier = {src}
    for _ in range(HOPS):
        nxt = set()
        for x in frontier:
            nxt |= adj.get(x, set())
        frontier = nxt - seen; seen |= nxt
    return (seen | siblings.get(src, set())) - {src}


def build():
    concepts = load("concepts"); rel = load("relationships"); heads = load("headings")
    adj, sib = neighbourhood(concepts, rel, heads)
    by_name = defaultdict(set)
    for c in concepts:
        for n in names_of(c):
            by_name[n].add(c["id"])
    # longest names first; one alternation regex over all names
    names = sorted(by_name, key=lambda n: (-len(n), n))
    pattern = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(re.escape(n) for n in names) + r")(?:s|es)?(?![A-Za-z0-9])", re.I)
    links = {}
    for c in concepts:
        text = (c.get("description") or {}).get("en")
        if not text:
            continue
        near = near_set(c["id"], adj, sib)
        taken, used, found = [], {c["id"]}, []
        for m in pattern.finditer(text):
            name = m.group(1).lower(); targets = by_name[name] - {c["id"]}
            if not targets:
                continue
            close = targets & near
            if len(targets) == 1:
                t = next(iter(targets))
                if not (" " in name or "-" in name or t in near):
                    continue
            elif len(close) == 1:
                t = next(iter(close))
            else:
                continue
            if t in used:
                continue
            used.add(t); found.append([m.start(), m.end(), t])
        if found:
            links[c["id"]] = {"h": text_hash(text), "l": found}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"schema": SCHEMA, "links": links}, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    total = sum(len(v["l"]) for v in links.values())
    print(f"{len(links)} concepts with links, {total} links, {OUT.stat().st_size // 1024} KB")


def check():
    data = json.loads(OUT.read_text(encoding="utf-8"))
    concepts = {c["id"]: c for c in load("concepts")}
    for cid, v in data["links"].items():
        text = concepts[cid]["description"]["en"]
        assert text_hash(text) == v["h"], f"{cid}: description changed, rebuild"
        last = -1
        for s, e, t in v["l"]:
            assert s >= last and e <= len(text) and t in concepts and t != cid, (cid, s, e, t)
            last = e
    print("ok", len(data["links"]))


def sample(n):
    import random
    data = json.loads(OUT.read_text(encoding="utf-8")); concepts = {c["id"]: c for c in load("concepts")}
    rnd = random.Random(7); items = [(cid, l) for cid, v in data["links"].items() for l in v["l"]]
    for cid, (s, e, t) in rnd.sample(items, min(n, len(items))):
        text = concepts[cid]["description"]["en"]
        print(f"{concepts[cid]['label']['en']} :: …{text[max(0, s - 50):s]}[[{text[s:e]}]]{text[e:e + 30]}…  => {concepts[t]['label']['en']} ({t})")


if __name__ == "__main__":
    {"build": build, "check": check, "sample": lambda: sample(int(sys.argv[2]))}[sys.argv[1]]()
