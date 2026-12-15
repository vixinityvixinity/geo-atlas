"""Coverage gap audit: official iGeo syllabus and written-test papers against Core concepts.

  py -3 audit.py          # all steps; model answers are cached in run/, so a rerun costs nothing

Never writes Core and allocates no IDs. PDFs are cached outside the repository. API spend is capped at CAP.
"""
import base64
import collections
import json
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RUN = HERE / "run"
CACHE = Path(tempfile.gettempdir()) / "tgeo-cov"
REPO = "vixinityvixinity/geo-atlas"
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
CAP = 2.0
AGENT = "TGeoAtlas-coverage/1.0"
BASE = "https://geoolympiad.org/wp-content/uploads/"
GUIDE = BASE + "2025/04/Test-Guidelines-revised-2025.pdf"
P, Q = BASE + "2025/04/", BASE + "2025/10/"
PAPERS = {
    2012: P + "2012WRT_QandA.pdf",
    2013: P + "2013iGeo_WRT_QuestionAndAnswerBooklet.pdf",
    2014: P + "2014iGeo_WRT_QuestionBooklet.pdf",
    2015: P + "2015iGeo_WRT_QuestionBooklet.pdf",
    2016: P + "2016iGeo_WRT_QUESTION-AND-ANSWER.pdf",
    2017: P + "2017iGeo_WRT_QUESTION-AND-ANSWER-BOOK.pdf",
    2018: P + "WRT_QUESTION_2018iGeo.pdf",
    2019: P + "WRT_QA-Booklet_iGeo-2019.pdf",
    2021: P + "2021iGeo_WRT_Question_and_Resource_Booklet.pdf",
    2022: P + "2022iGeo_WRT-Question-and-Resources.pdf",
    2023: P + "2023iGeo_WRT_Question-and-Answer-Booklet_Final.pdf",
    2024: P + "WRT_QA_2024iGeo.pdf",
    2025: Q + "2025-WRT-2025-Question-and-Answer-Booklet.pdf",
    2026: BASE + "2026/11/2026-WRT-Question-and-Answer-Booklet.pdf",
}


def recency(year):
    return 1.0 if year >= 2021 else 0.5


def load(path, default=None):
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else default


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def usage():
    p = RUN / "usage.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def spent():
    return sum(u["cost"] for u in usage())


def price(model, tokens_in):
    if model == SONNET:
        return 2.0, 10.0
    return (0.5, 2.5) if tokens_in > 100_000 else (0.1, 0.5)


def api_key():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            os.environ["ANTHROPIC_API_KEY"] = winreg.QueryValueEx(k, "ANTHROPIC_API_KEY")[0]
    return os.environ["ANTHROPIC_API_KEY"]


def ask(name, model, system, text, pdf=None, max_out=12000):
    """One cached JSON answer. The cap is checked against a worst-case estimate before each call."""
    out = RUN / "answers" / (name + ".json")
    if out.exists():
        return load(out)
    content = [{"type": "text", "text": text}]
    est = len(system + text) / 2
    if pdf:
        raw = pdf.read_bytes()
        pages = max(len(re.findall(rb"/Type\s*/Page[^s]", raw)), 40)
        est += pages * 3500
        content.insert(0, {"type": "document", "source": {
            "type": "base64", "media_type": "application/pdf", "data": base64.b64encode(raw).decode()}})
    pin, pout = price(model, est)
    if spent() + est * pin / 1e6 + max_out * pout / 1e6 > CAP:
        raise SystemExit("API cap reached at $%.3f" % spent())
    body = json.dumps({"model": model, "max_tokens": max_out, "system": system,
                       "messages": [{"role": "user", "content": content}]}).encode()
    headers = {"x-api-key": api_key(), "anthropic-version": "2023-06-01", "content-type": "application/json"}
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(
                    "https://api.anthropic.com/v1/messages", data=body, headers=headers), timeout=900) as r:
                j = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code not in (408, 429, 500, 502, 503, 529) or i == 4:
                raise RuntimeError("HTTP %s: %s" % (e.code, e.read()[:400]))
            time.sleep(int(e.headers.get("retry-after") or 0) or 15 * (i + 1))
    u = j["usage"]
    tin = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
    pin, pout = price(model, tin)
    with open(RUN / "usage.jsonl", "a") as f:
        f.write(json.dumps({"call": name, "model": model, "in": tin, "out": u["output_tokens"],
                            "cost": (tin * pin + u["output_tokens"] * pout) / 1e6}) + "\n")
    reply = "".join(b.get("text", "") for b in j["content"] if b.get("type") == "text")
    try:
        data = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
    except ValueError:
        raise RuntimeError("%s: unreadable answer (stop=%s): %s" % (name, j.get("stop_reason"), reply[-300:]))
    save(out, data)
    print(name, tin, u["output_tokens"], "$%.3f" % spent(), flush=True)
    return data


