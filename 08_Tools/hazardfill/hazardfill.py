"""Ground the owner-approved hazard concepts (study flags 6-25) with sourced claims, reusing the gap-fill pipeline.

  python hazardfill.py run|publish

TOPICS is the approved list; Wikipedia articles and the extra official pages are named here, so no model picks them.
Candidate only: never writes Core, allocates no permanent IDs (ingest_hazard_fill.py does that). Cached under run/, so a
rerun costs nothing. API spend is capped at CAP.
"""
import base64
import json
import re
import sys
import socket
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "resourcefill"))
sys.path.insert(0, str(HERE.parent / "gapfill"))
import resourcefill as rf  # noqa: E402
g = rf.g

g.RUN = rf.RUN = RUN = HERE / "run"
g.OUT = rf.OUT = OUT = rf.ROOT / "03_Atlas_Core" / "proposals" / "hazard-fill-01"
g.CAP = 0.5
BRANCH = "claude/project-thread-6wcwpy"

# label | article titles in order of preference | section | aliases | extra pages (keys of PAGES) | words to find there
TOPICS = """
Natural hazard|Natural hazard;Natural disaster||||
Meteorological hazard|Severe weather;Natural disaster|||emdat,met|meteorolog
Hydrological hazard|Natural disaster;Flood|||emdat,hyd|hydrolog
Climatological hazard|Natural disaster;Drought|||emdat,cli|climatolog
Extraterrestrial hazard|Impact event;Natural disaster|||emdat,ext|extra-?terrestrial
Technological hazard|Anthropogenic hazard||Anthropogenic hazard;Human-induced hazard;Man-made hazard|emdat,tec|technolog|man-made|human
Chemical hazard|Chemical hazard|||hips|chemical hazard
Compound hazard|Natural hazard;Natural disaster||Compound event|compound|compound
Cascading hazard|Cascade effect;Natural hazard;Natural disaster||Cascading event|hips|cascad|trigger
Convective storm|Severe weather;Thunderstorm;Atmospheric convection|||met,emdat|convective
Extreme temperature|Extreme weather||Temperature extreme|met,emdat|extreme temperature
Rockfall|Rockfall||Rock fall|usgs|rock ?falls?|falls are
Topple|Toppling (geology);Topple;Landslide|Topple|Toppling;Rock topple|usgs|toppl
Translational slide|Landslide;Landslide classification|Translational|Planar slide;Block slide|usgs|translational
Lateral spread|Lateral spreading;Landslide|Lateral|Lateral spreading|usgs|lateral spread
Debris flow|Debris flow|||usgs|debris flow
Meteorological drought|Drought|Types|Meteorological drought|drought|meteorological
Agricultural drought|Drought|Types|Soil moisture drought|drought|agricultur
Hydrological drought|Drought|Types||drought|hydrologic
Socioeconomic drought|Drought|Types|Socio-economic drought|drought|socio-?economic|demand
Animal incident|Human–wildlife conflict;Animal attack|||bio,emdat|animal
Insect infestation|Infestation;Locust||Infestation|bio,emdat|infestation|locust|insect
Space weather|Space weather|||ext|space weather
Impact event|Impact event||Airburst;Impact hazard|ext|impact|airburst
Disaster mitigation|Emergency management|Mitigation|||
Disaster preparedness|Emergency management|Preparedness|Emergency preparedness||
Disaster response|Emergency management;Disaster response|Response|Emergency response||
Disaster recovery|Emergency management|Recovery|Post-disaster recovery||
"""

EMDAT = "https://doc.emdat.be/docs/data-structure-and-content/"
PAGES = {
    "emdat": (EMDAT + "disaster-classification-system/", "EM-DAT, Disaster Classification System"),
    "met": (EMDAT + "glossary/meteorological-hazards/", "EM-DAT glossary: Meteorological hazards"),
    "hyd": (EMDAT + "glossary/hydrological-hazards/", "EM-DAT glossary: Hydrological hazards"),
    "cli": (EMDAT + "glossary/climatological-hazards/", "EM-DAT glossary: Climatological hazards"),
    "bio": (EMDAT + "glossary/biological-hazards/", "EM-DAT glossary: Biological hazards"),
    "ext": (EMDAT + "glossary/extra-terrestrial-hazards/", "EM-DAT glossary: Extra-terrestrial hazards"),
    "tec": (EMDAT + "glossary/technological-hazards/", "EM-DAT glossary: Technological hazards"),
    "hips": ("https://council.science/wp-content/uploads/2025/06/HIPs-4-June.pdf", "UNDRR/ISC Hazard Information Profiles 2025"),
    "usgs": ("https://pubs.usgs.gov/fs/2004/3072/pdf/fs2004-3072.pdf", "USGS Fact Sheet 2004-3072, Landslide Types and Processes"),
    "drought": ("https://www.weather.gov/safety/drought-types", "US National Weather Service, Types of Drought"),
    "compound": ("https://www.nature.com/articles/s43017-020-0060-z", "Zscheischler et al. 2020, A typology of compound weather and climate events"),
}


