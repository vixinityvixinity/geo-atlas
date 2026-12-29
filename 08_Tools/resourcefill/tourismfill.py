"""Ground the owner-approved tourism gaps and weak entries (study flags 124-189) with sourced claims.

  python tourismfill.py run|publish

Same pipeline as resourcefill.py (gapfill). A topic may name a Wikipedia article, extra reference pages, or both, and
may belong to an existing concept (its claims then attach there). Candidate only: never writes Core, allocates no
permanent IDs (ingest_tourism_fill.py does that). Cached under tourism-run/, so a rerun costs nothing. Capped at CAP.
"""
import base64
import json
import re
import socket
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import resourcefill as rf  # noqa: E402

g, ROOT = rf.g, rf.ROOT
g.RUN = rf.RUN = RUN = HERE / "tourism-run"
g.OUT = rf.OUT = OUT = ROOT / "03_Atlas_Core" / "proposals" / "tourism-fill-01"
g.CAP = 0.5
BRANCH = "claude/project-thread-q7e9pb"

UN = "https://www.untourism.int/glossary-tourism-terms"
# label | existing concept | placement for a new one | Wikipedia article | words that pick its paragraphs | extra pages
TOPICS = [
    ("Tourism", None, "C:Tourism geography", "Tourism", "", [UN]),
    ("Tourist", None, "H:Visitor and travel classifications", "Tourism", "overnight|tourist \\(or",
     ["https://ec.europa.eu/eurostat/statistics-explained/index.php/Glossary:Tourist", UN]),
    ("Excursionist", None, "H:Visitor and travel classifications", "Tourism", "excursion|same-day|day.tripper",
     [UN, "https://opentextbc.ca/introtourism2e/chapter/what-is-tourism/"]),
    ("Tourist destination", None, "H:Tourism system and supply", "Tourist attraction", "destination", [UN]),
    ("Leiper's tourism system", None, "H:Tourism system and supply", None, "transit route region|geographical elements",
     ["https://www.pearsonhighered.com/assets/samplechapter/0/2/7/3/027372438X.pdf",
      "https://uhlibraries.pressbooks.pub/ghl2365/?p=23",
      "https://gala.gre.ac.uk/id/eprint/33854/3/33854_Morrison_The-Tourism-System-8th-ed.pdf",
      "https://mro.massey.ac.nz/bitstreams/81683d7b-3bb9-433d-a706-99bdd062b895/download"]),
    ("Tourist flow", None, "H:Travel patterns", None, "tourist flow|tourism flow",
     ["https://pmc.ncbi.nlm.nih.gov/articles/PMC7578674/", "https://www.mdpi.com/2071-1050/13/2/947/htm",
      "https://periodicals.karazin.ua/socecongeo/article/view/20924",
      "https://periodicals.karazin.ua/socecongeo/article/download/20924/19674", UN]),
    ("Tourism motivation", None, "H:Travel patterns", "Tourist motivation", "", []),
    ("Economic impacts of tourism", None, "N:tourism_impacts", "Impacts of tourism", "econom", []),
    ("Environmental impacts of tourism", None, "N:tourism_impacts", "Impacts of tourism", "environment", []),
    ("Sociocultural impacts of tourism", None, "N:tourism_impacts", "Impacts of tourism", "socio|social|cultur", []),
    ("Recreation", None, "C:Leisure", "Recreation", "", []),
    ("Responsible tourism", None, "H:Tourism sustainability and impacts", "Sustainable tourism",
     "responsible tourism", []),
    ("Community-based tourism", None, "H:Tourism sustainability and impacts", "Ecotourism", "community.based",
     ["https://journals.um.si/index.php/oe/en/article/view/5958/3564",
      "https://ir.dut.ac.za/bitstream/10321/1582/1/Giampiccoli_LJSS_Vol29_No1_2015.pdf"]),
    ("Doxey's Irridex", None, "H:Tourism development", None, "doxey|irridex|irritation",
     ["https://eprints.bournemouth.ac.uk/31131/1/Accepted%20version.pdf",
      "https://link.springer.com/content/pdf/10.1007%2F978-3-319-01669-6_564-1.pdf"]),
    ("Limits of Acceptable Change", None, "H:Tourism sustainability and impacts", None, "limits of acceptable change|LAC",
     ["https://www.fs.usda.gov/rm/pubs_int/int_gtr371/int_gtr371_001_002.pdf",
      "https://research.fs.usda.gov/treesearch/23899",
      "https://www.umt.edu/media/leopold/pubs/607.pdf"]),
    ("Dark tourism", None, "H:Culture and heritage", "Dark tourism", "", []),
    ("Wildlife tourism", None, "H:Earth and nature travel", "Wildlife tourism", "", []),
    ("Wellness tourism", None, "H:Travel purposes", "Wellness tourism", "", []),
    ("Coastal and marine tourism", None, "H:Tourism by setting", "Nautical tourism",
     "(coastal|maritime) tourism (is|covers|includes|refers|comprises)|beach.based",
     [UN, "https://atlantic-maritime-strategy.ec.europa.eu/sites/default/files/documents/page/inline/"
      "study-maritime-and-coastal-tourism_en.pdf",
      "https://www.un.org/depts/los/global_reporting/WOA_RPROC/Chapter_27.pdf"]),
    # existing entries whose shown text does not define the term or leaves out its main point
    ("Butler's tourist area life cycle model (TALC)", "G000766", None, None,
     "exploration.{0,40}involvement|stagnation.{0,60}(decline|rejuvenation)",
     ["https://strathprints.strath.ac.uk/88392/7/Butler-TG-2024-Tourism-destination-development-the-tourism.pdf",
      "https://revistes.upc.edu/index.php/ACE/article/download/3626/92"]),
    ("Destination management", "G003618", None, "Destination marketing organization", "destination management",
     [UN, "https://www.untourism.int/policy-destination-management"]),
    ("Voluntourism", "G004094", None, "International volunteering", "voluntourism|volunteer tourism", []),
    ("Inbound tourism", "G002076", None, "Tourism", "inbound", [UN]),
    ("Outbound tourism", "G002083", None, "Tourism", "outbound", [UN]),
    ("Sustainable tourism", "G001120", None, "Sustainable tourism", "sustainable tourism (is|refers|can)", [UN]),
    ("Tourist attraction", "G001319", None, "Tourist attraction", "", []),
    ("Volcano tourism", "G003146", None, "Volcano tourism", "", []),
    ("Recreational diving tourism", "G003974", None, "Scuba diving tourism", "", []),
    ("Backpacker", "G003488", None, "Backpacking (travel)", "", []),
    ("Mass tourism", "G000399", None, "Tourism", "mass tourism|package", []),
]


