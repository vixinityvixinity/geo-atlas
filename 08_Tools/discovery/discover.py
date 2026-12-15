"""Find standard geography concepts missing from Core, one parallel worker per primary taxonomy branch.

  python discover.py fetch|judge|review|report|all
  python discover.py publish
  python discover.py test

Discovery only: candidate names with a proposed parent. No claims, no permanent IDs, Core is never written.
Fetching and de-duplication are deterministic (Wikipedia categories, glossaries, outlines, the PR 77 syllabus
list, redirects). The API only judges relevance and parent (Haiku) and re-checks everything scored 2 or 3 (Sonnet).
Every step is cached under run/, so a rerun costs nothing. API spend is capped at CAP.
"""
import base64
import collections
import concurrent.futures as cf
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = HERE / "run"
OUT = ROOT / "03_Atlas_Core" / "proposals" / "discovery-01"
REPO, BRANCH = "vixinityvixinity/geo-atlas", "claude/concept-discovery"
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
PRICES = {HAIKU: (0.10, 0.50), SONNET: (2.0, 10.0)}  # $/M in, out
CAP = 5.0
REVIEW_MIN = 2  # candidates scored this or higher are re-checked by Sonnet

# C: = category (walked to the given depth), otherwise a list page whose links are the terms.
SEEDS = {
    "cat-physical": [
        "Glossary of geography terms (A–M)", "Glossary of geography terms (N–Z)", "Glossary of geomorphology",
        "Glossary of landforms", "Glossary of meteorology", "Glossary of climate change", "Glossary of soil science",
        "Glossary of geology", "Index of climate change articles", "Index of meteorology articles",
        "Index of soil-related articles", "Outline of oceanography", "Outline of meteorology",
        "Outline of geology", "Outline of physical geography", "Index of geology articles",
        ("Geomorphology", 2), ("Geomorphological processes", 1), ("Climatology", 1), ("Meteorological phenomena", 1),
        ("Hydrology", 2), ("Physical oceanography", 1), ("Biogeography", 2), ("Soil science", 1),
        ("Glaciology", 1), ("Volcanology", 1), ("Natural hazards", 1), ("Fluvial landforms", 1),
        ("Coastal and oceanic landforms", 1), ("Glacial landforms", 1), ("Aeolian landforms", 1),
        ("Karst formations", 1), ("Periglacial landforms", 1), ("Plate tectonics", 1), ("Atmospheric circulation", 1)],
    "cat-human": [
        "Outline of human geography", "Glossary of economics", "Index of urban studies articles",
        "Index of development studies articles", "Outline of agriculture", "Index of human geography articles",
        "Glossary of agriculture", "Glossary of urban planning", "Outline of tourism",
        ("Human geography", 1), ("Demography", 1), ("Human migration", 1), ("Cultural geography", 1),
        ("Economic geography", 2), ("Urban geography", 2), ("Urban planning", 1), ("Political geography", 2),
        ("Geopolitics", 1), ("Development economics", 1), ("International development", 1),
        ("Agricultural geography", 1), ("Agriculture and the environment", 1), ("Food security", 1),
        ("Tourism geography", 1), ("Types of tourism", 1), ("Globalization", 1), ("Settlement geography", 1)],
    "cat-integrated": [
        "Index of environmental articles", "Index of sustainability articles", "Outline of sustainability",
        "Glossary of environmental science", "Index of energy articles",
        ("Sustainable development", 1), ("Environmental issues", 1), ("Disaster management", 1),
        ("Natural resource management", 1), ("Human impact on the environment", 1),
        ("Climate change adaptation", 1), ("Climate change mitigation", 1), ("Environmental planning", 1),
        ("Water management", 1), ("Land use", 2)],
    "cat-technical": [
        "Glossary of cartography", "Outline of cartography", "Index of geographic information system articles",
        "Glossary of statistics", "Outline of remote sensing",
        ("Cartography", 1), ("Map projections", 1), ("Geographic information systems", 2), ("Remote sensing", 2),
        ("Satellite navigation", 1), ("Geodesy", 1), ("Spatial analysis", 2), ("Surveying", 1),
        ("Geographic coordinate systems", 1)],
    "cat-regional": [
        ("Regional geography", 2), ("Regions", 1), ("Regionalism (international relations)", 1),
        ("Economic regions", 1), ("Cultural regions", 1), ("Trade blocs", 1), ("Climatic regions", 1),
        ("Ecoregions", 0), ("Biogeographic realms", 1)],
    "cat-core": [
        "Outline of geography", ("Geography terminology", 1), ("Geography", 1), ("Spatial concepts", 1),
        ("Geographical technology", 1), ("Systems theory", 0), ("Scale (geography)", 1)],
}
SKIP_SUBCAT = re.compile(r"(?i)\bby\b|people|geographers|scientists|journals|organi[sz]ations|stubs|images|books|"
                         r"films|software|companies|institut|societies|awards|events|in fiction|history of| in | of the ")