def table():
    out = []
    for i, line in enumerate(TOPICS.strip().splitlines()):
        name, titles, section, aliases, pages, words = line.split("|", 5)
        out.append({"i": i, "name": name, "full": name, "th": "", "theme": None, "titles": titles.split(";"),
                    "section": section, "aliases": [a for a in aliases.split(";") if a],
                    "pages": [p for p in pages.split(",") if p], "words": words})
    return out


def paras_of(url):
    """Paragraphs and table rows (EM-DAT keeps its definitions in tables); PDFs go through the shared reader."""
    if url.endswith(".pdf"):
        return g.document(url)["paras"]
    path = RUN / "pages" / (g.sid("rows-", url) + ".json")
    if path.exists():
        return g.load(path)["paras"]
    try:
        data, _, charset = g.get(url)
        page = data.decode(charset, errors="replace")
        paras = [g.text_of(x) for x in re.findall(r"<p\b[^>]*>(.*?)</p>", page, re.S | re.I)]
        for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", page, re.S | re.I):
            cells = [g.text_of(c) for c in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row, re.S | re.I)]
            paras.append(": ".join(c for c in cells if c))
    except Exception as e:
        print("page failed", url, type(e).__name__, str(e)[:120], flush=True)
        return []
    paras = [x for x in paras if 30 <= len(x) <= 3000]
    g.save(path, {"paras": paras})
    return paras


def extras(t):
    """Add the named official pages to a fetched topic as R sources, ahead of the cited references."""
    path = RUN / "sources" / ("%d.json" % t["i"])
    data = g.load(path)
    if not data or data.get("extras") or not t["pages"]:
        return
    added = {}
    for key in t["pages"]:
        url, title = PAGES[key]
        hits = [p for p in paras_of(url) if re.search(t["words"], p, re.I)]
        text = "\n".join(dict.fromkeys(hits))[:2000]
        if text:
            added["R%d" % (len(added) + 1)] = {"url": url, "link": url, "doi": None, "kind": "official",
                                               "part": "excerpt", "citation": title, "text": text}
        else:
            print("no passage", t["name"], key, flush=True)
    rest = [v for k, v in data["sources"].items() if k != "W"][:5 - len(added)]
    for v in rest:
        added["R%d" % (len(added) + 1)] = v
    added["W"] = data["sources"]["W"]
    data.update(sources=added, extras=True)
    g.save(path, data)


def run():
    RUN.mkdir(exist_ok=True)
    g.gaps = lambda top: table()
    failed = []
    for t in table():
        path = RUN / "sources" / ("%d.json" % t["i"])
        try:
            if not path.exists():
                rf.table = table
                art = rf.article(t)
                if art:
                    g.fetch_topic(t, art, rf.ROOT / "02_OCR")
                else:
                    print("no article", t["name"], flush=True)
            extras(t)
        except Exception as e:
            print("FAILED", t["name"], type(e).__name__, str(e)[:200], flush=True)
            failed.append(t["name"])
    if failed:
        raise SystemExit("fetch failed for %d topics; run again (cached ones are free)" % len(failed))
    g.draft(0)
    g.verify(0)
    g.report(0)
    data = g.load(OUT / "candidate.json")
    data.update(run="hazard-fill-01", cost_usd=round(g.spent(), 4))
    data.pop("textbook_claims", None)
    g.save(OUT / "candidate.json", data)
    md = (OUT / "REPORT.md").read_text(encoding="utf-8").replace("# Gap fill 01:", "# Hazard fill 01:")
    md = md[:md.index("Textbook:")] + md[md.index("## Counts"):]
    (OUT / "REPORT.md").write_text(md, encoding="utf-8")
    print("DONE $%.3f" % g.spent(), json.dumps(data["counts"]), flush=True)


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
        tree.append({"path": path.relative_to(rf.ROOT).as_posix(), "mode": "100644", "type": "blob", "sha": blob})
    base = api(repo + "/git/commits/" + head)["tree"]["sha"]
    new_tree = api(repo + "/git/trees", body={"base_tree": base, "tree": tree})["sha"]
    commit = api(repo + "/git/commits", body={
        "message": "Hazard fill 01: sourced candidate claims and links\n\n"
                   "Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>\n"
                   "Claude-Session: https://claude.ai/code/session_01JXzHNX5n45y8sYtdSPChW3",
        "tree": new_tree, "parents": [head]})["sha"]
    api(repo + "/git/refs/heads/" + BRANCH, "-X", "PATCH", body={"sha": commit})
    print("pushed", commit)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    socket.setdefaulttimeout(40)
    # hosts named above are accepted without asking the website rater
    g.save(RUN / "domains.json", {**g.load(RUN / "domains.json", {}), "doc.emdat.be": True, "council.science": True,
                                  "nature.com": True})
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "run":
        run()
    elif mode == "publish":
        publish()
    else:
        raise SystemExit(__doc__)
