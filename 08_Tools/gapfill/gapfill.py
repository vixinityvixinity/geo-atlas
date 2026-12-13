"""Fill syllabus gaps (coverage.json) from Wikipedia, the references it cites, and unread textbook pages.

  python gapfill.py fetch|draft|verify|report|all [--top 50]
  python gapfill.py publish

Candidate only: never writes Core, allocates no permanent IDs. A claim or link is kept only when its quote is found
verbatim in a fetched cited reference and a model check agrees; Wikipedia-only and textbook-only items are held.
Every step is cached under run/, so a rerun costs nothing. API spend is capped at CAP.
"""
import base64
import collections
import concurrent.futures
import hashlib
import html
import io
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RUN = HERE / "run"
OUT = ROOT / "03_Atlas_Core" / "proposals" / "gapfill-01"
REPO, BASE_BRANCH, BRANCH = "vixinityvixinity/geo-atlas", "claude/coverage-gap-audit", "claude/gap-fill-sources"
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
PRICES = {HAIKU: (0.10, 0.50), SONNET: (2.0, 10.0)}  # $/M in, out
PRIOR = 1.721  # spent by the first run (58 gaps)
CAP = PRIOR + 3.0  # this run may add $3
ACCEPTED = ("cited_reference", "wikipedia")
GENERIC = {"resources", "natural environment", "system", "sustainability"}  # too broad to be a map edge
AGENT = "TGeoAtlas-gapfill/1.0"


def load(path, default=None):
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else default


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def sid(prefix, *parts):
    return prefix + hashlib.sha1("|".join(parts).encode()).hexdigest()[:10]


def gh(*args, body=None):
    r = subprocess.run(["gh", "api", *args] + (["--input", "-"] if body is not None else []),
                       input=json.dumps(body).encode() if body is not None else None, capture_output=True)
    if r.returncode:
        raise RuntimeError("gh %s: %s" % (args[:2], r.stderr.decode(errors="replace")[:300]))
    return r.stdout.decode("utf-8-sig")


# ---------- model ----------
def usage():
    p = RUN / "usage.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def spent():
    return sum(u["cost"] for u in usage())


def api_key():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            os.environ["ANTHROPIC_API_KEY"] = winreg.QueryValueEx(k, "ANTHROPIC_API_KEY")[0]
    return os.environ["ANTHROPIC_API_KEY"]


def ask(name, model, system, text, max_out=8000):
    """One cached JSON answer; the cap is checked against a worst-case estimate before the call."""
    out = RUN / "answers" / (name + ".json")
    if out.exists():
        return load(out)
    pin, pout = PRICES[model]
    worst = len(system + text) / 1.5 * pin / 1e6 + max_out * pout / 1e6
    if spent() + worst > CAP:
        raise SystemExit("API cap: spent $%.3f, next call could reach $%.3f" % (spent(), spent() + worst))
    body = json.dumps({"model": model, "max_tokens": max_out, "system": system + " Reply with JSON only.",
                       "messages": [{"role": "user", "content": text}]}).encode()
    headers = {"x-api-key": api_key(), "anthropic-version": "2023-06-01", "content-type": "application/json"}
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(
                    "https://api.anthropic.com/v1/messages", data=body, headers=headers), timeout=600) as r:
                j = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code not in (408, 429, 500, 502, 503, 529) or i == 4:
                raise RuntimeError("HTTP %s: %s" % (e.code, e.read()[:400]))
            time.sleep(int(e.headers.get("retry-after") or 0) or 10 * (i + 1))
    u = j["usage"]
    tin = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
    RUN.mkdir(exist_ok=True)
    with open(RUN / "usage.jsonl", "a") as f:
        f.write(json.dumps({"call": name, "model": model, "in": tin, "out": u["output_tokens"],
                            "cost": (tin * pin + u["output_tokens"] * pout) / 1e6}) + "\n")
    reply = "".join(b.get("text", "") for b in j["content"] if b.get("type") == "text")
    try:
        data = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
    except ValueError:
        print(name, "unreadable answer, stop=%s" % j.get("stop_reason"), flush=True)
        data = {}
    save(out, data)
    print(name, tin, u["output_tokens"], "$%.3f" % spent(), flush=True)
    return data


# ---------- web ----------
def get(url, timeout=30, limit=6_000_000):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("not a web url")
    if not all(x[4][0] and __import__("ipaddress").ip_address(x[4][0]).is_global
               for x in socket.getaddrinfo(parts.hostname, None)):
        raise ValueError("not a public host")
    url = urllib.parse.quote(url, safe=":/?&=#%+,;@()!$'*~-._")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=timeout) as r:
        return r.read(limit), r.headers.get_content_type(), r.headers.get_content_charset() or "utf-8"


def get_json(url):
    for i in range(8):
        try:
            data, _, _ = get(url)
            return json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == 7:
                raise
            wait = e.headers.get("retry-after") or ""
            time.sleep(min(int(wait) if wait.isdigit() else 20 * 2 ** i, 600) + 1)