SKIP_TITLE = re.compile(r"(?i)^(list|lists|index|outline|glossary|history|timeline|bibliography|portal|geography of|"
                        r"climate of|geology of|economy of|demographics of|tourism in|agriculture in)\b|^\d|\d{4}| (in|of) [A-Z]")
SKIP_DESC = re.compile(r"(?i)^(sovereign state|country|city|town|village|capital|human settlement|river in|mountain|"
                       r"island|lake in|journal|scientific journal|academic journal|.*\borgani[sz]ation\b|company|"
                       r"genus|species|family of|wikimedia|.*\b(born|died) \d|.*\(\d{4}[–-]\d{0,4}\)|.*(film|album|novel|"
                       r"video game|software|satellite launched))")

lock = threading.Lock()


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".%d.tmp" % threading.get_ident())
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def gh(*args, body=None):
    r = subprocess.run(["gh", "api", *args] + (["--input", "-"] if body is not None else []),
                       input=json.dumps(body).encode() if body is not None else None, capture_output=True)
    if r.returncode:
        raise RuntimeError("gh %s: %s" % (args[:2], r.stderr.decode(errors="replace")[:300]))
    return r.stdout.decode("utf-8-sig")


def api_key():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            os.environ["ANTHROPIC_API_KEY"] = winreg.QueryValueEx(k, "ANTHROPIC_API_KEY")[0]
    return os.environ["ANTHROPIC_API_KEY"]


throttle = threading.Lock()


def wiki(**q):
    """All workers share one polite request at a time; Wikipedia answered 429 to parallel fetching."""
    q.update(format="json", formatversion=2, maxlag=5)
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(q)
    for i in range(10):
        with throttle:
            time.sleep(1.2)
            try:
                request = urllib.request.Request(url, headers={"User-Agent": "TGeoAtlas-discovery/1.0"})
                with urllib.request.urlopen(request, timeout=60) as r:
                    reply = json.load(r)
                if reply.get("error", {}).get("code") != "maxlag":
                    return reply
                wait = 10
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                code = getattr(e, "code", None)
                if i == 9 or code not in (None, 429, 500, 502, 503):
                    raise
                after = getattr(e, "headers", None) and e.headers.get("retry-after")
                wait = int(after) if str(after).isdigit() else 30 * (i + 1)
                print("Wikipedia asked to wait", wait, "s", flush=True)
            time.sleep(min(wait, 600))
    raise RuntimeError("Wikipedia busy")

def norm(name):
    s = re.sub(r"\s*\([^)]*\)", "", name).lower().replace("-", " ").replace("’", "'")
    s = " ".join(re.sub(r"[^\w\s']", " ", s).split())
    words = s.split()
    if words:
        w = words[-1]
        if w.endswith("ies") and len(w) > 4:
            w = w[:-3] + "y"
        elif w.endswith(("ches", "shes", "sses", "xes")):
            w = w[:-2]
        elif w.endswith("s") and not w.endswith(("ss", "us", "is")):
            w = w[:-1]
        words[-1] = w
    return " ".join(words)