def fetch(url, name):
    path = CACHE / name
    if not path.exists():
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=300) as r:
            data = r.read()
        if not data.startswith(b"%PDF"):
            raise RuntimeError("not a PDF: " + url)
        path.write_bytes(data)
    return path


def norm(s):
    s = re.sub(r"\([^)]*\)", " ", (s or "").lower())
    words = re.sub(r"[^a-z0-9ก-๙]+", " ", s).split()
    return " ".join(w[:-3] + "y" if w.endswith("ies") and len(w) > 4 else
                    w[:-1] if w.endswith("s") and not w.endswith(("ss", "is", "us")) and len(w) > 3 else w
                    for w in words)


# ---------- 1. topic tree ----------
JSON_ONLY = " Reply with JSON only, no other text."


def topic_tree():
    guide = ask("guidelines", HAIKU,
                "You extract the official syllabus of the International Geography Olympiad from its test guidelines."
                + JSON_ONLY,
                'Return {"themes":[{"n":1,"name":"","topics":["geographic concept or topic named for this theme"]}],'
                '"skills":["required skill"]}. Use the wording of the document. Keep every listed theme.',
                pdf=fetch(GUIDE, "guidelines.pdf"))
    themes = {t["n"]: t["name"] for t in guide["themes"]}
    topics = {}

    def add(name, th, theme):
        key = norm(name)
        if not key:
            return None
        t = topics.setdefault(key, {"name": name.strip(), "th": th or "", "theme": theme, "listed": False,
                                    "years": []})
        t["th"] = t["th"] or th or ""
        return t

    for t in guide["themes"]:
        for x in t["topics"]:
            y = add(x, "", t["n"])
            if y:
                y["listed"] = True
    failed = []
    for year, url in PAPERS.items():
        try:
            known = "; ".join(sorted(v["name"] for v in topics.values()))
            ans = ask("paper%d" % year, HAIKU,
                      "You list the geography knowledge an olympiad written test requires." + JSON_ONLY,
                      "Themes: %s\nExisting topic names: %s\n\nFor the attached test, return "
                      '{"topics":[{"name":"","th":"Thai term","theme":1}]}: the geographic concepts, processes and '
                      "models a student must know to answer it (20 to 50). Name each as a short encyclopedia article "
                      "title (general concept, no place names, no skills such as map reading, no question wording). "
                      "Reuse an existing name when it is the same concept." % (json.dumps(themes), known),
                      pdf=fetch(url, "wrt%d.pdf" % year))
        except (RuntimeError, urllib.error.URLError) as e:
            failed.append({"year": year, "error": str(e)[:300]})
            print("skip", year, str(e)[:200], flush=True)
            continue
        for x in ans["topics"]:
            y = add(x.get("name", ""), x.get("th"), x.get("theme"))
            if y and year not in y["years"]:
                y["years"].append(year)
    for i, t in enumerate(topics.values()):
        t["i"] = i
        t["weight"] = sum(recency(y) for y in t["years"]) + (2.0 if t["listed"] else 0.0)
    return themes, guide.get("skills", []), list(topics.values()), failed