def wiki(**q):
    q.update(format="json", formatversion=2)
    time.sleep(2)  # stay under Wikipedia's rate limit over hundreds of topics
    return get_json("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(q))


def text_of(fragment):
    fragment = re.sub(r"(?s)<(script|style|sup|table|nav|header|footer|noscript)\b.*?</\1>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def paragraphs(page):
    """(section title, redirect anchor, text, cite ids) per paragraph of a parsed article."""
    out, title = [], "Lead"
    for piece in re.split(r"(?=<h2[\s>])", page):
        head = re.match(r"<h2[^>]*>(.*?)</h2>", piece, re.S)
        if head:
            title = text_of(head.group(1))
        for tag, inner in re.findall(r"<(p|li|h3)\b[^>]*>(.*?)</\1>", piece, re.S):
            text = re.sub(r"\s+([.,;:])", r"\1", text_of(inner))
            if tag == "p" and len(text) > 80:
                out.append((title, text, re.findall(r'href="#(cite_note-[^"]+)"', inner)))
    return out


def reference(page, note):
    m = re.search(r'<li id="%s"[^>]*>(.*?)</li>' % re.escape(note), page, re.S)
    if not m:
        return None
    body = m.group(1)
    for anchor in re.findall(r'href="#(CITEREF[^"]+)"', body):  # short footnotes point at a bibliography entry
        c = re.search(r'<cite[^>]*id="%s"[^>]*>(.*?)</cite>' % re.escape(anchor), page, re.S)
        if c:
            body += c.group(1)
    links = [html.unescape(u) for u in re.findall(r'href="((?:https?:)?//[^"]+)"', body)]
    links = ["https:" + u if u.startswith("//") else u for u in links]
    doi = next((urllib.parse.unquote(u.split("doi.org/", 1)[1]) for u in links if "doi.org/" in u), None)
    skip = ("wikipedia.org", "wikimedia.org", "wikidata.org", "doi.org", "books.google", "youtube.", "youtu.be",
            "worldcat.org", "semanticscholar.org", "issn.org", "blogspot.", "wordpress.com", "medium.com", "quora.com",
            "reddit.com", "search.worldcat", "api.semantic", "twitter.com", "facebook.com")
    urls = [u for u in links if not any(s in u for s in skip)]
    urls.sort(key=lambda u: "web.archive.org" in u)
    cited = text_of(body).replace("Jump up to:", "").lstrip("^ abcdefgh")
    return {"doi": doi, "urls": urls[:3], "citation": cited[:300]} if doi or urls else None


def kind(url, doi):
    host = urllib.parse.urlsplit(url).hostname or ""
    if doi:
        return "doi"
    if re.search(r"(\.gov|\.edu|\.int|\.ac\.[a-z]{2}|\.gov\.[a-z]{2})$", host) or any(
            host.endswith(h) for h in ("un.org", "ipcc.ch", "fao.org", "worldbank.org", "oecd.org", "unesco.org")):
        return "official"
    return "web"


def document(url):
    """Readable paragraphs of a web page or PDF, cached outside the repository output."""
    path = RUN / "pages" / (sid("", url) + ".json")
    if path.exists():
        return load(path)
    try:
        data, ctype, charset = get(url)
        if data.startswith(b"%PDF"):
            import fitz
            with fitz.open(stream=data, filetype="pdf") as d:
                raw = "\n\n".join(d[i].get_text() for i in range(min(len(d), 40)))
            paras = [re.sub(r"\s+", " ", x.replace("-\n", "")).strip() for x in re.split(r"\n\s*\n|(?<=\.)\s*\n", raw)]
        else:
            page = data.decode(charset, errors="replace")
            paras = [text_of(x) for x in re.findall(r"<p\b[^>]*>(.*?)</p>", page, re.S | re.I)]
        out = {"paras": [x for x in paras if 80 <= len(x) <= 3000][:600], "error": None}
    except Exception as e:  # any dead, blocked or odd reference is simply not a source
        out = {"paras": [], "error": "%s: %s" % (type(e).__name__, str(e)[:150])}
    save(path, out)
    return out


def abstract(doi):
    path = RUN / "pages" / (sid("doi-", doi) + ".json")
    if path.exists():
        return load(path)
    out = {"paras": [], "oa": None, "title": None, "error": None}
    try:
        j = get_json("https://api.openalex.org/works/https://doi.org/" + urllib.parse.quote(doi, safe="/"))
        out["title"] = j.get("title")
        out["oa"] = (j.get("best_oa_location") or {}).get("pdf_url") or (j.get("open_access") or {}).get("oa_url")
        inv = j.get("abstract_inverted_index") or {}
        words = sorted((i, w) for w, pos in inv.items() for i in pos)
        if len(words) > 30:
            out["paras"] = [" ".join(w for _, w in words)]
    except Exception as e:
        out["error"] = "%s: %s" % (type(e).__name__, str(e)[:150])
    save(path, out)
    return out


STOP = {"of", "the", "and", "a", "in", "on", "to", "impacts", "impact", "system", "systems"}


def stems(name):
    return [w[:6] for w in re.findall(r"[a-z]+", name.lower()) if w not in STOP and len(w) > 2] or [name.lower()[:6]]


def passages(paras, keys, budget=1600):
    scored = []
    for i, p in enumerate(paras):
        low = p.lower()
        hit = sum(k in low for k in keys)
        if hit >= max(1, (len(keys) + 1) // 2):
            scored.append((-hit, i, p[:900]))
    picked, size = [], 0
    for _, i, p in sorted(scored):
        if size + len(p) > budget:
            continue
        picked.append((i, p))
        size += len(p)
    return "\n".join(p for _, p in sorted(picked))


def fetch_reference(ref, keys):
    tries = []
    if ref["doi"]:
        a = abstract(ref["doi"])
        link = "https://doi.org/" + ref["doi"]
        if a.get("oa"):
            tries.append((a["oa"], link, None))
        tries.append((None, link, a))
    tries += [(u, u, None) for u in ref["urls"]]
    for url, link, ready in tries:
        doc = ready or document(url)
        text = passages(doc["paras"], keys)
        if len(text) >= 150:
            return {"url": url or link, "link": link, "doi": ref["doi"], "kind": kind(link, ref["doi"]),
                    "part": "abstract" if ready else "full text", "citation": ref["citation"], "text": text}
    return None


# ---------- 1. gaps and articles ----------
def gaps(top):
    topics = load(ROOT / "08_Tools" / "coverage" / "coverage.json")["topics"]
    rest = [t for t in topics if t["status"] != "covered"]
    return rest[:top] + [t for t in rest[top:] if t.get("unread_pages")]  # plus every gap the unread pages mention


def candidates(name):
    hits = wiki(action="query", list="search", srsearch=name, srlimit=4)["query"]["search"]
    titles = list(dict.fromkeys([name] + [h["title"] for h in hits]))
    q = wiki(action="query", titles="|".join(titles), prop="extracts|pageprops", exintro=1, explaintext=1,
             exlimit=10, redirects=1)["query"]
    target = {r["from"]: r["to"] for r in q.get("redirects", [])}
    anchors = {r["to"]: r.get("tofragment") for r in q.get("redirects", [])}
    norm = {n["from"]: n["to"] for n in q.get("normalized", [])}
    pages = {p["title"]: p for p in q["pages"]}
    out = []
    for t in titles:
        t = norm.get(t, t)
        p = pages.get(target.get(t, t))
        if p and not p.get("missing") and "disambiguation" not in p.get("pageprops", {}) \
                and p["title"] not in [x["title"] for x in out]:
            out.append({"title": p["title"], "anchor": anchors.get(p["title"]),
                        "intro": (p.get("extract") or "")[:300].replace("\n", " ")})
    return out[:5]


PICK = ("You pick the Wikipedia article that defines an olympiad geography topic in the sense its theme implies. An "
        "article on a broader subject is acceptable only if it surely explains the topic (say its section name). "
        "Another sense, a different subject or a narrower special case is not acceptable; a wrong source is worse "
        "than none.")


def pick(topics, themes):
    out = {}
    for n in range(0, len(topics), 12):
        batch = topics[n:n + 12]
        rows = []
        for j, t in enumerate(batch):
            path = RUN / "cand" / ("%d.json" % t["i"])
            if not path.exists():
                save(path, candidates(t["name"]))
            t["cand"] = load(path)
            rows.append("## %d %s (theme: %s)\n%s" % (j, t["name"], themes.get(str(t["theme"]), "-"), "\n".join(
                "%d. %s: %s" % (k, c["title"], c["intro"]) for k, c in enumerate(t["cand"], 1))))
        ans = ask(sid("pick-", *[str(t["i"]) for t in batch]), HAIKU, PICK,
                  "\n\n".join(rows) + '\n\nReturn {"p":[{"i":0,"n":1,"section":"heading if broader, else empty"}]}, '
                                      "n=0 when none is acceptable.")
        chosen = {x.get("i"): x for x in ans.get("p", [])}
        refused = [j for j in range(len(batch)) if not chosen.get(j, {}).get("n")]
        if refused:  # second opinion on every refusal
            again = ask(sid("repick-", *[str(batch[j]["i"]) for j in refused]), SONNET, PICK,
                        "\n\n".join(rows[j] for j in refused) + '\n\nReturn {"p":[{"i":0,"n":1,"section":""}]} with i ' 
                        "as given in the heading, n=0 when none is acceptable.")
            chosen.update({x.get("i"): x for x in again.get("p", [])})
        for j, t in enumerate(batch):
            x = chosen.get(j, {})
            k = x.get("n") or 0
            if 0 < k <= len(t["cand"]):
                out[t["i"]] = dict(t["cand"][k - 1], section=x.get("section") or t["cand"][k - 1]["anchor"] or "")
    return out


PREFER = re.compile(r"definition|concept|overview|cause|effect|impact|process|mechanism|type|formation", re.I)
SKIP = re.compile(r"see also|reference|external|further|notes|bibliography|history|etymology|gallery|in popular", re.I)


def fetch_topic(t, art, textbook):
    path = RUN / "sources" / ("%d.json" % t["i"])
    if path.exists():
        return
    j = wiki(action="parse", page=art["title"], prop="text|revid", redirects=1, disabletoc=1)["parse"]
    page, rev = j["text"].replace("&#95;", "_"), j["revid"]
    paras = paragraphs(page)
    names = [t["name"], art["title"]]
    keys = stems(t["name"])
    order = list(dict.fromkeys(s for s, _, _ in paras if not SKIP.search(s)))
    want = art["section"].lower().replace("_", " ")
    chosen = [s for s in order if want and want in s.lower()]
    broad = not all(k in art["title"].lower() for k in keys)
    if not chosen:
        body = [s for s in order if s != "Lead"]
        if broad:  # the article is about something wider: take the sections that talk about the topic
            body.sort(key=lambda s: -sum(k in " ".join(x for y, x, _ in paras if y == s).lower() for k in keys))
        else:
            body.sort(key=lambda s: not PREFER.search(s))
        chosen = body[:3]
    sections = ["Lead"] + [s for s in chosen if s != "Lead"]
    use = [p for p in paras if p[0] in sections]
    if broad:
        use = [p for p in use if any(k in p[1].lower() for k in keys)] or use[:4]
    wtext, notes = [], []
    for s in sections:  # spread the budget over the sections
        size = 0
        for sec, text, cites in use:
            if sec == s and size < (1200 if s == "Lead" else 1100):
                wtext.append(text)
                size += len(text)
                notes += cites
    if len(set(notes)) < 8:  # few citations in the chosen sections: use the rest of the article as well
        notes += [n for _, text, cites in paras if any(k in text.lower() for k in keys) for n in cites]
    refs = [r for r in (reference(page, n) for n in list(dict.fromkeys(notes))[:30]) if r]
    refs.sort(key=lambda r: (not r["doi"], kind((r["urls"] or ["http://x"])[0], None) != "official"))
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        got = [x for x in ex.map(lambda r: fetch_reference(r, keys), refs[:18]) if x]
    got.sort(key=lambda x: ({"official": 0, "doi": 1, "web": 2}[x["kind"]], x["part"] != "full text"))
    sources = {"R%d" % k: x for k, x in enumerate(got[:5], 1)}
    url = "https://en.wikipedia.org/w/index.php?oldid=%s" % rev
    sources["W"] = {"url": url, "link": url, "kind": "wikipedia", "title": j["title"], "revision": rev,
                    "license": "CC BY-SA 4.0", "sections": sections, "text": "\n".join(wtext)[:4000]}
    terms = [x for x in {re.sub(r"\s+", "", t.get("th") or "")} if len(x) >= 5]
    for k, pid in enumerate(t.get("unread_pages", [])[:2], 1):
        ocr = textbook / pid / "paddle.txt"
        if ocr.exists() and terms:
            raw = ocr.read_text(encoding="utf-8", errors="replace")
            chunks = [c for c in re.split(r"\n\s*\n", raw) if any(x in re.sub(r"\s+", "", c) for x in terms)]
            text = "\n".join(chunks)[:1200] or raw[:1200]
            sources["B%d" % k] = {"kind": "textbook_ocr", "page_id": pid, "text": text,
                                  "note": "unverified OCR; needs a scan check"}
    save(path, {"topic": t["name"], "i": t["i"], "article": j["title"], "names": names, "refs_cited": len(refs),
                "sources": sources})
    print("fetched", t["name"], "->", j["title"], "refs %d/%d" % (len(got), len(refs)), flush=True)


def core():
    path = RUN / "core.json"
    if not path.exists():
        sha = json.loads(gh("repos/%s/commits/main" % REPO))["sha"]
        d = {"sha": sha}
        for n in ("concepts", "categories", "vocabulary", "memberships"):
            j = json.loads(gh("-H", "Accept: application/vnd.github.raw",
                              "repos/%s/contents/03_Atlas_Core/data/%s.json?ref=%s" % (REPO, n, sha)))
            d[n] = j if isinstance(j, list) else j.get(n, j)
        save(path, d)
    return load(path)


def fetch(top):
    RUN.mkdir(exist_ok=True)
    themes = load(ROOT / "08_Tools" / "coverage" / "coverage.json")["themes"]
    topics = gaps(top)
    arts = pick(topics, themes)
    books = ROOT / "02_OCR" / "outputs" / "ocr" / "batch" / "300dpi"
    for t in topics:
        if t["i"] in arts:
            try:
                fetch_topic(t, arts[t["i"]], books)
            except Exception as e:
                print("FAILED", t["name"], type(e).__name__, str(e)[:200], flush=True)
        else:
            print("no article", t["name"], flush=True)


# ---------- 2. draft ----------
DRAFT = """You draft candidate entries for a geography atlas used by Thai Geography Olympiad students.
Use only the given sources. R* are references cited by Wikipedia and are preferred; use W (Wikipedia) only when no R
source supports the point; B* are Thai textbook OCR pages. Every claim and link needs a quote copied EXACTLY, character
for character, from one source (one or two sentences, under 300 characters) that by itself supports it. Prefer
accepted academic knowledge. Never add knowledge the quote does not state.
claims: 2 to 5 short English statements about the topic itself: what it is, how it works, causes, effects. Items citing B
are held back; R* and W are both accepted, so read every R* source first and use W for what no R* source covers.
links: 0 to 6 relations between the topic ("T") and listed atlas concepts, only where the quote states the relation and
mentions the linked concept. from/to give the direction defined for the relation type. Never link on shared words or
shared category. If a source is about another sense or subject than the topic, ignore it."""


def squash(s):
    s = s.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "‐": "-", "‑": "-",
                                   "\xa0": " ", "­": None}))
    return re.sub(r"\s+", "", s).lower()


