import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import find_sources as F
URLS = {"Shrubland": ["https://ec.europa.eu/eurostat/statistics-explained/index.php/Glossary:Shrubland","https://www.agriculture.gov.au/abares/forestsaustralia/glossary/search?name_1=Shrubland","https://www.worldatlas.com/articles/what-is-a-shrubland.html"],
 "Flowstone": ["https://caves.org/virtualcave/flowstone/","https://www.merriam-webster.com/dictionary/flowstone"],
 "Foreland basin": ["https://smsps.copernicus.org/articles/1/3/2002","https://experts.arizona.edu/en/publications/foreland-basin-systems/"],
 "Structural geology": ["https://erdwissenschaften.uni-graz.at/en/research/geology/structural-geology/","https://courses.lumenlearning.com/colorado-wmopen-geology/?p=1972"],
 "Brackish water": ["https://water.usgs.gov/nwsum/WSP2425/glossary.html","https://www.usgs.gov/mission-areas/water-resources/science/brackish-groundwater-assessment"],
 "Crystal system": ["https://dictionary.iucr.org/Crystal_system"],
 "Minimum viable population": ["https://bio.libretexts.org/Courses/Fresno_City_College/Introduction_to_Conservation_Biology/13%3A_Applied_Population_Biology/13.03%3A_Estimating_Extinction_Risk"],
 "Wind rose": ["https://www.nrcs.usda.gov/conservation-basics/natural-resource-concerns/water/wind-rose-data"]}
for label, urls in URLS.items():
    for u in urls:
        robots = F.allowed_by_robots(u)
        try:
            data, ctype, cs = F.G.get(u); page = data.decode(cs, "replace"); err = ""
        except Exception as e:
            data, page, err = b"", "", "%s %s" % (type(e).__name__, str(e)[:80])
        paras = F.paragraphs(page)
        print("DIAG", label, "| robots", robots, "| bytes", len(data), "|", err, "| credible", F.credible(u, page),
              "| class", F.licence_class(u, page), "| paras", len(paras), "| passage", len(F.G.passages(paras, F.G.stems(label))), "|", u)
