"""Nightly self-growing atlas run: find a few missing concepts, ground them in Wikipedia, check, write a candidate.

  python nightly.py            (paid-run job "nightly-grow"; run from a checkout of main, cwd = repo root)
  python nightly.py intake drafts.json   (drafts from an outside bot; same gates, see 08_Tools/nightly/README.md)
  python nightly.py test       (offline unit tests, no network, no API)

One category per run: set NIGHTLY_CATEGORY (e.g. cat-physical) to keep every new node in the area being studied
(NIGHTLY_SEED_CATEGORIES narrows further to named Wikipedia categories); unset rotates through categories.
Model calls go through a provider-neutral layer (NIGHTLY_PROVIDER=anthropic|openai-compatible), and `intake`
accepts drafts written by an outside bot, running the same dedupe, quote and support gates.
One primary branch a night (rotating). Serial Wikipedia fetching with a descriptive User-Agent. Haiku judges
relevance and drafts quote-backed claims; a script checks every quote verbatim; Sonnet checks each claim against its
quote. Writes ONLY under 03_Atlas_Core/proposals/nightly/<date>/ : candidate.json, REPORT.md, usage.jsonl.
Never writes Core, never allocates permanent IDs, never merges. Everything is provisional / single-model.
Hard $ cap (TGEO_CAP, default 1.00, never above 10); any failed gate stops the run and records why.
"""
import datetime
import importlib.util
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
BASE = ROOT / "03_Atlas_Core" / "proposals" / "nightly"
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
PRICES = {HAIKU: (0.10, 0.50), SONNET: (2.0, 10.0)}  # $/M tokens in, out (same constants as the other tools)
AGENT = "TGeoAtlas-nightly/1.0 (open geography atlas; https://github.com/vixinityvixinity/geo-atlas)"
TARGET = 10          # concepts drafted per night
POOL = 120           # unknown titles shown to the judge
SEEDS_PER_NIGHT = 5
MIN_EXTRACT = 700    # chars; shorter articles are stubs
MIN_QUOTE_PASS = 0.5  # gate: share of drafted claims whose quote is verbatim in the source
SKIP_TITLE = re.compile(r"(?i)^(list|lists|index|outline|glossary|history|timeline|bibliography|portal|geography of|"
                        r"economy of|demographics of|politics of|culture of|transport in|tourism in)\b|\(disambiguation\)")


class Gate(Exception):
    """A failed gate: the run stops and the report says why."""


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"\(.*?\)", " ", s.lower())).strip()


def squash(s):
    return re.sub(r"\s+", " ", s.replace("\u2019", "'").replace("\u2013", "-").replace("\u2014", "-")).strip().lower()


def load(path, default=None):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


# ---------- Core (read only) ----------
def core_concepts():
    return load(ROOT / "03_Atlas_Core" / "data" / "concepts.json", [])