def cached(name, make):
    path = RUN / (name + ".json")
    if path.exists():
        return load(path)
    value = make()
    save(path, value)
    return value


def key(text):
    return hashlib.sha1(text.encode()).hexdigest()[:12]


def query(**q):
    """One Wikipedia query with continuation followed; returns the list of response 'query' blocks."""
    out, cont = [], {}
    while True:
        reply = wiki(action="query", **q, **cont)
        if "error" in reply:
            raise RuntimeError(reply["error"])
        out.append(reply.get("query", {}))
        cont = reply.get("continue")
        if not cont:
            return out


# ---------- inputs ----------
def main_file(path, ref="main"):
    return cached("input/%s-%s" % (ref.replace("/", "_"), Path(path).stem), lambda: json.loads(
        gh("-H", "Accept: application/vnd.github.raw", "repos/%s/contents/%s?ref=%s" % (REPO, path, ref))))


def core():
    data = {n: main_file("03_Atlas_Core/data/%s.json" % n) for n in ("concepts", "categories", "memberships", "headings")}
    data["overlay"] = main_file("03_Atlas_Core/taxonomy/overlay.json")
    data["gapfill"] = main_file("03_Atlas_Core/proposals/gapfill-01/candidate.json", "claude/gap-fill-sources")
    data["coverage"] = main_file("08_Tools/coverage/coverage.json", "claude/coverage-gap-audit")
    return data


def parents(data):
    """id -> (label, root branch) for every category and heading a candidate may be filed under."""
    cats = {c["id"]: c for c in data["categories"]}
    anchor = {c["anchor"]: c["id"] for c in data["categories"]}
    member = {m["concept_id"]: m["category_id"] for m in data["memberships"] if m.get("role") == "primary"}
    nav = {h["id"]: h for h in data["headings"] + data["overlay"].get("categories", [])}

    def root(node, seen=()):
        if node in seen:
            return None
        if node in cats:
            up = cats[node]["parents"]
            return root(up[0], seen + (node,)) if up else node
        if node in nav:
            return root(nav[node]["parent"], seen + (node,))
        return root(anchor.get(node) or member.get(node), seen + (node,)) if node in anchor or node in member else None

    out = {i: (c["label"], root(i)) for i, c in cats.items()}
    out.update({i: (h["label"]["en"], root(i)) for i, h in nav.items()})
    return {i: v for i, v in out.items() if v[1]}


def existing(data):
    names = {}
    for c in data["concepts"]:
        for n in [c["label"]["en"], c["label"].get("th")] + c.get("aliases", []):
            if n:
                names[norm(n)] = c["id"]
    for c in data["gapfill"]["concepts"]:
        names.setdefault(norm(c["label"]["en"]), c["provisional_id"])
    return names


# ---------- fetch ----------
def category(name, depth, seen):
    titles = []
    if name in seen:
        return titles
    seen.add(name)
    found = cached("wiki/cat-" + key(name), lambda: [m for block in query(
        list="categorymembers", cmtitle="Category:" + name, cmlimit=500, cmtype="page|subcat")
        for m in block.get("categorymembers", [])])
    for m in found:
        if m["ns"] == 0:
            titles.append(m["title"])
        elif depth and m["ns"] == 14 and not SKIP_SUBCAT.search(m["title"][9:]):
            titles += category(m["title"][9:], depth - 1, seen)
    return titles


def links(title):
    return cached("wiki/links-" + key(title), lambda: sorted({
        l["title"] for block in query(titles=title, prop="links", plnamespace=0, pllimit=500, redirects=1)
        for page in block.get("pages", []) for l in page.get("links", [])}))