def table(top=None):
    return [{"i": i, "name": name, "full": name, "th": "", "theme": None, "place": place,
             "concept": {"id": own} if own else None}
            for i, (name, own, place, *_) in enumerate(TOPICS)]


g.gaps = table


def wikipedia(title, words):
    """Lead plus the paragraphs that match `words` (all paragraphs in order when there are none)."""
    q = g.wiki(action="query", titles=title, redirects=1, prop="extracts|revisions", explaintext=1,
               rvprop="ids")["query"]["pages"][0]
    if q.get("missing"):
        return None
    paras = [x.strip() for x in q["extract"].split("\n") if len(x.strip()) > 60 and not x.startswith("=")]
    hits = [x for x in paras if re.search(words, x, re.I)] if words else paras[2:]
    text = "\n".join(dict.fromkeys(paras[:2] + hits))[:4000]
    url = "https://en.wikipedia.org/w/index.php?oldid=%s" % q["revisions"][0]["revid"]
    return {"url": url, "link": url, "kind": "wikipedia", "title": q["title"], "revision": q["revisions"][0]["revid"],
            "license": "CC BY-SA 4.0", "text": text}


def reference(url, words):
    doc = g.document(url)
    hits = [x[:900] for x in doc["paras"] if re.search(words, x, re.I)]
    if not hits:  # glossaries set their definitions outside <p>: read every block of the page
        hits = [x[:900] for x in blocks(url) if re.search(words, x, re.I)]
    text = "\n".join(hits)[:2200]
    if len(text) < 150:
        print("nothing usable", url, doc["error"] or "", flush=True)
        return None
    return {"url": url, "link": url, "doi": None, "kind": g.kind(url, None), "part": "excerpt",
            "citation": url, "text": text}