# ---------- 2. matching ----------
def core():
    path = RUN / "core.json"
    if not path.exists():
        def gh(*a):
            return subprocess.run(["gh", "api", *a], capture_output=True, check=True).stdout.decode("utf-8-sig")
        sha = gh("repos/%s/commits/main" % REPO, "--jq", ".sha").strip()
        d = {}
        for n in ("concepts", "claims"):
            j = json.loads(gh("-H", "Accept: application/vnd.github.raw",
                              "repos/%s/contents/03_Atlas_Core/data/%s.json?ref=%s" % (REPO, n, sha)))
            d[n] = j if isinstance(j, list) else j[n]
        CACHE.joinpath("core-%s.json" % sha[:8]).write_text(json.dumps(d), encoding="utf-8")
        claimed = collections.Counter()
        for c in d["claims"]:
            if c.get("status") in ("verified", "corrected"):
                claimed.update({c.get("subject"), c.get("related")})
        save(path, {"sha": sha, "concepts": [{
            "id": c["id"], "en": c["label"].get("en") or "", "th": c["label"].get("th") or "",
            "aliases": c.get("aliases") or [], "described": bool(c.get("description")),
            "claims": claimed[c["id"]]} for c in d["concepts"]]})
    return load(path)


RULES = ('Return {"m":[{"i":0,"id":"G000000 or null","match":"same|broader|none","sure":true}]} with one entry per '
         "topic. same: the concept means the topic (synonym or translation). broader: the concept only contains or "
         "touches the topic. none: nothing fits. sure=false when a geographer could disagree.")