def related(data, concepts, own):
    text = " ".join(s["text"] for s in data["sources"].values()).lower()
    hits = []
    for c in concepts:
        if c["id"] == own:
            continue
        names = [c["label"].get("en") or ""] + (c.get("aliases") or [])
        n = sum(len(re.findall(r"\b%s(?:e?s)?\b" % re.escape(x.lower()), text)) for x in names
                if len(x) > 3 and x.isascii())
        if n:
            hits.append((-n, c["id"], names[0]))
    return [(i, en) for _, i, en in sorted(hits)[:40]]


def draft(top):
    d = core()
    vocab, cats = d["vocabulary"], d["categories"]
    types = "\n".join("%s: %s" % kv for kv in vocab["relationship_types"].items())
    catlist = "; ".join("%s %s" % (c["id"], c["label"]) for c in cats)
    byid = {c["id"]: c for c in d["concepts"]}
    for t in gaps(top):
        data = load(RUN / "sources" / ("%d.json" % t["i"]))
        if not data:
            continue
        own = (t.get("concept") or {}).get("id")
        near = related(data, d["concepts"], own)
        nearest = (t.get("nearest") or {}).get("id")
        if nearest in byid and nearest not in [i for i, _ in near]:
            near.append((nearest, byid[nearest]["label"].get("en")))
        text = "Topic T: %s (%s)\n\nRelation types (from to):\n%s\n\nAtlas concepts: %s\n" % (
            t["name"], t.get("th") or "-", types, "; ".join("%s %s" % x for x in near))
        if not own:
            text += "Node types: %s\nCategories: %s\n" % (", ".join(vocab["node_types"]), catlist)
        text += "\n".join("\n[%s] %s\n%s" % (k, s.get("citation") or s.get("title") or s.get("page_id"), s["text"])
                          for k, s in data["sources"].items())
        text += ('\n\nReturn {%s"claims":[{"statement":"","source":"R1","quote":""}],"links":[{"from":"T or G000000",'
                 '"type":"","to":"G000000 or T","source":"R1","quote":""}]}') % (
            "" if own else '"concept":{"th":"Thai term","type":"node type","category_id":""},')
        ask("draft-%d" % t["i"], HAIKU, DRAFT, text, max_out=5000)