def fetch_branch(branch):
    found, empty = collections.defaultdict(set), []
    seen = set()
    for seed in SEEDS[branch]:
        walked = isinstance(seed, tuple) and seed[0] in seen  # already covered by a parent category
        if isinstance(seed, tuple):
            source, titles = "Category:" + seed[0], category(seed[0], seed[1], seen)
        else:
            source, titles = seed, links(seed)
        if not titles and not walked:
            empty.append(source)
        for t in titles:
            if not SKIP_TITLE.search(t):
                found[t].add(source)
        print(branch, source, len(titles), flush=True)
    return {t: sorted(s) for t, s in found.items()}, empty


def describe(titles):
    """title -> {title (after redirects), desc, th, langs}; None when missing or a disambiguation page."""
    def batch(chunk):
        def make():
            moved, pages = {}, {}
            for block in query(titles="|".join(chunk), redirects=1,
                               prop="description|langlinks|langlinkscount|pageprops",
                               lllang="th", lllimit=500, ppprop="disambiguation"):
                for step in block.get("normalized", []) + block.get("redirects", []):
                    moved[step["from"]] = step["to"]
                for page in block.get("pages", []):
                    pages.setdefault(page["title"], {}).update(page)
            out = {}
            for t in chunk:
                end = t
                for _ in range(3):
                    end = moved.get(end, end)
                p = pages.get(end)
                ok = p and not p.get("missing") and "disambiguation" not in p.get("pageprops", {})
                out[t] = {"title": end, "desc": p.get("description", ""), "langs": p.get("langlinkscount", 0),
                          "th": (p.get("langlinks") or [{}])[0].get("title", "")} if ok else None
            return out
        return cached("wiki/info-" + key("|".join(chunk)), make)

    titles = sorted(t for t in titles if "|" not in t)
    result = {}
    with cf.ThreadPoolExecutor(3) as pool:
        for i, part in enumerate(pool.map(batch, [titles[i:i + 50] for i in range(0, len(titles), 50)])):
            result.update(part)
            if i % 40 == 0:
                print("described", len(result), "/", len(titles), flush=True)
    return result


def fetch():
    data = core()
    known = existing(data)
    with cf.ThreadPoolExecutor(3) as pool:
        by_branch = dict(zip(SEEDS, pool.map(fetch_branch, SEEDS)))
    pool_ = collections.defaultdict(lambda: {"sources": set(), "branches": set()})
    for branch, (found, _) in by_branch.items():
        for t, sources in found.items():
            pool_[t]["sources"].update(sources)
            pool_[t]["branches"].add(branch)
    for topic in data["coverage"]["topics"]:
        if topic["status"] == "missing":
            pool_[topic["name"]]["sources"].add("iGeo syllabus (PR 77)")
    out, dropped = {}, collections.Counter()
    for raw, hit in pool_.items():
        n = norm(raw)
        if not n or n in known:
            dropped["already in Core or PR 78"] += 1
            continue
        row = out.setdefault(n, {"en": raw, "th": "", "desc": "", "langs": 0, "sources": set(),
                                 "branches": set(), "wikipedia": bool(hit["branches"])})
        row["sources"] |= hit["sources"]
        row["branches"] |= hit["branches"]
    rows = [dict(r, sources=sorted(r["sources"]), branches=sorted(r["branches"])) for r in out.values()]
    save(RUN / "pool.json", {"rows": sorted(rows, key=lambda r: r["en"]), "dropped": dropped,
                             "empty_seeds": {b: e for b, (_, e) in by_branch.items() if e}})
    print("pool", len(rows), dict(dropped))

# ---------- model ----------
def spent():
    p = RUN / "usage.jsonl"
    return sum(json.loads(l)["cost"] for l in p.read_text().splitlines()) if p.exists() else 0.0


reserved = [0.0]