def match(topics, concepts):
    index = {}
    for c in concepts:
        for name in [c["en"], *c["aliases"]]:
            if norm(name):
                index.setdefault(norm(name), c["id"])
    result, left = {}, []
    for t in topics:
        hit = index.get(norm(t["name"]))
        if hit:
            result[t["i"]] = {"id": hit, "match": "same", "by": "rule"}
        else:
            left.append(t)
    listing = "\n".join("%s %s%s" % (c["id"], c["en"] or c["th"], "" if c["en"] else " (Thai)") for c in concepts)
    ids = {c["id"] for c in concepts}

    def run(name, model, items, by):
        ans = ask(name, model, "You match olympiad geography topics to an atlas concept list." + JSON_ONLY,
                  "Concepts:\n%s\n\nTopics:\n%s\n\n%s" % (
                      listing, "\n".join("%d %s" % (k, t["name"]) for k, t in enumerate(items)), RULES))
        for m in ans["m"]:
            if not 0 <= m.get("i", -1) < len(items):
                continue
            cid = m.get("id") if m.get("id") in ids else None
            result[items[m["i"]]["i"]] = {"id": cid, "match": m.get("match") if cid else "none", "by": by,
                                          "sure": m.get("sure", True)}

    for n in range(0, len(left), 60):
        run("local-match%02d" % (n // 60), HAIKU, left[n:n + 60], "haiku")
    # disputed: Haiku named a candidate but was not sure, or gave no answer
    disputed = [t for t in left if t["i"] not in result
                or (result[t["i"]]["id"] and not result[t["i"]]["sure"])]
    for n in range(0, len(disputed), 60):
        run("local-dispute%02d" % (n // 60), SONNET, disputed[n:n + 60], "sonnet")
    return result, len(disputed)


# ---------- 3. textbook ----------
def textbook():
    """Thai OCR text of every page, and which pages any extraction run has read."""
    read = set()
    for p in (ROOT / "08_Tools" / "extraction").rglob("page-coverage.json"):
        if "bench" in str(p) or "smoke" in str(p):
            continue
        j = load(p)
        for row in j if isinstance(j, list) else j.get("pages", []):
            if row.get("page_id") and row.get("status", "read") == "read":
                read.add(row["page_id"])
    pages = {}
    for d in sorted((ROOT / "02_OCR" / "outputs" / "ocr" / "batch" / "300dpi").iterdir()):
        f = d / "paddle.txt"
        if f.exists():
            pages[d.name] = f.read_text(encoding="utf-8", errors="replace")
    return pages, read


def ranges(page_ids):
    out = []
    for pid in sorted(page_ids):
        vol, n = pid.rsplit("-p", 1)
        if out and out[-1][0] == vol and out[-1][2] == int(n) - 1:
            out[-1][2] = int(n)
        else:
            out.append([vol, int(n), int(n)])
    return out


HEADING = re.compile(r"^\s*((?:บทที่\s*\d+|\d{1,2}\.\d{1,2}(?:\.\d{1,2})?)\s+[ก-๙][^\n]{3,60})", re.M)


def squash(s):
    return re.sub(r"\s+", "", s or "")


# ---------- 4. report ----------
def main():
    CACHE.mkdir(exist_ok=True)
    (RUN / "answers").mkdir(parents=True, exist_ok=True)
    themes, skills, topics, failed = topic_tree()
    data = core()
    by_id = {c["id"]: c for c in data["concepts"]}
    matches, disputed = match(topics, data["concepts"])
    pages, read = textbook()
    flat = {k: squash(v) for k, v in pages.items()}
    unread = set(pages) - read
    for t in topics:
        m = matches.get(t["i"]) or {"id": None, "match": "none", "by": "unanswered"}
        c = by_id.get(m["id"])
        if m["match"] == "same" and c:
            t["status"] = "covered" if c["described"] and c["claims"] else "thin"
            t["concept"] = {k: c[k] for k in ("id", "en", "th", "described", "claims")}
        else:
            t["status"] = "missing"
            t["nearest"] = {"id": c["id"], "en": c["en"]} if c else None
        t["matched_by"] = m["by"]
        terms = {squash(x) for x in (t["th"], (c or {}).get("th") if m["match"] == "same" else "")}
        terms = {x for x in terms if len(x) >= 5}
        hits = [p for p, s in flat.items() if any(x in s for x in terms)]
        t["unread_pages"] = sorted(p for p in hits if p in unread)
        t["read_pages"] = len([p for p in hits if p in read])
    topics.sort(key=lambda t: (-t["weight"], t["name"]))
    gaps = [t for t in topics if t["status"] != "covered"]
    gap_pages = collections.defaultdict(set)
    for t in gaps:
        for p in t["unread_pages"]:
            gap_pages[p].add(t["name"])
    chapters = []
    for vol, a, b in ranges(unread):
        ids = ["%s-p%04d" % (vol, n) for n in range(a, b + 1)]
        names = sorted({n for p in ids for n in gap_pages.get(p, ())})
        heads = [h.strip() for p in ids for h in HEADING.findall(pages.get(p, ""))]
        chapters.append({"volume": vol, "from": a, "to": b, "headings": list(dict.fromkeys(heads))[:6],
                         "gap_topics": names})
    chapters.sort(key=lambda c: -len(c["gap_topics"]))

    def counts(rows):
        n = collections.Counter(t["status"] for t in rows)
        return {k: n[k] for k in ("covered", "thin", "missing")}

    models = collections.defaultdict(float)
    for u in usage():
        models[u["model"]] += u["cost"]
    out = {"schema": "coverage-audit/1", "core_commit": data["sha"], "sources": {"guidelines": GUIDE, "papers": PAPERS},
           "failed_papers": failed, "weighting": "2 if listed in guidelines + 1 per paper 2021-2026, 0.5 per earlier paper",
           "themes": themes, "skills": skills, "counts": counts(topics), "disputed_to_sonnet": disputed,
           "cost_usd": round(spent(), 4), "cost_by_model": {k: round(v, 4) for k, v in models.items()},
           "textbook": {"pages": len(pages), "read": len(read & set(pages)), "unread": len(unread),
                        "unread_ranges": chapters},
           "topics": topics}
    save(HERE / "coverage.json", out)

    def where(t):
        if t["unread_pages"]:
            return "unread: " + ", ".join(t["unread_pages"][:3])
        return "%d read pages mention it" % t["read_pages"] if t["read_pages"] else "not found"

    def why(t):
        if t["status"] == "thin":
            c = t["concept"]
            lack = [x for x, ok in (("description", c["described"]), ("claims", c["claims"])) if not ok]
            return "thin, %s has no %s" % (c["id"], " or ".join(lack))
        return "missing" + (", nearest %s %s" % (t["nearest"]["id"], t["nearest"]["en"]) if t.get("nearest") else "")

    def row(k, t):
        return "| %d | %s | %s | %.1f | %d%s | %s | %s |" % (
            k, t["name"], themes.get(t["theme"], "-"), t["weight"], len(t["years"]), " + listed" if t["listed"] else "",
            why(t), where(t))

    head = ["| # | Topic | Theme | Weight | Papers | Status | Textbook |", "|---|---|---|---|---|---|---|"]
    md = ["# Coverage gap audit: iGeo syllabus against Core", "",
          "Core commit `%s`, %d concepts. Sources: the official [test guidelines](%s) and %d written-test papers "
          "(2012-2026) from geoolympiad.org." % (data["sha"][:8], len(by_id), GUIDE, len(PAPERS) - len(failed)), "",
          "Topics were listed and matched by model calls, not by a human or an independent scientific review. "
          "Textbook hits are exact Thai-term searches of unverified OCR text, so they can miss pages.", "",
          "**Weight:** " + out["weighting"] + ".", "",
          "## Counts", "", "| Theme | Covered | Thin | Missing |", "|---|---|---|---|"]
    for n, name in themes.items():
        c = counts([t for t in topics if t["theme"] == n])
        md.append("| %s | %d | %d | %d |" % (name, c["covered"], c["thin"], c["missing"]))
    c = out["counts"]
    md += ["| **All topics** | %d | %d | %d |" % (c["covered"], c["thin"], c["missing"]), "",
           "## Ranked gaps (top 60; all in coverage.json)", "", *head]
    md += [row(k, t) for k, t in enumerate(gaps[:60], 1)]
    md += ["", "## Unread textbook pages", "",
           "%d of %d pages have been read by an extraction run; %d have not. Ranges mentioning a gap topic:" % (
               out["textbook"]["read"], len(pages), len(unread)), "",
           "Of %d gap topics, %d have their Thai term on an unread page, %d only on already-read pages, and %d were "
           "not found by this search." % (
               len(gaps), sum(1 for t in gaps if t["unread_pages"]),
               sum(1 for t in gaps if t["read_pages"] and not t["unread_pages"]),
               sum(1 for t in gaps if not t["read_pages"] and not t["unread_pages"])), "",
           "| Volume | PDF pages | Headings | Gap topics mentioned |", "|---|---|---|---|"]
    for x in [x for x in chapters if x["gap_topics"]][:20]:
        md.append("| %s | %d-%d | %s | %s |" % (x["volume"], x["from"], x["to"], "; ".join(x["headings"][:3]) or "-",
                                             ", ".join(x["gap_topics"][:8])))
    md += ["", "## Cost", "", "$%.3f of the $%.2f cap (%s)." % (
        spent(), CAP, ", ".join("%s $%.3f" % kv for kv in models.items()))]
    if failed:
        md += ["", "Papers that could not be processed: %s." % ", ".join(str(f["year"]) for f in failed)]
    (HERE / "REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("counts", out["counts"], "unread pages", len(unread), "disputed", disputed, "cost", out["cost_usd"])
    for k, t in enumerate(gaps[:10], 1):
        print(k, t["name"], t["weight"], why(t), where(t))


if __name__ == "__main__":
    main()