def collect_names(obj, out):
    """Every label/name/title string in a proposal file, so earlier candidates are not proposed twice."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("name", "title", "en") and isinstance(v, str):
                out.add(norm(v))
            else:
                collect_names(v, out)
    elif isinstance(obj, list):
        for v in obj:
            collect_names(v, out)


def known_names():
    names = set()
    for c in core_concepts():
        names.add(norm(c["label"]["en"]))
        names.update(norm(a) for a in c.get("aliases", []))
    for h in load(ROOT / "03_Atlas_Core" / "data" / "headings.json", []):
        names.add(norm(h["label"]["en"]))
    for p in (ROOT / "03_Atlas_Core" / "proposals").glob("**/candidate*.json"):
        collect_names(load(p, {}), names)
    names.discard("")
    return names


def shortlist(title, concepts, k=20):
    """Deterministic parent/related shortlist: Core concepts sharing words with the title, then the broad ones."""
    words = set(norm(title).split())
    scored = []
    for c in concepts:
        label = norm(c["label"]["en"])
        score = len(words & set(label.split()))
        if score:
            scored.append((-score, len(label), c["id"], c["label"]["en"]))
    scored.sort()
    return [(i, l) for _, _, i, l in scored[:k]]


# ---------- spend ----------
class Meter:
    def __init__(self, cap, usage_path):
        self.cap, self.path, self.spent = cap, Path(usage_path), 0.0

    def check(self, worst):
        if self.spent + worst > self.cap:
            raise Gate("cap: spent $%.3f, next call could reach $%.3f of $%.2f" % (self.spent, self.spent + worst, self.cap))

    def add(self, name, model, tin, tout, pin=None, pout=None):
        if pin is None:
            pin, pout = PRICES[model]
        cost = (tin * pin + tout * pout) / 1e6
        self.spent += cost
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"call": name, "model": model, "in": tin, "out": tout, "cost": cost}) + "\n")


def post_json(url, headers, body):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers),
                                        timeout=300) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (408, 429, 500, 502, 503, 529) or i == 4:
                raise Gate("API error HTTP %s" % e.code)
            time.sleep(int(e.headers.get("retry-after") or 0) or 10 * (i + 1))


def call_anthropic(model, system, text, max_out):
    j = post_json("https://api.anthropic.com/v1/messages",
                  {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
                   "content-type": "application/json"},
                  {"model": model, "max_tokens": max_out, "system": system,
                   "messages": [{"role": "user", "content": text}]})
    u = j["usage"]
    tin = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
    return "".join(b.get("text", "") for b in j["content"] if b.get("type") == "text"), tin, u["output_tokens"]


def call_openai_compatible(model, system, text, max_out):
    """Any OpenAI-compatible chat endpoint (xAI Grok, OpenAI, local servers): NIGHTLY_BASE_URL + NIGHTLY_API_KEY."""
    j = post_json(os.environ["NIGHTLY_BASE_URL"].rstrip("/") + "/chat/completions",
                  {"authorization": "Bearer " + os.environ["NIGHTLY_API_KEY"], "content-type": "application/json"},
                  {"model": model, "max_tokens": max_out,
                   "messages": [{"role": "system", "content": system}, {"role": "user", "content": text}]})
    u = j.get("usage", {})
    return j["choices"][0]["message"]["content"], u.get("prompt_tokens", 0), u.get("completion_tokens", 0)


PROVIDERS = {"anthropic": call_anthropic, "openai-compatible": call_openai_compatible}


def model_for(role):
    """Roles: cheap (judge, draft) and strong (support check). Anthropic defaults; override per provider via env."""
    default = {"cheap": HAIKU, "strong": SONNET}[role]
    return os.environ.get("NIGHTLY_MODEL_" + role.upper()) or (default if provider() == "anthropic" else None)


def provider():
    return os.environ.get("NIGHTLY_PROVIDER", "anthropic")


def prices(model):
    if model in PRICES:
        return PRICES[model]
    # other providers: $/M tokens from env; unset means a price must be given, so the cap stays meaningful
    try:
        return float(os.environ["NIGHTLY_PRICE_IN"]), float(os.environ["NIGHTLY_PRICE_OUT"])
    except KeyError:
        raise Gate("set NIGHTLY_PRICE_IN and NIGHTLY_PRICE_OUT ($/M tokens) for model %s" % model)


def ask(meter, name, model, system, text, max_out=4000):
    """model is HAIKU/SONNET (role markers) or a role name; the provider decides the real model id."""
    role = "cheap" if model == HAIKU else "strong"
    real = model_for(role)
    if not real:
        raise Gate("set NIGHTLY_MODEL_%s for provider %s" % (role.upper(), provider()))
    pin, pout = prices(real)
    meter.check(len(system + text) / 1.5 * pin / 1e6 + max_out * pout / 1e6)
    reply, tin, tout = PROVIDERS[provider()](real, system + " Reply with JSON only.", text, max_out)
    meter.add(name, real, tin, tout, pin, pout)
    try:
        return json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
    except ValueError:
        raise Gate("unreadable model answer in " + name)


# ---------- Wikipedia (serial, polite) ----------
_last = [0.0]


def wiki(**q):
    q.update(format="json", formatversion=2, maxlag=5)
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(q)
    for i in range(6):
        time.sleep(max(0.0, 1.2 - (time.time() - _last[0])))
        _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
                reply = json.load(r)
            if reply.get("error", {}).get("code") != "maxlag":
                return reply
            wait = 10
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            code = getattr(e, "code", None)
            if i == 5 or code not in (None, 429, 500, 502, 503):
                raise Gate("Wikipedia error %s" % (code or type(e).__name__))
            after = getattr(e, "headers", None) and e.headers.get("retry-after")
            wait = int(after) if str(after).isdigit() else 30 * (i + 1)
        time.sleep(min(wait, 300))
    raise Gate("Wikipedia busy")


def seed_titles(seed, fetch=wiki):
    """A seed is a list-page title, or (category, depth). Returns article titles."""
    if isinstance(seed, (list, tuple)):
        return category(seed[0], seed[1], set(), fetch)
    out = []
    reply = fetch(action="query", titles=seed, prop="links", plnamespace=0, pllimit=500, redirects=1)
    for page in reply.get("query", {}).get("pages", []):
        out += [l["title"] for l in page.get("links", [])]
    return out


def category(name, depth, seen, fetch):
    if name in seen:
        return []
    seen.add(name)
    out = []
    reply = fetch(action="query", list="categorymembers", cmtitle="Category:" + name, cmlimit=500, cmtype="page|subcat")
    for m in reply.get("query", {}).get("categorymembers", []):
        if m["ns"] == 0:
            out.append(m["title"])
        elif depth and m["ns"] == 14 and not re.search(r"(?i)\bby\b|people|geographers|organi[sz]ations|stubs|images",
                                                       m["title"][9:]):
            out += category(m["title"][9:], depth - 1, seen, fetch)
    return out


def article(title, fetch=wiki):
    reply = fetch(action="query", titles=title, prop="extracts|revisions|pageprops", explaintext=1, exsectionformat="plain",
                  rvprop="ids", redirects=1)
    pages = reply.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing"):
        return None
    p = pages[0]
    if "disambiguation" in p.get("pageprops", {}):
        return None
    text = (p.get("extract") or "")[:9000]
    rev = (p.get("revisions") or [{}])[0].get("revid")
    if len(text) < MIN_EXTRACT or not rev:
        return None
    return {"title": p["title"], "revid": rev, "text": text,
            "url": "https://en.wikipedia.org/w/index.php?oldid=%s" % rev}


# ---------- stages ----------
def pick_branch(day, branches):
    ordinal = day.toordinal()
    return sorted(branches)[ordinal % len(branches)], ordinal // len(branches)


def gather(day, concepts, known, fetch=wiki, seeds=None):
    if seeds is None:
        spec = importlib.util.spec_from_file_location("discover", ROOT / "08_Tools" / "discovery" / "discover.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        seeds = mod.SEEDS
    wanted = os.environ.get("NIGHTLY_CATEGORY", "").strip()
    if wanted:
        if wanted not in seeds:
            raise Gate("unknown category %r; choose one of %s" % (wanted, ", ".join(sorted(seeds))))
        branch, lap = wanted, day.toordinal()
    else:
        branch, lap = pick_branch(day, list(seeds))
    extra = [x.strip() for x in os.environ.get("NIGHTLY_SEED_CATEGORIES", "").split(",") if x.strip()]
    pool_seeds = [(x, 2) for x in extra] or seeds[branch]  # extra Wikipedia categories narrow the night to one topic
    start = (lap * SEEDS_PER_NIGHT) % len(pool_seeds)
    chosen = [pool_seeds[(start + i) % len(pool_seeds)] for i in range(min(SEEDS_PER_NIGHT, len(pool_seeds)))]
    titles, seen = [], set()
    for s in chosen:
        for t in seed_titles(s, fetch):
            n = norm(t)
            if n and n not in known and n not in seen and not SKIP_TITLE.search(t):
                seen.add(n)
                titles.append(t)
    # deterministic spread through the pool rather than only the first alphabetical entries
    titles.sort(key=lambda t: __import__("hashlib").sha1((day.isoformat() + t).encode()).hexdigest())
    return branch, chosen, titles[:POOL]


JUDGE = ("You choose Wikipedia titles that are distinct, standard concepts of academic geography, worth a node in a "
         "geography atlas for olympiad students and advanced learners (a term, process, landform, method, theory, "
         "phenomenon). Reject people, places, events, organisations, works, lists, and trivial or narrow items. "
         'Answer {"keep":[{"title":"","score":1-3,"why":""}]} listing only score 2-3 titles (3 = clearly standard), '
         "best first, at most %d.")


def judge(meter, titles):
    if not titles:
        raise Gate("discovery found no unknown titles for tonight's seeds")
    r = ask(meter, "judge", HAIKU, JUDGE % TARGET, "\n".join("- " + t for t in titles), 3000)
    allowed = set(titles)
    keep = [k for k in r.get("keep", []) if isinstance(k, dict) and k.get("title") in allowed]
    keep.sort(key=lambda k: -int(k.get("score") or 0))
    if not keep:
        raise Gate("judge kept no titles")
    return keep[:TARGET]


DRAFT = ("You draft a provisional atlas entry from ONE Wikipedia article text. Return "
         '{"definition":"one sentence","parent_id":"an id from PARENTS or empty","related_ids":["ids from PARENTS, max 3"],'
         '"claims":[{"text":"a self-contained factual statement","quote":"an EXACT contiguous quote copied from the '
         'article that supports it"}]} with 2-4 claims. Never use outside knowledge: every claim must be supported by its quote.')


def draft(meter, art, parents):
    text = "PARENTS:\n%s\n\nARTICLE (%s):\n%s" % ("\n".join("%s %s" % p for p in parents), art["title"], art["text"])
    return ask(meter, "draft-" + norm(art["title"]).replace(" ", "-")[:40], HAIKU, DRAFT, text, 2500)


def verify_quotes(d, art, ids):
    src = squash(art["text"])
    claims = [c for c in d.get("claims", []) if isinstance(c, dict) and c.get("text") and c.get("quote")
              and len(c["quote"]) >= 25 and squash(c["quote"]) in src]
    total = len([c for c in d.get("claims", []) if isinstance(c, dict)])
    parent = d.get("parent_id") if d.get("parent_id") in ids else ""
    related = [r for r in d.get("related_ids", []) if r in ids and r != parent][:3]
    return {"claims": claims, "parent_id": parent, "related_ids": related, "total": total}


CHECK = ("You verify atlas claims strictly against their quote. For each numbered item answer whether the quote alone "
         'supports the claim without adding or changing any fact or number. {"results":[{"n":1,"ok":true}]}')


def check(meter, name, claims):
    text = "\n".join("%d. CLAIM: %s\n   QUOTE: %s" % (i + 1, c["text"], c["quote"]) for i, c in enumerate(claims))
    r = ask(meter, "check-" + name, SONNET, CHECK, text, 1500)
    ok = {x.get("n") for x in r.get("results", []) if x.get("ok") is True}
    return [c for i, c in enumerate(claims) if i + 1 in ok]


def accept(result, meter, day, art, d, ids, support_check=True):
    """Shared gates for a draft from any source: quotes verbatim in the Wikipedia text, ids exist, support checked."""
    v = verify_quotes(d, art, ids)
    claims = v["claims"]
    if claims and support_check:
        claims = check(meter, norm(art["title"]).replace(" ", "-")[:40], claims)
    if not claims:
        result["rejected"].append({"title": art["title"], "why": "no claim survived quote + support checks"})
        return v
    n = len(result["concepts"]) + 1
    result["concepts"].append({
        "temp_id": "NIGHTLY-%s-%02d" % (day.strftime("%Y%m%d"), n), "name": art["title"],
        "definition": d.get("definition", ""), "parent_id": v["parent_id"], "related_ids": v["related_ids"],
        "claims": [{"text": c["text"], "quote": c["quote"]} for c in claims],
        "source": {"kind": "wikipedia_revision", "title": art["title"], "revision": art["revid"],
                   "url": art["url"], "license": "CC BY-SA 4.0"},
        "support_check": "model" if support_check else "none",
        "review_level": "single-model" if support_check else "unchecked", "status": "provisional"})
    return v


def blank(day, branch, seeds, n):
    return {"schema": "tgeo-nightly-candidate-0.1", "date": day.isoformat(), "status": "provisional",
            "category": branch, "seeds": [s if isinstance(s, str) else list(s) for s in seeds],
            "titles_considered": n, "concepts": [], "rejected": [], "gate": None}


def run(day, meter, fetch=wiki, seeds=None):
    concepts = core_concepts()
    known = known_names()
    ids = {c["id"] for c in concepts}
    result = blank(day, os.environ.get("NIGHTLY_CATEGORY", "rotation"), [], 0)
    try:
        branch, chosen, titles = gather(day, concepts, known, fetch, seeds)
        result.update(category=branch, seeds=[s if isinstance(s, str) else list(s) for s in chosen],
                      titles_considered=len(titles))
        keep = judge(meter, titles)
        drafted = passed = 0
        for k in keep:
            art = article(k["title"], fetch)
            if not art or norm(art["title"]) in known:
                result["rejected"].append({"title": k["title"], "why": "stub, disambiguation or already known"})
                continue
            known.add(norm(art["title"]))
            d = draft(meter, art, shortlist(art["title"], concepts))
            v = accept(result, meter, day, art, d, ids)
            drafted += v["total"]
            passed += len(v["claims"])
            if drafted >= 8 and passed / drafted < MIN_QUOTE_PASS:
                raise Gate("verbatim-quote rate %d/%d below %.0f%%" % (passed, drafted, MIN_QUOTE_PASS * 100))
    except Gate as g:
        result["gate"] = str(g)
    result["spent_usd"] = round(meter.spent, 4)
    return result


def intake(day, meter, drafts, fetch=wiki, support_check=True):
    """Drafts written by an outside bot (e.g. Grok). Same dedupe and quote gates; no discovery, no drafting model."""
    concepts = core_concepts()
    known = known_names()
    ids = {c["id"] for c in concepts}
    if drafts.get("schema") != "tgeo-nightly-drafts-0.1":
        raise SystemExit("drafts file must have schema tgeo-nightly-drafts-0.1")
    result = blank(day, drafts.get("category", "external"), [], len(drafts.get("drafts", [])))
    result["source_bot"] = str(drafts.get("bot", "unknown"))[:80]
    try:
        for d in drafts.get("drafts", [])[:50]:
            title = str(d.get("title", ""))
            if not title or norm(title) in known or SKIP_TITLE.search(title):
                result["rejected"].append({"title": title, "why": "empty, skipped pattern or already known"})
                continue
            art = article(title, fetch)
            if not art or norm(art["title"]) in known:
                result["rejected"].append({"title": title, "why": "stub, disambiguation or already known"})
                continue
            known.add(norm(art["title"]))
            accept(result, meter, day, art, d, ids, support_check)
    except Gate as g:
        result["gate"] = str(g)
    result["spent_usd"] = round(meter.spent, 4)
    return result


def report(r, cap):
    lines = ["# Nightly atlas growth %s" % r["date"], "",
             "PROVISIONAL CANDIDATE. Core is unchanged, no permanent IDs, nothing merged. Claims quote Wikipedia "
             "revisions (CC BY-SA 4.0); a script verified each quote verbatim and a Claude model checked support. "
             "Single-model, not independent review.", "",
             "- Category: %s; seeds: %s" % (r["category"], ", ".join(str(s) for s in r["seeds"])),
             "- Unknown titles considered: %d; concepts proposed: %d; rejected: %d" % (
                 r["titles_considered"], len(r["concepts"]), len(r["rejected"])),
             "- Spend: $%.3f of $%.2f cap" % (r["spent_usd"], cap),
             "- Gate: %s" % (("FAILED: " + r["gate"]) if r["gate"] else "all passed"), ""]
    for c in r["concepts"]:
        lines.append("## %s (%s)" % (c["name"], c["temp_id"]))
        lines.append("%s  \nparent: %s; related: %s" % (c["definition"], c["parent_id"] or "none", ", ".join(c["related_ids"]) or "none"))
        lines += ["- " + x["text"] for x in c["claims"]] + [""]
    if r["rejected"]:
        lines += ["## Rejected"] + ["- %s: %s" % (x["title"], x["why"]) for x in r["rejected"]]
    return "\n".join(lines) + "\n"


def main():
    day = datetime.date.fromisoformat(os.environ.get("NIGHTLY_DATE") or datetime.datetime.now(datetime.timezone.utc).date().isoformat())
    cap = min(float(os.environ.get("TGEO_CAP") or 1.0), 10.0)
    if provider() == "anthropic" and not os.environ.get("ANTHROPIC_API_KEY") and sys.argv[1:2] != ["intake"]:
        sys.exit("refused: ANTHROPIC_API_KEY is not set")
    out = BASE / day.isoformat()
    meter = Meter(cap, out / "usage.jsonl")
    if len(sys.argv) > 2 and sys.argv[1] == "intake":
        r = intake(day, meter, json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")),
                   support_check=bool(model_for("strong")) and bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("NIGHTLY_API_KEY")))
    else:
        r = run(day, meter)
    out.mkdir(parents=True, exist_ok=True)
    (out / "candidate.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "REPORT.md").write_text(report(r, cap), encoding="utf-8")
    print("concepts %d spend $%.3f gate %s" % (len(r["concepts"]), meter.spent, r["gate"] or "ok"))
    sys.exit(3 if r["gate"] else 0)


# ---------- tests ----------
def test():
    import tempfile
    assert norm("Glacial lake (landform)") == "glacial lake"
    assert squash("A\u2013B  c") == "a-b c"
    day = datetime.date(2026, 12, 20)
    assert pick_branch(day, ["b", "a"])[0] in ("a", "b")
    art = {"title": "Thing", "text": "Alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu."}
    d = {"claims": [{"text": "x", "quote": "alpha beta gamma delta epsilon zeta"}, {"text": "y", "quote": "made up quote that is long enough"},
                    {"text": "z", "quote": "short"}], "parent_id": "G1", "related_ids": ["G1", "G2", "BAD"]}
    v = verify_quotes(d, art, {"G1", "G2"})
    assert len(v["claims"]) == 1 and v["total"] == 3 and v["parent_id"] == "G1" and v["related_ids"] == ["G2"]
    with tempfile.TemporaryDirectory() as t:
        m = Meter(0.001, Path(t) / "u.jsonl")
        m.add("a", HAIKU, 1000, 1000)
        try:
            m.check(0.01)
            raise AssertionError("cap not enforced")
        except Gate:
            pass
    fake = {"Category:Cat": {"query": {"categorymembers": [{"ns": 0, "title": "Known"}, {"ns": 0, "title": "New thing"},
                                                          {"ns": 0, "title": "List of x"}]}}}
    f = lambda **q: fake[q["cmtitle"]]
    got = category("Cat", 0, set(), f)
    assert got == ["Known", "New thing", "List of x"]
    b, chosen, titles = gather(day, [], {"known"}, f, seeds={"s": [("Cat", 0)]})
    assert titles == ["New thing"], titles
    r = {"date": "d", "category": "s", "seeds": [], "titles_considered": 1, "concepts": [], "rejected": [], "spent_usd": 0, "gate": "x"}
    assert "FAILED" in report(r, 1)
    # end to end with a stubbed model and Wikipedia
    g = globals()
    old = (g["ask"], g["article"], g["known_names"], g["core_concepts"])
    text = "Zed fold is a bend in rock layers. " * 30
    try:
        def fake_ask(meter, name, model, system, txt, max_out=0):
            meter.add(name, model, 100, 100)
            if name == "judge":
                return {"keep": [{"title": "New thing", "score": 3}, {"title": "Not offered", "score": 3}]}
            if name.startswith("draft"):
                return {"definition": "A bend.", "parent_id": "G1", "related_ids": [],
                        "claims": [{"text": "It is a bend in rock layers.", "quote": "Zed fold is a bend in rock layers."}]}
            return {"results": [{"n": 1, "ok": True}]}
        g["ask"] = fake_ask
        g["article"] = lambda title, fetch=None: {"title": title, "revid": 5, "text": text, "url": "u"}
        g["known_names"] = lambda: set()
        g["core_concepts"] = lambda: [{"id": "G1", "label": {"en": "Fold"}}]
        with tempfile.TemporaryDirectory() as t:
            res = run(day, Meter(1.0, Path(t) / "u.jsonl"), f, {"s": [("Cat", 0)]})
        assert res["gate"] is None and len(res["concepts"]) == 1, res
        with tempfile.TemporaryDirectory() as t:
            ext = {"schema": "tgeo-nightly-drafts-0.1", "bot": "grok", "drafts": [
                {"title": "New thing", "definition": "d", "parent_id": "G1", "claims": [
                    {"text": "It is a bend in rock layers.", "quote": "Zed fold is a bend in rock layers."},
                    {"text": "fake", "quote": "this quote is not in the article at all"}]}]}
            ri = intake(day, Meter(1.0, Path(t) / "u.jsonl"), ext, f)
        assert ri["gate"] is None and len(ri["concepts"]) == 1 and len(ri["concepts"][0]["claims"]) == 1, ri
        import os as _os
        _os.environ["NIGHTLY_CATEGORY"] = "nope"
        try:
            gather(day, [], set(), f, {"s": [("Cat", 0)]})
            raise AssertionError("unknown category accepted")
        except Gate:
            pass
        del _os.environ["NIGHTLY_CATEGORY"]
        c = res["concepts"][0]
        assert c["temp_id"] == "NIGHTLY-20261220-01" and c["status"] == "provisional" and c["parent_id"] == "G1", c
    finally:
        g["ask"], g["article"], g["known_names"], g["core_concepts"] = old
    print("ok")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test()
    else:
        main()