def ask(name, model, system, text, max_out):
    out = RUN / "answers" / (name + ".json")
    if out.exists():
        return load(out)
    pin, pout = PRICES[model]
    worst = len(system + text) / 1.5 * pin / 1e6 + max_out * pout / 1e6
    with lock:
        if spent() + reserved[0] + worst > CAP:
            raise RuntimeError("API cap $%.2f reached at $%.3f" % (CAP, spent()))
        reserved[0] += worst
    try:
        body = json.dumps({"model": model, "max_tokens": max_out, "system": system + " Reply with JSON only.",
                           "messages": [{"role": "user", "content": text}]}).encode()
        headers = {"x-api-key": api_key(), "anthropic-version": "2023-06-01", "content-type": "application/json"}
        for i in range(10):
            try:
                with urllib.request.urlopen(urllib.request.Request(
                        "https://api.anthropic.com/v1/messages", data=body, headers=headers), timeout=600) as r:
                    j = json.load(r)
                break
            except urllib.error.HTTPError as e:
                if e.code not in (408, 429, 500, 502, 503, 529) or i == 9:
                    raise RuntimeError("HTTP %s: %s" % (e.code, e.read()[:400]))
                time.sleep(int(e.headers.get("retry-after") or 0) or 15 * (i + 1))
        u = j["usage"]
        with lock:
            RUN.mkdir(exist_ok=True)
            with open(RUN / "usage.jsonl", "a") as f:
                f.write(json.dumps({"call": name, "model": model, "in": u["input_tokens"], "out": u["output_tokens"],
                                    "cost": (u["input_tokens"] * pin + u["output_tokens"] * pout) / 1e6}) + "\n")
    finally:
        with lock:
            reserved[0] -= worst
    reply = "".join(b.get("text", "") for b in j["content"] if b.get("type") == "text")
    try:
        data = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
    except ValueError:
        print(name, "unreadable answer, stop=%s" % j.get("stop_reason"), flush=True)
        return {}  # not cached, so a rerun asks again
    save(out, data)
    print(name, "$%.3f" % spent(), flush=True)
    return data


def frame(data):
    where = parents(data)
    tree = "\n".join("%s = %s [%s]" % (i, label, root[4:]) for i, (label, root) in where.items())
    names = "; ".join(sorted(c["label"]["en"] for c in data["concepts"]))
    return where, ("You help build an atlas of geography for International Geography Olympiad (iGeo) students.\n"
                   "Parent nodes (id = name [branch]):\n" + tree + "\nConcepts already in the atlas: " + names + "\n")


JUDGE = ("For each numbered candidate decide whether it is a distinct standard geography concept (a term, process, "
         "landform type, model, method or classification a textbook would define) that is missing from the atlas. "
         "Score 3 = core olympiad knowledge, 2 = useful at olympiad level, 1 = specialist. Leave out: named places, "
         "people, organisations, named events, works, other disciplines' terms with no geographic use, list or "
         "overview titles, and synonyms of concepts already in the atlas. Choose the most specific parent by academic "
         'knowledge. Be strict: the lists are noisy, so most candidates should be left out; keep only what an '
         'olympiad geography glossary would include. Return compact JSON on one line, no spaces: '
         '{"r":[[number,score,"parent_id"],...]} with only the candidates you keep.')


def recall(data, system, where):
    """Ask per parent node for standard concepts still missing, to catch what the lists did not."""
    under = {m["concept_id"]: m["category_id"] for m in data["memberships"] if m.get("role") == "primary"}
    label = {c["id"]: c["label"]["en"] for c in data["concepts"]}
    cats = [c["id"] for c in data["categories"]]

    def one(cat):
        have = "; ".join(sorted(label[i] for i, c in under.items() if c == cat and i in label))
        ans = ask("recall-" + cat, HAIKU, system, "Name up to 80 standard concepts of %s that an olympiad student "
                  "should know and that are NOT in the atlas. Use the usual English Wikipedia article title. Filed "
                  'there now: %s\nReturn {"terms":["..."]}' % (where[cat][0], have or "nothing"), 9000)
        return [(t, where[cat][1]) for t in ans.get("terms", []) if isinstance(t, str) and len(t) < 90]

    with cf.ThreadPoolExecutor(3) as pool:
        return [x for part in pool.map(one, cats) for x in part]