def blocks(url):
    try:
        data, _, charset = g.get(url)
    except Exception as e:  # noqa: BLE001 - a dead page is simply not a source
        print("unreadable", url, type(e).__name__, str(e)[:100], flush=True)
        return []
    page = re.sub(r"(?s)<(script|style|nav|header|footer|noscript)\b.*?</\1>", " ", data.decode(charset, "replace"))
    parts = [g.text_of(x) for x in re.split(r"(?i)</?(?:p|div|li|dd|dt|td|h\d|br)\b[^>]*>", page)]
    return [x for x in parts if 40 <= len(x) <= 3000]


def fetch(t):
    name, _, _, title, words, extra = TOPICS[t["i"]]
    path = RUN / "sources" / ("%d.json" % t["i"])
    if path.exists():
        return
    words = words or ""
    sources = {}
    for k, url in enumerate(extra, 1):
        ref = reference(url, words or re.escape(name))
        if ref:
            sources["R%d" % k] = ref
    wiki = wikipedia(title, words) if title else None
    if wiki:
        sources["W"] = wiki
    if not sources:
        print("no source", name, flush=True)
        return
    g.save(path, {"topic": name, "i": t["i"], "article": title or name, "names": [name], "refs_cited": len(extra),
                  "sources": sources})
    print("fetched", name, sorted(sources), flush=True)


# Topics whose first sources gave weak claims or none: fetched and drafted again (their old cache is dropped once).
REDO = ["Tourist", "Leiper\'s tourism system", "Coastal and marine tourism"]


def redo():
    mark = RUN / "redo-3.done"
    if mark.exists() or not RUN.exists():
        return
    for i, t in enumerate(TOPICS):
        if t[0] in REDO:
            (RUN / "sources" / ("%d.json" % i)).unlink(missing_ok=True)
            (RUN / "answers" / ("draft-%d.json" % i)).unlink(missing_ok=True)
    mark.write_text("")


# Sample chapters of an academic textbook (Cooper et al., Tourism: Principles and Practice) on the publisher's own site:
# the host rating took the domain for a vendor page and held every claim.
RELIABLE = ["pearsonhighered.com"]


def run():
    RUN.mkdir(exist_ok=True)
    redo()
    g.save(RUN / "domains.json", dict(g.load(RUN / "domains.json", {}), **{h: True for h in RELIABLE}))
    failed = []
    for t in table():
        try:
            fetch(t)
        except Exception as e:  # noqa: BLE001
            print("FAILED", t["name"], type(e).__name__, str(e)[:200], flush=True)
            failed.append(t["name"])
    if failed:
        raise SystemExit("fetch failed for %d topics; run again (cached ones are free)" % len(failed))
    g.draft(0)
    g.verify(0)
    g.report(0)
    data = g.load(OUT / "candidate.json")
    data.update(run="tourism-fill-01", cost_usd=round(g.spent(), 4))
    data.pop("textbook_claims", None)
    g.save(OUT / "candidate.json", data)
    md = (OUT / "REPORT.md").read_text(encoding="utf-8").replace("# Gap fill 01:", "# Tourism fill 01:")
    if "Textbook:" in md and "## Counts" in md:
        md = md[:md.index("Textbook:")] + md[md.index("## Counts"):]
    (OUT / "REPORT.md").write_text(md, encoding="utf-8")
    have = {c["subject"] for c in data["claims"]}
    none = [t["name"] for t in table() if (t["concept"] or {}).get("id", g.sid("TGN-", t["name"])) not in have]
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
        "message": "Tourism fill 01: sourced candidate claims and links\n\n"
                   "Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>\n"
                   "Claude-Session: https://claude.ai/code/session_01JXzHNYPp3hrtdy9n5mQesM",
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
