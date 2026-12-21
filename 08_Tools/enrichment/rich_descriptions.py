"""Richer (3-5 sentence) descriptions for thin concepts from their Wikipedia article; provisional proposals, then apply.

  python rich_descriptions.py select                 # no model, no network: thin concepts, shortest first -> proposals/enrich-descriptions/todo.json
  python rich_descriptions.py run [--limit N]        # paid: Wikipedia (serial) + Sonnet draft + Haiku sentence check; resumable; stops at the cap
  python rich_descriptions.py apply [--check]        # no model: passed drafts replace shorter descriptions (provisional; old text kept in "supersedes")

Reuses fill_missing.py (Wikipedia fetch, model calls, cost log). Each sentence cites the Wikipedia revision (WEN) or the
concept's current description (CUR); a cheaper model checks every sentence against its sources. Spend goes to usage.jsonl.
"""
import json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "08_Tools/descriptions"))
import fill_missing as fm  # noqa: E402

OUT = ROOT / "03_Atlas_Core/proposals/enrich-descriptions"
fm.OUT = OUT
fm.CAP = float(os.environ.get("TGEO_CAP") or (sys.argv[sys.argv.index("--cap") + 1] if "--cap" in sys.argv else 5.0))
fm.AGENT = "TGeoAtlas-enrich/1.0"
THIN = 300
LIMIT = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 10 ** 9

DRAFT = """You write encyclopedic descriptions for a geography atlas (Thai Geography Olympiad and beyond).
For each concept you get its label, type, parent heading, its CURRENT short description [CUR] and a Wikipedia article text [WEN].
Write 3 to 5 plain sentences, in this order: what it is, how or why it works or arises, where or when it matters, how it
relates to neighbouring concepts. Use only what [WEN] (and [CUR]) state. Every sentence cites the ids it relies on. Keep the
sense of [CUR]; if [WEN] is about a different sense of the term, or says too little for 3 sentences, return an empty list.
Never add outside knowledge. Reply with one JSON object only: {"<concept id>": [{"s": "sentence", "src": ["WEN"]}, ...], ...}"""


def cur(c):
    d = c.get("description")
    if isinstance(d, dict):
        return d.get("en", "")
    return d or " ".join(c.get("summary", "") for _ in [0])


def select():
    concepts = fm.read(fm.DATA / "concepts.json")
    finds = {f["id"]: f for f in fm.read(fm.DATA / "scientific_findings.json")}
    rows = []
    for c in concepts:
        t = cur(c) or " ".join(finds[i]["statement"] for i in c.get("description_findings", []) if i in finds)
        if len(t) < THIN:
            rows.append((len(t), c["id"]))
    rows.sort()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "todo.json").write_text(json.dumps([i for _, i in rows]), encoding="utf-8")
    print("thin (<%d chars): %d" % (THIN, len(rows)))


def article(c, finds):
    """Full-ish article text: by the title already used for the concept, else by search."""
    title = None
    d = c.get("description")
    if isinstance(d, dict):
        for s in (d.get("sources") or {}).values():
            if s.get("kind") == "wikipedia_revision" and "en.wikipedia" in s.get("url", ""):
                title = s["title"]
                break
    if not title:
        for i in c.get("description_findings", []) + c.get("findings", []):
            for s in finds.get(i, {}).get("scientific_sources", []):
                m = re.search(r"en\.wikipedia\.org/wiki/([^#?]+)", s.get("url", ""))
                if m:
                    title = fm.urllib.parse.unquote(m.group(1)).replace("_", " ")
                    break
            if title:
                break
    if title:
        q = fm.wiki_query(titles=title, prop="extracts|revisions|pageprops", explaintext=1, rvprop="ids", redirects=1)
        p = (q.get("pages") or [{}])[0]
        text = (p.get("extract") or "").strip()
        if not p.get("missing") and "disambiguation" not in p.get("pageprops", {}) and len(text) >= 200:
            rev = p["revisions"][0]["revid"]
            paras = [x for x in text.split("\n") if len(x.strip()) > 40 and not x.startswith("=")]
            return {"kind": "wikipedia_revision", "title": p["title"], "text": "\n".join(paras)[:3800], "revision": rev,
                    "license": "CC BY-SA 4.0", "url": "https://en.wikipedia.org/w/index.php?oldid=%s" % rev}
    w = fm.wiki_source(c["label"]["en"], c.get("aliases"))
    if w:
        w["text"] = w["text"][:1800]
    return w


