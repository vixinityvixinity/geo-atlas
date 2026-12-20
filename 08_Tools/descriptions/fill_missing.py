"""Describe the Core concepts that still have no description, and draft scope notes for navigation headings.

  python fill_missing.py audit            # deterministic count, no model, no network (writes audit.json)
  python fill_missing.py run              # Wikipedia (serial) + Sonnet draft + Haiku sentence check; resumable
  python fill_missing.py scope            # Haiku one-line scope notes for headings (proposals only)
  python fill_missing.py retry            # the concepts that failed in `run`, with hand-picked Wikipedia titles (retry_hints.json)
  python fill_missing.py retry2           # round 2 (retry_hints2.json): the 3 still undescribed after retry
  python fill_missing.py apply [--check]  # deterministic: write passed descriptions into concepts.json

Needs ANTHROPIC_API_KEY for run/scope (read from the Windows user environment if unset). Spend is capped at CAP
dollars across restarts (usage.jsonl). Sentences may cite only textbook claims (core_claim) or a Wikipedia revision.
Every written description is provisional (status model_drafted_source_checked_provisional). English only.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "03_Atlas_Core" / "data"
OUT = ROOT / "03_Atlas_Core" / "proposals" / "descriptions-missing"
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
PRICES = {HAIKU: (0.10, 0.50), SONNET: (2.0, 10.0)}  # $/M tokens in, out
CAP = float(os.environ.get("TGEO_CAP") or 2.0)
BATCH = 5
AGENT = "TGeoAtlas-descriptions/1.0"
# Passed the sentence check but describes the wrong thing (checked by hand)
EXCLUDE = {"G000073": "describes von Thünen the economist, not his land-use model"}

DRAFT = """You write short English definitions for a geography atlas (Thai Geography Olympiad and beyond).
For each concept you get its label, type, parent heading and numbered sources: textbook claims (ids like C000123 or
HUM-01-p0023-c01) and Wikipedia intros (id WEN). Write 1-3 plain sentences that say what the concept IS, using only
what the sources state. Every sentence must cite the source ids it relies on. If no source describes this concept in the
sense of this atlas (another meaning of the word, a much narrower or broader subject, only incidental mentions), return
an empty list; never guess and never add outside knowledge.
Reply with one JSON object only: {"<concept id>": [{"s": "sentence", "src": ["WEN"]}, ...], ...}"""

CHECK = """You verify geography description sentences against their cited source text.
A sentence passes only if every statement in it is stated by, or directly follows from, its cited sources, it is not
garbled, not scientifically wrong, and the source is about the same sense of the term.
Output exactly one line per sentence, nothing else:
key|OK
key|NO|reason in at most 12 words"""

SCOPE = """Each item is a navigation heading of a geography atlas with its member concepts. Write one neutral scope note
(max 25 words, English) saying what the heading groups. Use only the heading and member labels; add no facts beyond
naming the subject area. Output one line per item, nothing else: id|scope note"""


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def lines(name):
    p = OUT / name
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def append(name, row):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def spent():
    return sum(u["cost"] for u in lines("usage.jsonl"))


def has_description(c):
    d = c.get("description")
    return bool(d.get("en")) if isinstance(d, dict) else bool(d) or bool(c.get("description_findings"))


def missing(concepts):
    return [c for c in concepts if not has_description(c)]


# ---------- audit ----------
def audit():
    concepts, heads = read(DATA / "concepts.json"), read(DATA / "headings.json")
    claims = {c["id"]: c for c in read(DATA / "claims.json")}
    miss = missing(concepts)
    usable = lambda c: [i for i in c.get("claims", []) if i in claims and claims[i].get("status") != "flagged"]
    res = {
        "concepts_total": len(concepts),
        "concepts_missing": len(miss),
        "missing_by_origin": count(c.get("record_origin") for c in miss),
        "missing_with_usable_claim": sum(1 for c in miss if usable(c)),
        "missing_with_summary_only": sum(1 for c in miss if c.get("summary")),
        "missing_with_nothing": [c["id"] for c in miss if not usable(c) and not c.get("summary")],
        "headings_total": len(heads),
        "headings_without_scope_note": sum(1 for h in heads if not (h.get("description") or h.get("scope_note"))),
        "missing_ids": [c["id"] for c in miss],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "audit.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "missing_ids"}, ensure_ascii=False, indent=1))


def count(it):
    out = {}
    for x in it:
        out[x] = out.get(x, 0) + 1
    return out


# ---------- network ----------
def http(url, body=None, headers=None, tries=5):
    data = json.dumps(body).encode() if body is not None else None
    h = {"User-Agent": AGENT, "Content-Type": "application/json", **(headers or {})}
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=300) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (408, 429, 500, 502, 503, 529) or i == tries - 1:
                raise RuntimeError("HTTP %s %s" % (e.code, url.split("?")[0]))
            time.sleep(int(e.headers.get("retry-after") or 0) or 5 * (i + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if i == tries - 1:
                raise
            time.sleep(10 * (i + 1))


def wiki_query(**q):
    q.update(action="query", format="json", formatversion=2)
    j = http("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(q))
    time.sleep(0.6)  # serial fetching only: Wikipedia rate-limits parallel requests
    return j.get("query", {})


def bare(s):
    return re.sub(r"\s*\([^)]*\)", "", s or "").strip()


def wiki_source(label, aliases):
    """Intro of the first non-disambiguation article that matches the label (exact title, then search)."""
    titles = []
    for t in [label, bare(label)] + list(aliases or []):
        if t and t not in titles:
            titles.append(t)
    cands = titles[:3]
    s = wiki_query(list="search", srsearch=bare(label) + " geography", srlimit=2).get("search", [])
    cands += [x["title"] for x in s if x["title"] not in cands]
    for t in cands:
        q = wiki_query(titles=t, prop="extracts|revisions|pageprops", exintro=1, explaintext=1, rvprop="ids", redirects=1)
        p = (q.get("pages") or [{}])[0]
        text = (p.get("extract") or "").strip()
        if p.get("missing") or "disambiguation" in p.get("pageprops", {}) or len(text) < 80:
            continue
        rev = p["revisions"][0]["revid"]
        return {"kind": "wikipedia_revision", "title": p["title"], "text": text[:1800], "revision": rev,
                "license": "CC BY-SA 4.0", "url": "https://en.wikipedia.org/w/index.php?oldid=%s" % rev}
    return None


def wiki_titles(titles, keys):
    """Intro plus up to 3 keyword paragraphs of each named article (no search); ids W1, W2, ..."""
    out = {}
    for t in titles:
        q = wiki_query(titles=t, prop="extracts|revisions|pageprops", explaintext=1, rvprop="ids", redirects=1)
        p = (q.get("pages") or [{}])[0]
        text = (p.get("extract") or "").strip()
        if p.get("missing") or "disambiguation" in p.get("pageprops", {}) or len(text) < 80:
            continue
        paras = [x.strip() for x in text.split("\n") if len(x.strip()) > 60 and not x.startswith("=")]
        low = [k.lower() for k in keys if k]
        hits = [x for x in paras[1:] if any(k in x.lower() for k in low)][:3]
        body = paras[0][:1500] + "".join("\n" + x[:600] for x in hits)
        rev = p["revisions"][0]["revid"]
        out["W%d" % (len(out) + 1)] = {"kind": "wikipedia_revision", "title": p["title"], "text": body[:2800],
                                       "revision": rev, "license": "CC BY-SA 4.0",
                                       "url": "https://en.wikipedia.org/w/index.php?oldid=%s" % rev}
    return out


def api_key():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            os.environ["ANTHROPIC_API_KEY"] = winreg.QueryValueEx(k, "ANTHROPIC_API_KEY")[0]


def ask(model, system, content, max_out=4000):
    pin, pout = PRICES[model]
    worst = (len(content) + len(system)) / 1.4 * pin / 1e6 + max_out * pout / 1e6
    if spent() + worst > CAP:
        raise SystemExit("API cap reached: spent $%.3f of $%.2f" % (spent(), CAP))
    j = http("https://api.anthropic.com/v1/messages",
             {"model": model, "max_tokens": max_out, "system": system, "messages": [{"role": "user", "content": content}]},
             {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
    u = j.get("usage", {})
    tin = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
    append("usage.jsonl", {"model": model, "in": tin, "out": u.get("output_tokens", 0),
                           "cost": (tin * pin + u.get("output_tokens", 0) * pout) / 1e6})
    return "".join(b.get("text", "") for b in j["content"] if b.get("type") == "text")


# ---------- run ----------
def parent_labels(heads):
    out = {}
    for h in heads:
        for m in h.get("members", []):
            out.setdefault(m, h["label"]["en"])
    return out


def pack(c, claims, parents, search=True):
    srcs = {}
    for i in c.get("claims", []):
        cl = claims.get(i)
        if cl and cl.get("status") != "flagged" and cl.get("statement"):
            srcs[i] = {"kind": "core_claim", "claim_id": i, "text": cl["statement"]}
    w = wiki_source(c["label"]["en"], c.get("aliases")) if search else None
    if w:
        srcs["WEN"] = w
    return srcs


def block(c, srcs, parents, sense=None):
    t = "## %s | %s | type %s | parent: %s\n" % (c["id"], c["label"]["en"], c.get("type"), parents.get(c["id"], "-"))
    if sense:
        t += "Intended sense in this atlas: %s\n" % sense
    for k, v in srcs.items():
        t += "[%s] %s\n" % (k, v["text"])
    return t


def parse_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0)) if m else {}


def run(retry=0):
    api_key()
    concepts = read(DATA / "concepts.json")
    claims = {c["id"]: c for c in read(DATA / "claims.json")}
    parents = parent_labels(read(DATA / "headings.json"))
    hints = read(OUT / ("retry_hints.json" if retry == 1 else "retry_hints%d.json" % retry)) if retry else {}
    if retry:
        failed = {r["concept_id"] for r in lines("results.jsonl") if not r["passed"]}
        retried = {r["concept_id"] for r in lines("results.jsonl") if (r.get("retry") or 0) >= retry}
        todo = [c for c in concepts if c["id"] in hints and c["id"] in failed and c["id"] not in retried and not has_description(c)]
    else:
        done = {r["concept_id"] for r in lines("results.jsonl")}
        todo = [c for c in missing(concepts) if c["id"] not in done]
    print("to do:", len(todo))
    for i in range(0, len(todo), BATCH):
        group = todo[i:i + BATCH]
        packs = {}
        for c in group:
            if retry:
                packs[c["id"]] = pack(c, claims, parents, search=False)
                packs[c["id"]].update(wiki_titles(hints[c["id"]]["titles"], ([] if hints[c["id"]].get("only_keys") else c["label"]["en"].lower().split()) + hints[c["id"]].get("keys", [])))
            else:
                packs[c["id"]] = pack(c, claims, parents)
        draft = parse_json(ask(SONNET, DRAFT, "\n".join(block(c, packs[c["id"]], parents, hints.get(c["id"], {}).get("sense")) for c in group)))
        checks = {}
        items = []
        for c in group:
            for n, s in enumerate(draft.get(c["id"]) or []):
                s["src"] = [k for k in s.get("src", []) if k in packs[c["id"]]]
                key = "%s.en%d" % (c["id"], n)
                if not s["src"]:
                    checks[key] = (False, "no valid citation")
                    continue
                items.append((key, s, packs[c["id"]]))
        if items:
            body = "\n\n".join("%s\nSentence: %s\nSources:\n%s" % (k, s["s"], "\n".join(
                "[%s] %s" % (x, p[x]["text"]) for x in s["src"])) for k, s, p in items)
            for l in ask(HAIKU, CHECK, body, 2000).splitlines():
                m = re.match(r"\s*(G\d+\.en\d)\W*\|\s*\**(OK|NO)\b\**\s*\|?(.*)", l)
                if m:
                    checks[m.group(1)] = (m.group(2) == "OK", m.group(3).strip())
        for c in group:
            sents = draft.get(c["id"]) or []
            ok = bool(sents) and all(checks.get("%s.en%d" % (c["id"], n), (False,))[0] for n in range(len(sents)))
            kept = [s for n, s in enumerate(sents) if checks.get("%s.en%d" % (c["id"], n), (False,))[0]]
            src = {k: {x: v[x] for x in v if x != "text"} for k, v in packs[c["id"]].items()}
            append("results.jsonl", {
                "concept_id": c["id"], "label": c["label"]["en"], "passed": ok, "sentences": sents,
                "kept_sentences": kept, "checks": {k: v for k, v in checks.items() if k.startswith(c["id"] + ".")},
                "sources": src, "had_sources": sorted(packs[c["id"]]), "retry": int(retry)})
        print("%d/%d done, $%.3f" % (min(i + BATCH, len(todo)), len(todo), spent()), flush=True)
    report()


def report():
    res = {r["concept_id"]: r for r in lines("results.jsonl")}  # a later (retry) row replaces the first
    ok = [r for r in res.values() if r["passed"]]
    no_src = [r for r in res.values() if not r["had_sources"]]
    out = ["# Descriptions for concepts that had none", "",
           "- Processed: %d, passed: %d, not described: %d (no source at all: %d)" % (
               len(res), len(ok), len(res) - len(ok), len(no_src)),
           "- API spend: $%.3f of $%.2f" % (spent(), CAP),
           "- Provisional: one model drafted from textbook claims and a Wikipedia revision, a cheaper model checked each sentence.",
           "", "## Not described", ""]
    for r in res.values():
        if not r["passed"]:
            out.append("- %s %s: %s" % (r["concept_id"], r["label"], "no source" if not r["had_sources"] else
                                        "; ".join(v[1] for v in r["checks"].values() if not v[0]) or "no fitting source"))
    (OUT / "REPORT.md").write_text("\n".join(out) + "\n", encoding="utf-8")


# ---------- headings ----------
def scope():
    api_key()
    heads = read(DATA / "headings.json")
    labels = {c["id"]: c["label"]["en"] for c in read(DATA / "concepts.json")}
    heads_by = {h["id"]: h for h in heads}
    done = {r["id"] for r in lines("scope.jsonl")}
    todo = [h for h in heads if h["id"] not in done]
    for i in range(0, len(todo), 40):
        group = todo[i:i + 40]
        body = "\n".join("%s|%s|members: %s" % (h["id"], h["label"]["en"], "; ".join(
            (labels.get(m) or heads_by.get(m, {}).get("label", {}).get("en") or m) for m in h.get("members", [])[:12]))
            for h in group)
        for l in ask(HAIKU, SCOPE, body, 4000).splitlines():
            a, _, note = l.partition("|")
            if a.strip() in heads_by and note.strip():
                append("scope.jsonl", {"id": a.strip(), "scope_note": note.strip()})
        print("scope %d/%d, $%.3f" % (min(i + 40, len(todo)), len(todo), spent()), flush=True)


# ---------- apply ----------
def build():
    out = {}
    latest = {r["concept_id"]: r for r in lines("results.jsonl")}
    for r in latest.values():
        if not r["passed"] or (r["concept_id"] in EXCLUDE and (r.get("retry") or 0) < 2):
            continue
        # English only: drop any sentence that carries Thai script
        sents = [x for x in r["sentences"] if not re.search(r"[\u0e00-\u0e7f]", x["s"])]
        if not sents:
            continue
        used = {k for s in sents for k in s["src"]}
        src = {k: v for k, v in r["sources"].items() if k in used}
        out[r["concept_id"]] = {
            "en": " ".join(s["s"] for s in sents),
            "sentences": [{"text": s["s"], "sources": list(s["src"])} for s in sents],
            "sources": src,
            "status": "model_drafted_source_checked_provisional",
            "provenance": "03_Atlas_Core/proposals/descriptions-missing, written by 08_Tools/descriptions/fill_missing.py",
        }
    return out


def apply():
    out = build()
    p = DATA / "concepts.json"
    concepts = read(p)
    ids = {c["id"] for c in concepts}
    if set(out) - ids:
        raise SystemExit("unknown concepts: %s" % sorted(set(out) - ids))
    n = 0
    for c in concepts:
        if c["id"] in out and not has_description(c):
            c["description"] = out[c["id"]]
            n += 1
    print("written %d, still without description %d" % (n, len(missing(concepts))))
    if "--check" not in sys.argv:
        p.write_text(json.dumps(concepts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    {"audit": audit, "run": run, "retry": lambda: run(1), "retry2": lambda: run(2), "scope": scope, "apply": apply, "report": report}.get(
        sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