BOOK = """You read OCR passages from unread pages of a Thai geography textbook. For each topic list what the passage itself
states about that topic (definition, mechanism, cause, effect), with a Thai quote copied exactly and a short English
statement. A passing mention, an example in a fieldwork project or a list entry states nothing: return no claim for it."""


def book(top):
    rows = {}
    for t in gaps(top):
        data = load(RUN / "sources" / ("%d.json" % t["i"]))
        for s in (data or {}).get("sources", {}).values():
            if s["kind"] == "textbook_ocr":
                rows.setdefault(t["name"], []).append(s)
    text = "\n\n".join("## %s | page %s\n%s" % (n, s["page_id"], s["text"]) for n, v in rows.items() for s in v)
    ans = ask(sid("book-", text), HAIKU, BOOK, text + '\n\nReturn {"c":[{"topic":"","page_id":"","statement":"",'
              '"quote":""}]}') if rows else {}
    kept = []
    for x in ans.get("c", []):
        if any(s["page_id"] == x.get("page_id") and squash(x.get("quote") or "?") in squash(s["text"])
               for s in rows.get(x.get("topic"), [])):
            kept.append(dict(x, gate="needs_scan_check", layer="textbook_claim_unverified"))
    return sorted(rows), kept


# ---------- 3. verify ----------
CHECK = """You verify atlas claims and links against a quoted source. Judge each item alone and strictly.
ok only if (a) the quote by itself states or directly implies the whole statement, or the relation of that type in that
direction between those two concepts, (b) the source is about the topic in its geography sense, not another sense,
subject or narrower special case, and (c) it is not scientifically wrong."""