def run():
    fm.api_key()
    concepts = {c["id"]: c for c in fm.read(fm.DATA / "concepts.json")}
    finds = {f["id"]: f for f in fm.read(fm.DATA / "scientific_findings.json")}
    parents = fm.parent_labels(fm.read(fm.DATA / "headings.json"))
    todo_ids = json.loads((OUT / "todo.json").read_text())
    done = {r["concept_id"] for r in fm.lines("results.jsonl")}
    todo = [concepts[i] for i in todo_ids if i not in done][:LIMIT]
    print("to do:", len(todo))
    for i in range(0, len(todo), fm.BATCH):
        group, packs = todo[i:i + fm.BATCH], {}
        for c in group:
            now = cur(c) or " ".join(finds[x]["statement"] for x in c.get("description_findings", []) if x in finds)
            p = {"CUR": {"kind": "current_description", "text": now}} if now else {}
            try:
                w = article(c, finds)
            except Exception as e:  # network trouble for one concept must not stop the run
                w = None
            if w:
                p["WEN"] = w
            packs[c["id"]] = p
        ask_ids = [c for c in group if "WEN" in packs[c["id"]]]
        draft = {}
        for attempt in range(2):  # a reply that is not valid JSON is retried once, then the group is recorded as failed
            if not ask_ids:
                break
            try:
                draft = fm.parse_json(fm.ask(fm.SONNET, DRAFT, "\n".join(fm.block(c, packs[c["id"]], parents) for c in ask_ids)))
                break
            except ValueError:
                draft = {}
        checks, items = {}, []
        for c in group:
            for n, s in enumerate(draft.get(c["id"]) or []):
                s["src"] = [k for k in s.get("src", []) if k in packs[c["id"]]]
                key = "%s.en%d" % (c["id"], n)
                if not s["src"]:
                    checks[key] = (False, "no valid citation")
                else:
                    items.append((key, s, packs[c["id"]]))
        if items:
            body = "\n\n".join("%s\nSentence: %s\nSources:\n%s" % (k, s["s"], "\n".join("[%s] %s" % (x, p[x]["text"]) for x in s["src"])) for k, s, p in items)
            for l in fm.ask(fm.HAIKU, fm.CHECK, body, 2500).splitlines():
                m = re.match(r"\s*(G\d+\.en\d)\W*\|\s*\**(OK|NO)\b\**\s*\|?(.*)", l)
                if m:
                    checks[m.group(1)] = (m.group(2) == "OK", m.group(3).strip())
        for c in group:
            sents = draft.get(c["id"]) or []
            ok = len(sents) >= 3 and all(checks.get("%s.en%d" % (c["id"], n), (False,))[0] for n in range(len(sents)))
            src = {k: {x: v[x] for x in v if x != "text"} for k, v in packs[c["id"]].items()}
            fm.append("results.jsonl", {"concept_id": c["id"], "label": c["label"]["en"], "passed": ok, "sentences": sents,
                                         "checks": {k: v for k, v in checks.items() if k.startswith(c["id"] + ".")},
                                         "sources": src, "had_wikipedia": "WEN" in packs[c["id"]]})
        print("%d/%d, $%.3f" % (min(i + fm.BATCH, len(todo)), len(todo), fm.spent()), flush=True)


def apply():
    p = fm.DATA / "concepts.json"
    concepts = fm.read(p)
    res = {r["concept_id"]: r for r in fm.lines("results.jsonl")}
    n = 0
    for c in concepts:
        r = res.get(c["id"])
        if not r or not r["passed"]:
            continue
        sents = [s for s in r["sentences"] if not re.search(r"[\u0e00-\u0e7f]", s["s"]) and set(s["src"]) - {"CUR"}]
        text = " ".join(s["s"] for s in sents)
        if len(sents) < 3 or len(text) <= len(cur(c) or ""):
            continue
        used = {k for s in sents for k in s["src"]}
        old = c.get("description")
        c["description"] = {"en": text, "sentences": [{"text": s["s"], "sources": [k for k in s["src"] if k != "CUR"]} for s in sents],
                            "sources": {k: v for k, v in r["sources"].items() if k in used and k != "CUR"},
                            "status": "model_drafted_source_checked_provisional",
                            "provenance": "03_Atlas_Core/proposals/enrich-descriptions, written by 08_Tools/enrichment/rich_descriptions.py"}
        if old:
            c["description"]["supersedes"] = old
        n += 1
    print("richer descriptions applied: %d" % n)
    if "--check" not in sys.argv:
        p.write_text(json.dumps(concepts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    {"select": select, "run": run, "apply": apply}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