def judge():
    data = core()
    where, system = frame(data)
    pooled = load(RUN / "pool.json")
    rows = {norm(r["en"]): r for r in pooled["rows"]}
    known = existing(data)
    for term, branch in recall(data, system, where):
        n = norm(term)
        if not n or n in known or SKIP_TITLE.search(term):
            continue
        row = rows.setdefault(n, {"en": term, "th": "", "desc": "", "langs": 0, "sources": [],
                                  "branches": [branch], "wikipedia": False})
        if "model recall" not in row["sources"]:
            row["sources"] = row["sources"] + ["model recall"]
    rows = sorted(rows.values(), key=lambda r: (r["branches"], r["en"]))

    def one(chunk):
        listing = "\n".join("%d. %s" % (i, r["en"]) for i, r in enumerate(chunk))
        ans = ask("judge-" + key(listing), HAIKU, system, JUDGE + "\n\n" + listing, 9000)
        out = []
        for item in ans.get("r", []):
            try:
                i, score, parent = int(item[0]), int(item[1]), str(item[2])
                if 1 <= score <= 3 and parent in where and i >= 0:
                    out.append(dict(chunk[i], score=score, parent=parent, branch=where[parent][1]))
            except (ValueError, TypeError, IndexError):
                pass
        return out

    with cf.ThreadPoolExecutor(3) as pool:
        kept = [x for part in pool.map(one, [rows[i:i + 150] for i in range(0, len(rows), 150)]) for x in part]
    print("judged", len(rows), "kept", len(kept), "$%.3f" % spent(), flush=True)
    # Look up only the kept names: Wikipedia redirects merge synonyms, and give descriptions and Thai titles.
    wanted = [r for r in kept if r["score"] >= 2 or len(r["sources"]) > 1]
    info = describe({r["en"] for r in wanted})
    core_info = describe({c["label"]["en"] for c in data["concepts"]})
    known_titles = {norm(v["title"]) for v in core_info.values() if v}
    merged, dropped = {}, collections.Counter(pooled["dropped"])
    for r in sorted(kept, key=lambda r: (-r["score"], r["en"])):
        page = info.get(r["en"])
        if page:
            r = dict(r, en=page["title"], desc=page["desc"], th=page["th"], langs=page["langs"], wikipedia=True)
        elif r["en"] in info:
            r = dict(r, wikipedia=False)
        n = norm(r["en"])
        if n in known or n in known_titles:
            dropped["redirects to an atlas concept"] += 1
        elif page and (SKIP_DESC.search(r["desc"]) or SKIP_TITLE.search(r["en"])):
            dropped["not a concept (rule)"] += 1
        elif n in merged:
            merged[n]["sources"] = sorted(set(merged[n]["sources"]) | set(r["sources"]))
        else:
            merged[n] = r
    save(RUN / "pool.json", dict(pooled, dropped=dropped))
    save(RUN / "judged.json", list(merged.values()))
    print("candidates", len(merged), "$%.3f" % spent())

def rank(r):
    return (-r["score"], "iGeo syllabus (PR 77)" not in r["sources"], -len(r["sources"]), -r["langs"], r["en"])


