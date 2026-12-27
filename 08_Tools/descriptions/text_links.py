"""Build concept-to-concept links inside description text. Deterministic, no model calls.

Writes 03_Atlas_Core/text_links/description-links.json:
  {"schema": "tgeo-text-links-0.1", "links": {concept_id: {"h": text hash, "l": [[start, end, target_id], ...]}}}
Offsets index description.en as stored, so the sourced text is never altered. These links are reading aids only;
they are separate from the typed relationships in Core. Rules:
  * longest match first, first mention of each target only, never the concept itself;
  * whole terms only: a link never starts or ends inside a hyphenated word, and hyphenation does not matter
    ("non-renewable resources" is Nonrenewable resource, not "renewable resources");
  * a shared last word counts as a mention: in "renewable or non-renewable resources", "renewable" links too;
  * provisional search synonyms (ingestion/aliases/alias-provenance.json) are not used for links;
  * a name that fits one concept is linked when it has two or more words, or when the target is near the source
    (a typed relationship within two steps, or the same or a sibling heading);
  * a name that fits several concepts is linked only when exactly one of them is near the source;
  * a single word that is not near is linked when the surrounding description reads like the target (context score);
  * the name left after dropping a discipline word is the subject matter, not the discipline: "population" is not
    Population geography;
  * words with a special sense ("size" as an image interpretation element, "community" in ecology) need a cue for
    that sense in the description, whether the target is near or not.
The context score is the TF-IDF cosine between the source description and the target's profile (its label,
description, headings, siblings and related concepts), with the linked word itself left out of both.
Usage: text_links.py build | check | sample N
"""
import json, math, re, sys, zlib
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "03_Atlas_Core" / "data"
OUT = ROOT / "03_Atlas_Core" / "text_links" / "description-links.json"
SCHEMA = "tgeo-text-links-0.1"
SYNONYMS = ROOT / "03_Atlas_Core" / "ingestion" / "aliases" / "alias-provenance.json"
PREFIXES = r"(non|semi|sub|inter|anti|post|pre|multi|micro|macro)"
MIN_LEN = 4
HOPS = 2
# Lowest context score that links a single word to a concept that is not near. Set by reading sampled links.
MIN_CONTEXT = 0.15
DISCIPLINE_WORDS = {"geography", "studies", "science"}
# Target label -> what the description must mention before a single word is read in that sense.
SENSE_CUES = {
    "(interpretation element)": r"(?=.*\binterpret)(?=.*\b(imagery|images?|photo))",
    "Community (ecology)": r"\b(species|organisms?|ecolog\w*|ecosystems?|biosphere|habitats?)\b",
    "Disturbance (ecology)": r"\b(ecolog\w*|ecosystems?|succession|species|vegetation)\b",
    "Aspect (geography)": r"\b(slopes?|terrain|elevation)\b",
    "Front (oceanography)": r"\b(ocean\w*|sea|marine|salinity)\b",
    "Matrix (geology)": r"\b(rocks?|clasts?|grains?|crystals?|deposits?)\b",
}
STOPWORDS = frozenset("the a an of and or in on to is are by with for as at from that which it its this these such can may be "
                      "also not other than into between they their has have was were more most one used use called often "
                      "when where both some each over under through".split())


def load(name):
    return json.loads((DATA / (name + ".json")).read_text(encoding="utf-8"))


def text_hash(text):
    return format(zlib.crc32(text.encode("utf-8")), "08x")


def names_of(concept, synonyms=frozenset()):
    out = set()
    label = (concept.get("label") or {}).get("en") or ""
    for raw in [label] + [a for a in concept.get("aliases") or [] if (concept["id"], a.lower()) not in synonyms]:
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


def tokens(text):
    out = []
    for w in re.findall(r"[a-z]{3,}", text.lower()):
        if w not in STOPWORDS:
            out.append(w[:-3] + "y" if len(w) > 4 and w.endswith("ies") else w[:-1] if len(w) > 4 and w.endswith("s") else w)
    return out


def discipline_short_names(concepts):
    """(concept id, name) pairs where the name is a label minus its discipline word."""
    out = set()
    for c in concepts:
        words = ((c.get("label") or {}).get("en") or "").lower().split()
        if len(words) > 1 and words[-1] in DISCIPLINE_WORDS:
            out.add((c["id"], " ".join(words[:-1])))
    return out


def sense_fits(label, text):
    for marker, cue in SENSE_CUES.items():
        if label == marker or (marker.startswith("(") and label.endswith(marker)):
            return bool(re.search(cue, text, re.I | re.S))
    return True