def numbers(s):
    return set(re.findall(r"\d+(?:\.\d+)?", s.replace(",", "")))


def items(top):
    """Drafted claims and links that pass the deterministic gates; the rest with the reason."""
    d = core()
    byid = {c["id"]: c for c in d["concepts"]}
    types = d["vocabulary"]["relationship_types"]
    weak_hosts = {h for h, ok in load(RUN / "domains.json", {}).items() if not ok}
    good, bad = [], []
    for t in gaps(top):
        data = load(RUN / "sources" / ("%d.json" % t["i"]))
        ans = load(RUN / "answers" / ("draft-%d.json" % t["i"]))
        if not data or not ans:
            continue
        own = (t.get("concept") or {}).get("id") or sid("TGN-", t["name"])
        for n, x in enumerate([dict(c, k="claim") for c in ans.get("claims", [])]
                              + [dict(c, k="link") for c in ans.get("links", [])]):
            row = dict(x, key="%d.%d" % (t["i"], n), i=t["i"], topic=t["name"], concept=own)
            src = data["sources"].get(x.get("source"))
            quote = (x.get("quote") or "").strip()
            why = None
            if not src or len(quote) < 25 or squash(quote) not in squash(src["text"]):
                why = "quote not found in source"
            elif len(quote) > 400:
                why = "quote too long"
            elif x["k"] == "claim" and not numbers(x.get("statement", "")) <= numbers(quote):
                why = "number not in quote"
            elif x["k"] == "link":
                ends = [x.get("from"), x.get("to")]
                other = next((e for e in ends if e != "T"), None)
                if ends.count("T") != 1 or other not in byid or other == own or x.get("type") not in types:
                    why = "bad link ends or type"
                elif x["type"] == "associated_with":
                    why = "vague link type"
                elif (byid[other]["label"].get("en") or "").lower() in GENERIC:
                    why = "linked concept too broad"
                else:
                    name = lambda e: t["name"] if e == "T" else byid[e]["label"].get("en")
                    row["statement"] = "%s --%s (%s)--> %s" % (name(x["from"]), x["type"], types[x["type"]],
                                                               name(x["to"]))
                    row["from"], row["to"] = [own if e == "T" else e for e in ends]
                    labels = {k["id"]: k["label"] for k in d["categories"]}
                    place = next((labels.get(m["category_id"]) for m in d["memberships"] if m["concept_id"] == other), None)
                    row["context"] = "atlas concept %s is filed under %s (%s)" % (
                        name(other), place, byid[other].get("summary") or byid[other]["label"].get("th") or "-")
            if why:
                bad.append(dict(row, why=why))
            else:
                row["source_data"] = {k: v for k, v in src.items() if k != "text"}
                link = src.get("link") or ""
                if src["kind"] == "web":  # an archived page counts as the site it archived
                    row["source_data"]["kind"] = kind(re.sub(r"^https?://web\.archive\.org/web/[^/]+/(?=http)", "", link),
                                                      None)
                row["tier"] = {"wikipedia": "wikipedia", "textbook_ocr": "textbook_unverified"}.get(
                    src["kind"], "cited_reference")
                if any(w in link for w in WEAK) or (row["source_data"]["kind"] == "web" and host(link) in weak_hosts):
                    row["tier"] = "weak_source"
                good.append(row)
    return good, bad


