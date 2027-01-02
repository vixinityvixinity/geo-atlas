"""Ground the owner-approved development concepts (study flags 190-239) and the tourism, hazard and resource leftovers.

  python devfill.py run|publish

Same pipeline as tourismfill.py (gapfill): a topic names a Wikipedia article, extra reference pages, or both, and may
belong to an existing concept (its claims then attach there). Candidate only: never writes Core, allocates no permanent
IDs (ingest_dev_fill.py does that). Cached under run/, so a rerun costs nothing. API spend is capped at CAP.
"""
import base64
import json
import socket
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "resourcefill"))
import tourismfill as tf  # noqa: E402

rf, g, ROOT = tf.rf, tf.g, tf.ROOT
g.RUN = rf.RUN = tf.RUN = RUN = HERE / "run"
g.OUT = rf.OUT = tf.OUT = OUT = ROOT / "03_Atlas_Core" / "proposals" / "dev-fill-01"
g.CAP = 0.45  # the owner's total for paid checks is $0.50, reruns included
BRANCH = "claude/project-thread-ya8gtk"

HDP = "C:Development"  # unused by the drafting run: ingest_dev_fill.py holds the placement table
TG = "https://transportgeography.org/contents/chapter2/transport-and-spatial-organization/"
# label | existing concept | Wikipedia article | words that pick its paragraphs | extra pages
ROWS = [
    ("Washington Consensus", None, "Washington Consensus", "", []),
    ("Rostow's stages of growth", None, "Rostow's stages of growth", "", []),
    ("Terms of trade", None, "Terms of trade", "", []),
    ("Core countries", None, "Core countries", "", []),
    ("Classical economics", None, "Classical economics", "", []),
    ("Theories of imperialism", None, "Theories of imperialism", "", []),
    ("Friedmann's core–periphery model", None, "Core–periphery structure", "friedmann|core.periphery",
     [TG + "urban-system-core-periphery/"]),
    ("Growth pole", None, "François Perroux", "growth pole|pole",
     [TG + "growth-poles-theory/", "https://www.sjsu.edu/faculty/watkins/poles.htm"]),
    ("Cumulative causation", None, "Circular cumulative causation", "",
     ["https://link.springer.com/rwe/10.1007/978-981-97-4036-9_276"]),
    ("Endogenous growth theory", None, "Endogenous growth theory", "", []),
    ("Convergence (economics)", None, "Convergence (economics)", "", []),
    ("Beijing Consensus", None, "China model", "beijing consensus|china model", []),
    ("Growth diagnostics", None, None, "growth diagnostic|binding constraint",
     ["https://growthlab.hks.harvard.edu/publication/growth-diagnostics-2/",
      "https://www.imf.org/external/pubs/ft/fandd/2006/03/rodrik.htm"]),
    ("Brundtland Report", None, "Our Common Future", "", ["https://www.un.org/en/academic-impact/sustainability"]),
    ("Degrowth", None, "Degrowth", "degrowth (is|means|refers)|reduc", []),
    ("Green growth", None, "Green growth", "", []),
    ("Gross National Happiness", None, "Gross National Happiness", "", []),
    ("Gender Development Index", None, "Gender Development Index", "",
     ["https://hdr.undp.org/gender-development-index"]),
    ("Poverty gap index", None, "Poverty gap index", "", []),
    ("Eastern Economic Corridor", None, "Eastern Economic Corridor", "", []),
    ("Institutions hypothesis", None, "New institutional economics", "institutions.{0,80}(geograph|growth|development)",
     ["https://www.nber.org/papers/w9305", "https://www.nber.org/papers/w7771"]),
    ("Keynesian economics", None, "Keynesian economics", "", []),
    ("Creative tourism", None, None, "creative tourism",
     ["https://repository.tilburguniversity.edu/server/api/core/bitstreams/6e4d88ca-7713-4749-a333-e4cdc14be56b/content",
      "https://dialnet.unirioja.es/descarga/articulo/7024372.pdf"]),
    ("Incentive travel", None, "Incentive program", "incentive travel|travel", []),
    ("Film tourism", None, "Film tourism", "", []),
    ("Educational tourism", None, "Tourism", "educational tourism", []),
    ("Event tourism", None, "Event management", "event tourism|events.{0,40}touris", []),
    ("Tourism demand and supply", None, "Tourism", "demand|supply", []),
    ("Festival marketplace", None, "Festival marketplace", "", []),
    ("Hazard adjustment", None, None, "adjustment",
     ["https://www.lancaster.ac.uk/staff/gyaccp/hazards/chap6.htm",
      "https://home.csulb.edu/~rodrigue/geog558/lectures/adjustment.html"]),
    ("Hazard intensity", None, "Hazard", "intensity|magnitude", []),
    ("Pore water pressure", None, "Pore water pressure", "", []),
    ("Wave action", None, "Wind wave", "wave action|erosion|coast", []),
    ("Rear-flank downdraft", None, "Rear flank downdraft", "", []),
    ("Forward-flank downdraft", None, "Supercell", "forward.flank|FFD", []),
    ("Green mining", None, "Sustainable mining", "green mining|sustainable mining",
     ["https://scindeks-clanci.ceon.rs/data/pdf/proc-0070/2025/proc-00702505342R.pdf"]),
    # existing entries: a definition they lack, or a fact to add
    ("Inequality-adjusted Human Development Index", "G000760", "List of countries by inequality-adjusted Human Development Index",
     "IHDI|inequality", ["https://hdr.undp.org/inequality-adjusted-human-development-index"]),
    ("Export processing zone", "G001846", "Free-trade zone", "export.processing", []),
    ("Spatial inequality in development", "G000872", "Uneven and combined development",
     "uneven development|spatial inequal|regional inequal",
     ["https://en.wikipedia.org/wiki/Development_geography"]),
    ("Modernization theory", "G001104", "Modernization theory", "modernization theory (is|holds|states|was)|traditional societ", []),
    ("Capability approach", "G003262", "Capability approach", "Sen|Nussbaum|able to (do|be)|Human Development", []),
    ("Gender Empowerment Measure", "G001980", "Gender Empowerment Measure", "1995|2010|replaced|introduced", []),
    ("Prebisch–Singer hypothesis", "G002886", "Prebisch–Singer hypothesis", "", []),
    ("Basic needs", "G002749", "Basic needs", "International Labour|ILO|1976|strategy|World Bank", []),
]
tf.TOPICS = [(name, own, HDP, title, words, extra) for name, own, title, words, extra in ROWS]
g.gaps = tf.table
RELIABLE = ["transportgeography.org", "lancaster.ac.uk"]  # a university transport geography textbook; course notes