class Context:
    """How much a description reads like a target concept. Plain TF-IDF, so every run scores the same."""

    def __init__(self, concepts, relationships=(), headings=()):
        self.concept = {c["id"]: c for c in concepts}
        self.label = {c["id"]: (c.get("label") or {}).get("en") or "" for c in concepts}
        self.text = {c["id"]: (c.get("description") or {}).get("en") or "" for c in concepts}
        self.docs = {i: Counter(tokens(self.label[i] + " " + self.text[i])) for i in self.concept}
        self.df = Counter(w for d in self.docs.values() for w in d)
        self.adj, self.siblings = neighbourhood(concepts, relationships, headings)
        self.heading = {h["id"]: h["label"]["en"] for h in headings}
        self.parents = defaultdict(list)
        for h in headings:
            for m in h.get("members", []):
                self.parents[m].append(h["id"])
            if h.get("parent"):
                self.parents[h["id"]].append(h["parent"])
        self.profiles, self.sources = {}, {}

    def vector(self, counts):
        v = {w: (1 + math.log(n)) * math.log(len(self.docs) / (1 + self.df[w])) for w, n in counts.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1
        return {w: x / norm for w, x in v.items()}

    def profile(self, t):
        if t not in self.profiles:
            path, at = [], t
            while self.parents.get(at) and len(path) < 3:
                at = self.parents[at][0]
                path.append(self.heading.get(at) or self.label.get(at, ""))
            related = sorted(self.siblings.get(t, ())) + sorted(self.adj.get(t, ()))[:30]
            text = " ".join([self.label[t]] * 3 + [self.text[t], self.concept[t].get("summary") or ""]
                            + path + [self.label[x] for x in related if x in self.label])
            self.profiles[t] = self.vector(Counter(tokens(text)))
        return self.profiles[t]

    def score(self, source, target, word):
        drop = set(tokens(word))
        if (source, word) not in self.sources:
            self.sources[source, word] = self.vector({w: n for w, n in self.docs[source].items() if w not in drop})
        v = {w: x for w, x in self.profile(target).items() if w not in drop}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1
        return sum(x * v.get(w, 0) for w, x in self.sources[source, word].items()) / norm


def key_of(term):
    return re.sub(r"[ \-]", "", term.lower())


def plurals(name):
    out = [name, name + "s", name + "es"]
    if re.search(r"[^aeiou]y$", name):
        out.append(name[:-1] + "ies")
    return out


def pattern_of(name):
    """The name as a regex: a space may be a hyphen, a hyphen (or a prefix join) may be absent."""
    parts = re.split(r"([ \-])", re.sub(r"\b" + PREFIXES + r"(?=[a-z]{3})", r"\1-", name))
    return "".join("[ -]" if p == " " else "[ -]?" if p == "-" else re.escape(p) for p in parts)


def matcher(concepts, synonyms=frozenset()):
    """-> (regex over every name, matched key -> target ids, matched key -> name)"""
    by_key, name_of, forms = defaultdict(set), {}, set()
    for c in concepts:
        for n in names_of(c, synonyms):
            for form in plurals(n):
                by_key[key_of(form)].add(c["id"]); name_of.setdefault(key_of(form), n); forms.add(form)
    alternatives = "|".join(pattern_of(f) for f in sorted(forms, key=lambda f: (-len(f), f)))
    # a hyphen joins a word, so a term may neither start after one nor stop before one
    pattern = re.compile(r"(?<![A-Za-z0-9])(?<![A-Za-z0-9]-)(?:" + alternatives + r")(?![A-Za-z0-9]|-[A-Za-z0-9])", re.I)
    return pattern, by_key, name_of


def shared_head(text, start, term, by_key):
    """Earlier items of "A or B head" / "A, B and C head" that stand for "A head": [(start, end, key)]."""
    words = term.split()
    out = []
    if len(words) < 2:
        return out
    head, at, joiner = words[-1], start, r"(?:,? and |,? or | and/or )"
    while True:
        m = re.search(r"(?<![A-Za-z0-9-])([A-Za-z][A-Za-z-]+)" + joiner + "$", text[:at])
        # "climate and climate change" is not a shared word: the earlier item stands on its own
        if not m or m.group(1).lower() == words[0].lower() or key_of(m.group(1) + head) not in by_key:
            return out
        out.append((m.start(1), m.end(1), key_of(m.group(1) + head)))
        at, joiner = m.start(1), ", "


def find_links(cid, text, pattern, by_key, name_of, near, context=None):
    spans = []  # (start, end, key); shared-head items win over a looser one-word match on the same letters
    heads = []
    for m in pattern.finditer(text):
        key = key_of(m.group(0))
        spans.append((m.start(), m.end(), key))
        heads += shared_head(text, m.start(), m.group(0), by_key)
    spans = heads + [x for x in spans if not any(x[0] < e and s < x[1] for s, e, _ in heads)]
    used, found, last = {cid}, [], 0
    for start, end, key in sorted(spans):
        targets = by_key[key] - {cid}
        if start < last or not targets:
            continue
        close = targets & near
        single = " " not in name_of[key] and "-" not in name_of[key] and (start, end, key) not in heads
        if len(targets) == 1:
            t = next(iter(targets))
        elif len(close) == 1:
            t = next(iter(close))
        else:
            continue
        if single and context:
            if not sense_fits(context.label[t], text):
                continue
            if t not in near and context.score(cid, t, text[start:end]) < MIN_CONTEXT:
                continue
        elif single and t not in near:
            continue
        if t in used:
            continue
        used.add(t); found.append([start, end, t]); last = end
    return found


def build():
    concepts = load("concepts"); rel = load("relationships"); heads = load("headings")
    adj, sib = neighbourhood(concepts, rel, heads)
    synonyms = {(a["concept"], a["alias"].lower()) for a in json.loads(SYNONYMS.read_text(encoding="utf-8"))["aliases"]}
    pattern, by_key, name_of = matcher(concepts, synonyms | discipline_short_names(concepts))
    context = Context(concepts, rel, heads)
    links = {}
    for c in concepts:
        text = (c.get("description") or {}).get("en")
        if not text:
            continue
        found = find_links(c["id"], text, pattern, by_key, name_of, near_set(c["id"], adj, sib), context)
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
            assert not re.search(r"[A-Za-z0-9]-?$", text[:s]) and not re.match(r"-?[A-Za-z0-9]", text[e:]), f"{cid}: partial term {text[s:e]!r}"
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