def check_text(rows):
    out = []
    for r in rows:
        s = r["source_data"]
        out.append("key %s | topic: %s | source: %s\nstatement: %s\nquote: %s" % (
            r["key"], r["topic"], (s.get("citation") or s.get("title") or s.get("page_id"))[:200],
            r["statement"], r["quote"]) + ("\nnote: " + r["context"] if r.get("context") else ""))
    return "\n\n".join(out) + '\n\nReturn {"v":[{"key":"","ok":true,"why":"at most 10 words if not ok"}]}'


STRICT = CHECK + """
These items are permanent edges of a concept map. Also reject an edge that is true only of a narrower thing than the
named concept (soil salinisation is not "soil"), that rests on one study site or one method, that reads wrong or
backwards under the relation definition, or that a geography teacher would not draw between these two concepts.
The note says what the atlas means by the other concept; reject when the quote uses the word in another sense (the
duration of irrigation is not rainfall duration). Reject vague edges: "contributes_to", "associated_with",
"includes" or "depends_on" that names no clear mechanism or whose other end is a broad catch-all."""


def judge(rows, model, tag, size, system=CHECK):
    res = {}
    for n in range(0, len(rows), size):
        batch = rows[n:n + size]
        ans = ask(sid(tag, *[r["key"] + r["quote"] + r["statement"] for r in batch]), model, system,
                  check_text(batch))
        res.update({v.get("key"): v for v in ans.get("v", [])})
    return res


def host(link):
    link = re.sub(r"^https?://web\.archive\.org/web/[^/]+/(?=http)", "", link)
    return (urllib.parse.urlsplit(link).hostname or "").removeprefix("www.")


RATE = ("You judge whether a website is reliable enough to cite in a geography reference work. Reliable: government, "
        "intergovernmental, university, scholarly publisher, established encyclopedia, major scientific society or NGO, "
        "major news organisation. Unreliable: commercial blogs, content farms, slide or file sharing, forums, vendor "
        "marketing, personal pages, homework sites, and any site you do not recognise.")


def rate_hosts(rows):
    known = load(RUN / "domains.json", {})
    new = sorted({host(r["source_data"]["link"]) for r in rows if r["source_data"]["kind"] == "web"} - set(known))
    for n in range(0, len(new), 60):
        batch = new[n:n + 60]
        ans = ask(sid("domains-", *batch), HAIKU, RATE,
                  "\n".join(batch) + '\n\nReturn {"d":[{"host":"","reliable":true}]}')
        got = {x.get("host"): bool(x.get("reliable")) for x in ans.get("d", [])}
        known.update({h: got.get(h, False) for h in batch})
    save(RUN / "domains.json", known)