def run():
    RUN.mkdir(exist_ok=True)
    g.save(RUN / "domains.json", dict(g.load(RUN / "domains.json", {}), **{h: True for h in RELIABLE}))
    failed = []
    for t in tf.table():
        try:
            tf.fetch(t)
        except Exception as e:  # noqa: BLE001
            print("FAILED", t["name"], type(e).__name__, str(e)[:200], flush=True)
            failed.append(t["name"])
    if failed:
        print("fetch failed for", failed, "(run again; cached ones are free)", flush=True)
        if "--partial" not in sys.argv:
            raise SystemExit(1)
    g.draft(0)
    g.verify(0)
    g.report(0)
    data = g.load(OUT / "candidate.json")
    data.update(run="dev-fill-01", cost_usd=round(g.spent(), 4))
    data.pop("textbook_claims", None)
    g.save(OUT / "candidate.json", data)
    md = (OUT / "REPORT.md").read_text(encoding="utf-8").replace("# Gap fill 01:", "# Development fill 01:")
    if "Textbook:" in md and "## Counts" in md:
        md = md[:md.index("Textbook:")] + md[md.index("## Counts"):]
    (OUT / "REPORT.md").write_text(md, encoding="utf-8")
    have = {c["subject"] for c in data["claims"]}
    none = [t["name"] for t in tf.table() if (t["concept"] or {}).get("id", g.sid("TGN-", t["name"])) not in have]
    print("DONE $%.3f" % g.spent(), json.dumps(data["counts"]), "\nno kept claim:", none, flush=True)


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
        "message": "Development fill 01: sourced candidate claims and links\n\n"
                   "Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>\n"
                   "Claude-Session: https://claude.ai/code/session_01JXzHNVaoFyQ7NePZBGkoSy",
        "tree": new_tree, "parents": [head]})["sha"]
    api(repo + "/git/refs/heads/" + BRANCH, "-X", "PATCH", body={"sha": commit})
    print("pushed", commit)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    socket.setdefaulttimeout(40)
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "run":
        run()
    elif mode == "publish":
        publish()
    else:
        raise SystemExit(__doc__)