def review():
    """Sonnet re-checks the top of each branch list: duplicates under another name, score and parent."""
    data = core()
    where, system = frame(data)
    rows = load(RUN / "judged.json")
    top = sorted((r for r in rows if r["score"] >= REVIEW_MIN), key=lambda r: (r["branch"], rank(r)))

    def one(chunk):
        listing = "\n".join("%d. %s — %s | score %d, parent %s" % (i, r["en"], r["desc"][:80], r["score"], r["parent"])
                            for i, r in enumerate(chunk))
        ans = ask("review-" + key(listing), SONNET, system,
                  "A first pass proposed these additions. Correct it. Drop an item (score 0) if it is not a concept, is "
                  "a synonym or trivial variant of an atlas concept or of another item here, or is not geography. "
                  "Score strictly: 3 only for what an iGeo competitor is expected to know.\n" + listing +
                  '\nReturn {"r":[[number,score,"parent_id"],...]} for every item, as compact JSON on one line.', 8000)
        seen = {}
        for item in ans.get("r", []):
            try:
                seen[chunk[int(item[0])]["en"]] = (int(item[1]), str(item[2]))
            except (ValueError, TypeError, IndexError):
                pass
        return seen

    verdict = {}
    with cf.ThreadPoolExecutor(3) as pool:
        for part in pool.map(one, [top[i:i + 100] for i in range(0, len(top), 100)]):
            verdict.update(part)
    out = []
    for r in rows:
        if r["en"] in verdict:
            score, parent = verdict[r["en"]]
            if score <= 0:
                continue
            parent = parent if parent in where else r["parent"]
            r = dict(r, score=min(score, 3), parent=parent, branch=where[parent][1], reviewed=True)
        out.append(r)
    save(RUN / "reviewed.json", out)
    print("reviewed", len(verdict), "remaining", len(out), "$%.3f" % spent())


# ---------- report ----------
def report():
    data = core()
    where = parents(data)
    pooled = load(RUN / "pool.json")
    rows = sorted(load(RUN / "reviewed.json"), key=rank)
    cost = spent()
    counts, lines = {}, []
    for b in SEEDS:
        mine = sorted((r for r in rows if r["branch"] == b), key=lambda r: (not r.get("reviewed"), rank(r)))
        counts[b] = {"all": len(mine), "reviewed": sum(bool(r.get("reviewed")) for r in mine),
                     **{"score_%d" % s: sum(r["score"] == s for r in mine) for s in (3, 2, 1)}}
        lines += ["", "## %s (%d candidates)" % (where[b][0], len(mine)), "",
                  "| # | Concept | Thai (Wikipedia) | Score | Proposed parent |", "|---|---|---|---|---|"]
        lines += ["| %d | %s | %s | %d | %s |" % (i, r["en"].replace("|", "/"), r["th"].replace("|", "/"),
                                                  r["score"], where[r["parent"]][0]) for i, r in enumerate(mine[:60], 1)]
    head = ["# Concept discovery 01 (candidate)", "",
            "Names of standard geography concepts not found in Core or in the PR 78 proposals. No claims, no IDs, "
            "Core unchanged. API spend: $%.2f." % cost, "",
            "Scores and parents are model judgments. Everything the first pass scored 2 or 3 had a second (Sonnet) "
            "pass (`reviewed` in candidates.json). Synonyms may remain. Sources are names only, not evidence.", "",
            "| Branch | Candidates | Score 3 | Score 2 | Score 1 | Sonnet-reviewed |", "|---|---|---|---|---|---|"]
    head += ["| %s | %d | %d | %d | %d | %d |" % (where[b][0], c["all"], c["score_3"], c["score_2"], c["score_1"],
                                                 c["reviewed"]) for b, c in counts.items()]
    head += ["", "Pool dropped before judging: " + ", ".join("%s %d" % kv for kv in pooled["dropped"].items()) + ".",
             "Seed pages that returned nothing: " + (json.dumps(pooled["empty_seeds"], ensure_ascii=False)
                                                     if pooled["empty_seeds"] else "none") + ".",
             "", "Top 60 per branch below; the full list is in `candidates.json`."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "REPORT.md").write_text("\n".join(head + lines) + "\n", encoding="utf-8")
    save(OUT / "candidates.json", {"schema": "concept-discovery/1", "status": "candidate_not_ingested",
                                   "cost_usd": round(cost, 3), "counts": counts,
                                   "candidates": [{"label": {"en": r["en"], "th": r["th"]}, "description": r["desc"],
                                                   "score": r["score"], "parent": r["parent"],
                                                   "branch": r["branch"], "reviewed": bool(r.get("reviewed")),
                                                   "has_wikipedia_article": r["wikipedia"], "sources": r["sources"]}
                                                  for r in rows]})
    print(json.dumps(counts, indent=1), "\n$%.3f" % cost)


