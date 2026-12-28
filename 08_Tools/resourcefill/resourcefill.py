"""Ground the confirmed resource gaps (study flags 26-123) with sourced claims, reusing the gap-fill pipeline.

  python resourcefill.py run|retry|target|publish

TOPICS is the owner-approved list; Wikipedia articles are named there, so no model picks them. Candidate only: never
writes Core, allocates no permanent IDs (ingest_resource_fill.py does that). Cached under run/, so a rerun costs
nothing. API spend is capped at CAP.
"""
import base64
import json
import re
import socket
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "08_Tools" / "gapfill"))
import gapfill as g  # noqa: E402

g.RUN = RUN = HERE / "run"
g.OUT = OUT = ROOT / "03_Atlas_Core" / "proposals" / "resource-fill-01"
g.PRIOR, g.CAP = 0.0, 2.0
g.AGENT = "TGeoAtlas-research/1.0 (educational geography atlas; grounding candidate claims from cited sources)"
BRANCH = "claude/project-thread-1wp4rv"

# label | placement (C: concept, H: heading, N: new heading) | article titles in order of preference | section | aliases
TOPICS = """
Coal|H:Coal geology|Coal||
Anthracite|H:Coal geology|Anthracite||
Sub-bituminous coal|H:Coal geology|Sub-bituminous coal||Subbituminous coal
Natural-gas condensate|H:Hydrocarbons|Natural-gas condensate||Wet gas
Compressed natural gas|H:Hydrocarbons|Compressed natural gas||CNG
Reservoir rock|H:Petroleum systems|Petroleum reservoir||
Petroleum trap|H:Petroleum systems|Petroleum trap||
Petroleum migration|H:Petroleum systems|Petroleum geology;Source rock||
Unconventional oil and gas|N:unconventional|Unconventional (oil and gas) reservoir;Unconventional oil||
Tight gas|N:unconventional|Tight gas||
Oil shale|N:unconventional|Oil shale||
Coalbed methane|N:unconventional|Coalbed methane||Coal-bed methane
Oil refining|H:Resource extraction|Oil refinery||Petroleum refining;Fractional distillation
Energy management|H:Energy economics|Energy management||
Energy return on investment|H:Energy economics|Energy return on investment||EROI;EROEI
Mineral resource|N:mineral_resources|Mineral resource classification;Mineral resource||
Mineral deposit|N:mineral_resources|Ore genesis;Mineral resource classification||
Metallic mineral|N:mineral_resources|Mineral;Ore||
Non-metallic mineral|N:mineral_resources|Industrial mineral||Nonmetallic mineral
Native element mineral|N:non_silicates|Native element mineral||
Sulfide mineral|N:non_silicates|Sulfide mineral||
Halide mineral|N:non_silicates|Halide mineral||
Borate mineral|N:non_silicates|Borate mineral||
Oxide mineral|N:non_silicates|Oxide mineral||
Carbonate mineral|N:non_silicates|Carbonate mineral||
Sulfate mineral|N:non_silicates|Sulfate mineral||
Streak|H:Physical identification|Streak (mineralogy)||
Specific gravity|H:Physical identification|Relative density||Relative density
Parting|H:Physical identification|Cleavage (crystal)|Parting|
Diaphaneity|H:Physical identification|Transparency and translucency||
Pleochroism|H:Physical identification|Pleochroism||
Chemical properties of minerals|H:Physical identification|Mineral|Chemical|
Gemstone|H:Accessory and gem minerals|Gemstone||
Green mining|H:Resource extraction|Green mining;Sustainable mining;Environmental impact of mining||
Potential resource|C:Natural resource|Natural resource||
Actual resource|C:Natural resource|Natural resource||
Resource depletion|C:Natural resource|Resource depletion||
Soil resources|C:Natural resource|Soil|Uses|
Overconsumption|C:Resources|Overconsumption;Overconsumption (economics)||
Common-property regime|C:Natural resource management|Common-pool resource||
Open-access regime|C:Natural resource management|Open access resource;Common-pool resource||
Tragedy of the commons|C:Natural resource management|Tragedy of the commons||
Command-and-control regulation|C:Natural resource management|Command and control regulation||
Integrated natural resource management|C:Natural resource management|Natural resource management|Integrated|
Nature preservation|H:Environmental limits|Wilderness preservation;Conservation movement;Nature conservation||
Water erosion|H:Erosion processes|Erosion|Rainfall|
Splash erosion|H:Erosion processes|Erosion|Rainfall|
Gully erosion|H:Erosion processes|Gully||
Soil organic carbon|H:Soil organic carbon|Soil carbon||
Keyline design|H:Erosion and control|Keyline design||
Conservation tillage|H:Land management|Conservation tillage;Tillage||
Integrated pest management|H:Farm ecology|Integrated pest management||
"""


def table():
    out = []
    for i, line in enumerate(TOPICS.strip().splitlines()):
        name, place, titles, section, aliases = line.split("|")
        out.append({"i": i, "name": name, "full": name, "th": "", "theme": None, "place": place,
                    "titles": titles.split(";"), "section": section,
                    "aliases": [a for a in aliases.split(";") if a]})
    return out


g.gaps = lambda top: table()


def article(t):
    """The first listed title that exists (redirects followed)."""
    for title in t["titles"]:
        q = g.wiki(action="query", titles=title, redirects=1, prop="pageprops")["query"]
        page = q["pages"][0]
        if not page.get("missing") and "disambiguation" not in page.get("pageprops", {}):
            anchor = next((r.get("tofragment") for r in q.get("redirects", [])), None)
            return {"title": page["title"], "section": t["section"] or anchor or ""}
    return None