def verify(top):
    rate_hosts(items(top)[0])
    good, _ = items(top)
    ok = [r for r in good if r["tier"] in ACCEPTED]
    first = judge(ok, HAIKU, "check2-", 20)
    disputed = [r for r in ok if not first.get(r["key"], {}).get("ok")]
    second = judge(disputed, SONNET, "dispute2-", 20)
    out = {r["key"]: {"haiku": first.get(r["key"]), "sonnet": second.get(r["key"]),
                      "ok": bool((second.get(r["key"]) or first.get(r["key"]) or {}).get("ok"))} for r in ok}
    links = [r for r in ok if r["k"] == "link" and out[r["key"]]["ok"]]
    for key, v in judge(links, HAIKU, "links2-", 25, STRICT).items():  # an atlas edge has to hold in general
        if key in out:
            out[key].update(strict=v, ok=bool(v.get("ok")))
    save(RUN / "verdicts.json", out)


# ---------- 4. report ----------
WEAK = ("slideshare.net", "bdcnetwork.com", "integrallc.com", "edumaritime.net", "bigladdersoftware.com")
def report(top):
    d = core()
    good, bad = items(top)
    verdicts = load(RUN / "verdicts.json", {})
    kept = [r for r in good if verdicts.get(r["key"], {}).get("ok")]
    rejected = [r for r in good if r["tier"] in ACCEPTED and r not in kept]
    held = [r for r in good if r["tier"] not in ACCEPTED]
    weak = sum(r["tier"] == "weak_source" for r in held)
    have = {r["i"] for r in kept if r["k"] == "claim"}
    claims, links, concepts, members, sources = [], [], [], [], {}
    for r in kept:
        s = r["source_data"]
        key = sid("SRC-", s["link"])
        sources[key] = {k: v for k, v in s.items() if k in ("url", "link", "doi", "kind", "part", "citation", "title", "revision", "license")}
        ev = [{"source_id": key, "url": s["url"], "doi": s.get("doi"), "quote": r["quote"], "part": s.get("part", "article text")}]
        check = {"by": "model check, not independent", **verdicts[r["key"]]}
        if r["k"] == "claim":
            claims.append({"provisional_id": sid("TGC-", r["concept"], r["statement"]), "subject": r["concept"],
                           "statement": r["statement"], "evidence": ev, "verification": check})
        else:
            links.append({"provisional_id": sid("TGR-", r["from"], r["type"], r["to"]), "from": r["from"],
                          "to": r["to"], "type": r["type"], "reading": r["statement"], "evidence": ev,
                          "verification": check, "needs_new_concept": r["i"] not in have})
    links = list({l["provisional_id"]: l for l in links}.values())
    types, cats = set(d["vocabulary"]["node_types"]), {c["id"] for c in d["categories"]}
    topics, rows = gaps(top), []
    for t in topics:
        data = load(RUN / "sources" / ("%d.json" % t["i"]))
        ans = load(RUN / "answers" / ("draft-%d.json" % t["i"]), {})
        own = (t.get("concept") or {}).get("id")
        n_c = sum(r["i"] == t["i"] and r["k"] == "claim" for r in kept)
        n_l = sum(r["i"] == t["i"] and r["k"] == "link" for r in kept)
        rows.append((t, data, n_c, n_l))
        if not own and n_c:
            c = ans.get("concept") or {}
            pid = sid("TGN-", t["name"])
            concepts.append({"provisional_id": pid, "label": {"en": t["name"], "th": c.get("th") or t.get("th")},
                             "type": c.get("type") if c.get("type") in types else "concept",
                             "nearest_core": t.get("nearest"), "ingestion_gates": ["owner_approval",
                                                                                   "classification_unreviewed"]})
            if c.get("category_id") in cats:
                members.append({"concept": pid, "category_id": c["category_id"], "role": "primary"})
    cost = collections.Counter()
    for u in usage():
        cost[u["model"]] += u["cost"]
    kinds = collections.Counter(sources[c["evidence"][0]["source_id"]]["kind"] for c in claims)
    counts = {"gaps": len(topics), "with_article": sum(1 for r in rows if r[1]),
              "with_cited_reference_text": sum(1 for r in rows if r[1] and "R1" in r[1]["sources"]),
              "topics_with_a_kept_claim": len(have), "new_concepts": len(concepts),
              "thin_concepts_gaining_claims": sum(1 for r in rows if r[2] and r[0].get("concept")),
              "claims": len(claims), "links": len(links), "claim_sources": dict(kinds),
              "rejected_by_check": len(rejected), "rejected_by_rules": len(bad),
              "held_textbook": sum(r["tier"] == "textbook_unverified" for r in held), "held_weak_website": weak}

    def slim(r, why):
        return {"topic": r["topic"], "statement": r.get("statement"), "quote": r.get("quote"), "why": why,
                "url": (r.get("source_data") or {}).get("url"), "page_id": (r.get("source_data") or {}).get("page_id")}

    book_topics, book_claims = book(top)
    counts.update(topics_with_textbook_passage=len(book_topics), textbook_claims_needing_scan_check=len(book_claims))
    counts.pop("held_textbook")
    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT / "candidate.json", {
        "schema": 1, "run": "gapfill-01", "status": "candidate_not_ingested",
        "id_authority": "provisional only; no permanent ID reserved or allocated", "core_commit": d["sha"],
        "counts": counts, "concepts": concepts, "memberships": members, "claims": claims, "relationships": links,
        "sources": sources, "textbook_claims": book_claims,
        "held": [slim(r, r["tier"]) for r in held],
        "rejected": [slim(r, (verdicts[r["key"]].get("sonnet") or {}).get("why")) for r in rejected]
        + [slim(r, r["why"]) for r in bad]})
    md = ["# Gap fill 01: candidate from Wikipedia and its cited references", "",
          "Candidate only. Core is unchanged and no permanent ID is allocated. Each kept claim and link quotes a "
          "reference that a Wikipedia section cites, or a Wikipedia article revision (CC BY-SA 4.0); the quote was found "
          "verbatim by script and a Claude model judged "
          "that it supports the statement. This is not independent scientific review. Many references are read as "
          "abstracts or single passages, not whole works.", "",
          "Textbook: the unread pages with a matching term covered %s. Their claims, if any, are unverified OCR and are "
          "listed separately in candidate.json." % ", ".join(book_topics), "", "## Counts", ""]
    md += ["- %s: %s" % (k.replace("_", " "), v) for k, v in counts.items()]
    md += ["- API cost: $%.3f of the $%.2f cap (%s)" % (spent(), CAP, ", ".join("%s $%.3f" % kv for kv in cost.items())),
           "", "## Per topic", "", "| Topic | Article | References read / cited | Claims | Links |", "|---|---|---|---|---|"]
    for t, data, n_c, n_l in rows:
        refs = "%d / %d" % (sum(k.startswith("R") for k in data["sources"]), data["refs_cited"]) if data else "-"
        md.append("| %s | %s | %s | %d | %d |" % (t["name"], data["article"] if data else "none", refs, n_c, n_l))
    md += ["", "## Gaps still without a claim", ""] + ["- %s" % t["name"] for t, _, n_c, _ in rows if not n_c]
    (OUT / "REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(counts), "cost $%.3f" % spent())


def publish():
    """Commit the script and candidate to BRANCH (stacked on the coverage audit branch) through the Git Data API."""
    repo = "repos/%s" % REPO
    try:
        head = json.loads(gh(repo + "/git/ref/heads/" + BRANCH))["object"]["sha"]
        exists = True
    except RuntimeError:
        head = json.loads(gh(repo + "/git/ref/heads/" + BASE_BRANCH))["object"]["sha"]
        exists = False
    tree = []
    for path in (Path(__file__).resolve(), OUT / "candidate.json", OUT / "REPORT.md"):
        blob = json.loads(gh(repo + "/git/blobs", body={
            "content": base64.b64encode(path.read_bytes()).decode(), "encoding": "base64"}))["sha"]
        tree.append({"path": path.relative_to(ROOT).as_posix(), "mode": "100644", "type": "blob", "sha": blob})
    change = gh("-H", "Accept: application/vnd.github.raw",
                repo + "/contents/CHANGELOG.md?ref=" + head)
    note = ("## Unreleased: gap fill 01 (candidate)\n\n- `08_Tools/gapfill/gapfill.py` drafts claims and links for "
            "syllabus gaps from the references Wikipedia cites; output in `03_Atlas_Core/proposals/gapfill-01/`. "
            "Core unchanged.\n\n")
    if "gap fill 01" not in change:
        at = change.find("\n## ")
        change = change[:at + 1] + note + change[at + 1:] if at >= 0 else change + "\n" + note
        tree.append({"path": "CHANGELOG.md", "mode": "100644", "type": "blob", "content": change})
    base = json.loads(gh(repo + "/git/commits/" + head))["tree"]["sha"]
    new_tree = json.loads(gh(repo + "/git/trees", body={"base_tree": base, "tree": tree}))["sha"]
    commit = json.loads(gh(repo + "/git/commits", body={
        "message": "Gap fill 01: candidate claims and links from cited references\n\n"
                   "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>",
        "tree": new_tree, "parents": [head]}))["sha"]
    if exists:
        gh(repo + "/git/refs/heads/" + BRANCH, "-X", "PATCH", body={"sha": commit})
    else:
        gh(repo + "/git/refs", body={"ref": "refs/heads/" + BRANCH, "sha": commit})
    print("pushed", commit)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    socket.setdefaulttimeout(40)
    n = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 50
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    steps = {"fetch": fetch, "draft": draft, "verify": verify, "report": report}
    if mode == "publish":
        publish()
    elif mode == "all":
        for f in steps.values():
            f(n)
    elif mode in steps:
        steps[mode](n)
    else:
        raise SystemExit(__doc__)