# ---------- publish ----------
def publish():
    repo = "repos/%s" % REPO
    exists = True
    try:
        head = json.loads(gh(repo + "/git/ref/heads/" + BRANCH))["object"]["sha"]
    except RuntimeError:
        head, exists = json.loads(gh(repo + "/git/ref/heads/main"))["object"]["sha"], False
    tree = []
    for path in (Path(__file__).resolve(), OUT / "candidates.json", OUT / "REPORT.md"):
        blob = json.loads(gh(repo + "/git/blobs", body={
            "content": base64.b64encode(path.read_bytes()).decode(), "encoding": "base64"}))["sha"]
        tree.append({"path": path.relative_to(ROOT).as_posix(), "mode": "100644", "type": "blob", "sha": blob})
    change = gh("-H", "Accept: application/vnd.github.raw", repo + "/contents/CHANGELOG.md?ref=" + head)
    if "concept discovery 01" not in change:
        note = ("## Unreleased: concept discovery 01 (candidate)\n\n- `08_Tools/discovery/discover.py` lists "
                "standard concepts missing from Core per primary branch; output in "
                "`03_Atlas_Core/proposals/discovery-01/`. Core unchanged.\n\n")
        at = change.find("\n## ")
        change = change[:at + 1] + note + change[at + 1:] if at >= 0 else change + "\n" + note
        tree.append({"path": "CHANGELOG.md", "mode": "100644", "type": "blob", "content": change})
    base = json.loads(gh(repo + "/git/commits/" + head))["tree"]["sha"]
    new_tree = json.loads(gh(repo + "/git/trees", body={"base_tree": base, "tree": tree}))["sha"]
    commit = json.loads(gh(repo + "/git/commits", body={
        "message": "Concept discovery 01: candidate concepts missing from Core\n\n"
                   "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>",
        "tree": new_tree, "parents": [head]}))["sha"]
    if exists:
        gh(repo + "/git/refs/heads/" + BRANCH, "-X", "PATCH", body={"sha": commit})
    else:
        gh(repo + "/git/refs", body={"ref": "refs/heads/" + BRANCH, "sha": commit})
    print("pushed", commit)


def test():
    assert norm("River deltas") == norm("River delta (landform)") == "river delta"
    assert norm("Cities") == "city" and norm("Marshes") == "marsh" and norm("Focus") == "focus"
    assert SKIP_TITLE.search("List of rivers") and SKIP_TITLE.search("Geography of Thailand")
    assert not SKIP_TITLE.search("Rain shadow")
    assert SKIP_DESC.search("Scientific journal") and SKIP_DESC.search("German geographer (born 1893)")
    assert not SKIP_DESC.search("Landform created by deposition")
    data = {"categories": [{"id": "cat-a", "label": "A", "parents": [], "anchor": "G1"},
                           {"id": "cat-b", "label": "B", "parents": ["cat-a"], "anchor": "G2"}],
            "memberships": [{"concept_id": "G3", "category_id": "cat-b", "role": "primary"}],
            "headings": [{"id": "N1", "label": {"en": "H"}, "parent": "G3"}], "overlay": {}}
    assert parents(data)["N1"] == ("H", "cat-a")
    print("ok")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    socket.setdefaulttimeout(60)
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    steps = {"fetch": fetch, "judge": judge, "review": review, "report": report}
    if mode == "all":
        for f in steps.values():
            f()
    elif mode in {**steps, "publish": publish, "test": test}:
        {**steps, "publish": publish, "test": test}[mode]()
    else:
        raise SystemExit(__doc__)