def run():
    RUN.mkdir(exist_ok=True)
    failed = []
    for t in table():
        try:
            art = None if (RUN / "sources" / ("%d.json" % t["i"])).exists() else article(t)
            if art:
                g.fetch_topic(t, art, ROOT / "02_OCR")
            elif not (RUN / "sources" / ("%d.json" % t["i"])).exists():
                print("no article", t["name"], flush=True)
        except Exception as e:
            print("FAILED", t["name"], type(e).__name__, str(e)[:200], flush=True)
            failed.append(t["name"])
    if failed:
        raise SystemExit("fetch failed for %d topics; run again (cached ones are free)" % len(failed))
    g.draft(0)
    g.verify(0)
    g.report(0)
    data = g.load(OUT / "candidate.json")
    data.update(run="resource-fill-01", cost_usd=round(g.spent(), 4))
    data.pop("textbook_claims", None)
    g.save(OUT / "candidate.json", data)
    md = (OUT / "REPORT.md").read_text(encoding="utf-8")
    md = md.replace("# Gap fill 01:", "# Resource fill 01:")
    md = md[:md.index("Textbook:")] + md[md.index("## Counts"):]
    (OUT / "REPORT.md").write_text(md, encoding="utf-8")
    print("DONE $%.3f" % g.spent(), json.dumps(data["counts"]), flush=True)


def retry():
    """Topics left without a claim (their cited websites were held as weak): redraft them from Wikipedia alone."""
    have = {c["subject"] for c in g.load(OUT / "candidate.json")["claims"]}
    for t in table():
        path = RUN / "sources" / ("%d.json" % t["i"])
        if g.sid("TGN-", t["name"]) in have or not path.exists():
            continue
        data = g.load(path)
        data["sources"] = {"W": data["sources"]["W"]}
        g.save(path, data)
        (RUN / "answers" / ("draft-%d.json" % t["i"])).unlink(missing_ok=True)
        print("retry", t["name"], flush=True)
    run()


# Topics whose first source text had no usable sentence: the article's lead plus the paragraphs that name the term.
TARGETED = {
    "Potential resource": ("Natural resource", "potential resource"),
    "Actual resource": ("Natural resource", "actual resource"),
    "Carbonate mineral": ("Carbonate mineral", "carbonate mineral"),
    "Metallic mineral": ("Ore", "metal"),
    "Non-metallic mineral": ("Industrial mineral", "industrial mineral|non-metallic"),
    "Reservoir rock": ("Petroleum reservoir", "reservoir rock|petroleum reservoir"),
    "Integrated natural resource management": ("Natural resource management", "integrated"),
}


def target():
    for t in table():
        if t["name"] not in TARGETED:
            continue
        title, words = TARGETED[t["name"]]
        q = g.wiki(action="query", titles=title, redirects=1, prop="extracts|revisions", explaintext=1,
                   rvprop="ids")["query"]["pages"][0]
        paras = [x.strip() for x in q["extract"].split("\n") if x.strip() and not x.startswith("=")]
        hits = [x for x in paras if re.search(words, x, re.I)]
        text = "\n".join(dict.fromkeys(paras[:2] + hits))[:4000]
        rev = q["revisions"][0]["revid"]
        url = "https://en.wikipedia.org/w/index.php?oldid=%s" % rev
        g.save(RUN / "sources" / ("%d.json" % t["i"]), {
            "topic": t["name"], "i": t["i"], "article": q["title"], "names": [t["name"], q["title"]], "refs_cited": 0,
            "sources": {"W": {"url": url, "link": url, "kind": "wikipedia", "title": q["title"], "revision": rev,
                              "license": "CC BY-SA 4.0", "sections": ["Lead"], "text": text}}})
        (RUN / "answers" / ("draft-%d.json" % t["i"])).unlink(missing_ok=True)
        print("targeted", t["name"], "->", q["title"], flush=True)
    run()


def publish():
    """Commit the candidate to BRANCH through the Git Data API (the PC has no git)."""
    repo = "repos/%s" % g.REPO

    def api(*args, body=None):
        return json.loads(g.gh(*args, body=body))

    head = api(repo + "/git/ref/heads/" + BRANCH)["object"]["sha"]
    tree = []
    for path in (OUT / "candidate.json", OUT / "REPORT.md"):
        blob = api(repo + "/git/blobs", body={"content": base64.b64encode(path.read_bytes()).decode(),
                                              "encoding": "base64"})["sha"]
        tree.append({"path": path.relative_to(ROOT).as_posix(), "mode": "100644", "type": "blob", "sha": blob})
    base = api(repo + "/git/commits/" + head)["tree"]["sha"]
    new_tree = api(repo + "/git/trees", body={"base_tree": base, "tree": tree})["sha"]
    commit = api(repo + "/git/commits", body={
        "message": "Resource fill 01: sourced candidate claims and links\n\n"
                   "Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>\n"
                   "Claude-Session: https://claude.ai/code/session_01JXzHNVWyZN5dkRkoGKXR4a",
        "tree": new_tree, "parents": [head]})["sha"]
    api(repo + "/git/refs/heads/" + BRANCH, "-X", "PATCH", body={"sha": commit})
    print("pushed", commit)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    socket.setdefaulttimeout(40)
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "run":
        run()
    elif mode == "retry":
        retry()
    elif mode == "target":
        target()
    elif mode == "publish":
        publish()
    else:
        raise SystemExit(__doc__)
