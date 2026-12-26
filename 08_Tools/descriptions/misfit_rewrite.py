"""Rewrite descriptions that misfit_check.py judged wrong_sense / too_generic, from the right Wikipedia page.

  python misfit_rewrite.py run [--cap N]   # paid (TGEO_CAP): Wikipedia (serial) + Sonnet draft + Haiku sentence check; resumable
  python misfit_rewrite.py apply [--check] # no model: passed drafts replace the old description (provisional; old text kept in "supersedes")

Reads 03_Atlas_Core/proposals/misfit-check/verdicts.jsonl, writes 03_Atlas_Core/proposals/misfit-rewrite/.
Reuses enrichment/rich_descriptions.py with three changes: the old (wrong) description is not offered as a source,
the verdict's reason is given as the intended sense, and the verdict's suggested Wikipedia page is tried first.
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "08_Tools/enrichment"))
import rich_descriptions as rd  # noqa: E402
fm = rd.fm

OUT = ROOT / "03_Atlas_Core/proposals/misfit-rewrite"
rd.OUT = fm.OUT = OUT
V = {}
vf = ROOT / "03_Atlas_Core/proposals/misfit-check/verdicts.jsonl"
for l in vf.read_text(encoding="utf-8").splitlines():
    v = json.loads(l)
    if v["verdict"] in ("wrong_sense", "too_generic"):
        V[v["id"]] = v

rd.cur = lambda c: ""  # the flagged description is wrong or too generic: never offered as a source
rd.DRAFT = """You write encyclopedic descriptions for a geography atlas (Thai Geography Olympiad and beyond).
For each concept you get its label, type, parent heading, the INTENDED SENSE in this atlas, and a Wikipedia article text [WEN].
Write 3 to 5 plain sentences, in this order: what it is, how or why it works or arises, where or when it matters, how it
relates to neighbouring concepts. The description must cover the intended sense, in its geographic role. Use only what [WEN] states.
Every sentence cites the ids it relies on. If [WEN] is about a different sense of the term, or says too little about the
intended sense for 3 sentences, return an empty list. Never add outside knowledge.
Reply with one JSON object only: {"<concept id>": [{"s": "sentence", "src": ["WEN"]}, ...], ...}"""

_block = fm.block
fm.block = lambda c, srcs, parents, sense=None: _block(c, srcs, parents, V.get(c["id"], {}).get("reason"))
_article = rd.article


def article(c, finds):
    t = V.get(c["id"], {}).get("suggested_source_topic")
    if t and V[c["id"]]["verdict"] == "wrong_sense":
        try:
            q = fm.wiki_query(titles=t, prop="extracts|revisions|pageprops", explaintext=1, rvprop="ids", redirects=1)
            p = (q.get("pages") or [{}])[0]
            text = (p.get("extract") or "").strip()
            if not p.get("missing") and "disambiguation" not in p.get("pageprops", {}) and len(text) >= 200:
                rev = p["revisions"][0]["revid"]
                paras = [x for x in text.split("\n") if len(x.strip()) > 40 and not x.startswith("=")]
                return {"kind": "wikipedia_revision", "title": p["title"], "text": "\n".join(paras)[:3800], "revision": rev,
                        "license": "CC BY-SA 4.0", "url": "https://en.wikipedia.org/w/index.php?oldid=%s" % rev}
        except Exception:
            pass
    return _article(c, finds)


rd.article = article


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "todo.json").write_text(json.dumps(sorted(V)), encoding="utf-8")
    rd.run()


def apply():
    rd.apply()
    if "--check" in sys.argv:
        return
    p = fm.DATA / "concepts.json"
    cs = fm.read(p)
    for c in cs:
        d = c.get("description")
        if c["id"] in V and isinstance(d, dict) and "enrich-descriptions" in d.get("provenance", ""):
            d["provenance"] = "03_Atlas_Core/proposals/misfit-rewrite, written by 08_Tools/descriptions/misfit_rewrite.py (verdict: %s)" % V[c["id"]]["verdict"]
    p.write_text(json.dumps(cs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    {"run": run, "apply": apply}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
