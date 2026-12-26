"""Fetch independent synonym evidence for Core concepts. $0, serial, resumable.

For each concept's English Wikipedia article it records
  - "bold": the alternative names in bold in the article's opening paragraph (Wikipedia style: first bold = title, the
    following bold names = other names for the same subject), from the lead wikitext (20 titles per request);
  - "wikidata": the English "also known as" aliases of the linked Wikidata item (50 titles per request).
Requests go one at a time with a pause and back off on HTTP 429. Wikidata is skipped (recorded as null) when the host is
unreachable, so the script also works where only Wikipedia is allowed.
Output: 03_Atlas_Core/proposals/aliases-sources/sources-raw.json (checkpointed; rerun resumes).
Usage: python -I -B -X utf8 08_Tools/aliases/fetch_sources.py [--pause 1.2] [--limit N]
"""
import argparse, json, re, sys, time, urllib.parse, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "03_Atlas_Core/proposals/aliases-sources/sources-raw.json"
UA = "TGeoAtlas-synonyms/0.2 (educational geography atlas; lead names and aliases only)"
WP, WD = "https://en.wikipedia.org/w/api.php", "https://www.wikidata.org/w/api.php"


def title_of(c):
    for s in ((c.get("description") or {}).get("sources") or {}).values():
        if s.get("kind") == "wikipedia_revision" and "://en." in s.get("url", ""):
            return s["title"]
    return c["label"]["en"]


def get(url, params, tries=6, soft=False):
    full = url + "?" + urllib.parse.urlencode(params)
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(full, headers={"User-Agent": UA}), timeout=60) as r:
                body = r.read().decode("utf-8")
            if body.lstrip().startswith("{"): return json.loads(body)
        except urllib.error.HTTPError as e:
            if e.code == 403 and soft: return None
            if e.code not in (429, 503): raise
        except urllib.error.URLError:
            if soft and k >= 1: return None
        time.sleep(min(90, 8 * 2 ** k))
    raise SystemExit("rate limited or unreachable; rerun to resume")


def strip_templates(t):
    prev = None
    while prev != t:  # innermost first
        prev, t = t, re.sub(r"\{\{[^{}]*\}\}", "", t)
    return t


def lead_bold(wikitext):
    t = re.sub(r"<!--.*?-->", "", wikitext, flags=re.S)
    t = re.sub(r"<ref[^>]*?/>|<ref[^>]*>.*?</ref>", "", t, flags=re.S)
    t = strip_templates(t)
    t = re.sub(r"\[\[(?:File|Image|Category):[^\]]*(?:\[\[[^\]]*\]\][^\]]*)*\]\]", "", t, flags=re.I)
    lead = re.split(r"\n==", t, maxsplit=1)[0]
    for para in lead.split("\n"):
        if "'''" in para and not para.lstrip().startswith(("|", "*", "!", "{", ":")):
            seg = para
            break
    else:
        return []
    out = []
    for m in re.finditer(r"'''(?!')(.+?)'''", seg):
        s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", m.group(1))
        s = re.sub(r"''+|<[^>]+>|&nbsp;", " ", s)
        s = re.sub(r"\s+", " ", s).strip(" ,;:.")
        if s and s not in out: out.append(s)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pause", type=float, default=1.2); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    concepts = json.loads((ROOT / "03_Atlas_Core/data/concepts.json").read_text(encoding="utf-8"))
    st = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"pages": {}, "by_concept": {}, "wd_skipped": False}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    save = lambda: OUT.write_text(json.dumps(st, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    wanted = {}
    for c in concepts: wanted.setdefault(title_of(c), []).append(c["id"])
    todo = [t for t in wanted if t not in st["pages"]]
    if a.limit: todo = todo[:a.limit]
    print(len(wanted), "titles;", len(todo), "to fetch", file=sys.stderr)
    for i in range(0, len(todo), 20):  # Wikipedia lead names
        chunk = todo[i:i + 20]
        d = get(WP, {"action": "query", "format": "json", "formatversion": 2, "prop": "revisions", "rvprop": "content",
                     "rvslots": "main", "redirects": 1, "titles": "|".join(chunk)})
        q = d.get("query", {})
        mp = {n["from"]: n["to"] for n in q.get("normalized", [])}
        mp.update({n["from"]: n["to"] for n in q.get("redirects", [])})
        pages = {p["title"]: p for p in q.get("pages", [])}
        for t in chunk:
            p = pages.get(mp.get(mp.get(t, t), mp.get(t, t)))
            rec = {"resolved": p["title"] if p else None, "bold": [], "wikidata": None}
            if p and p.get("revisions"):
                rec["bold"] = lead_bold(p["revisions"][0]["slots"]["main"].get("content", ""))
            st["pages"][t] = rec
        save(); time.sleep(a.pause)
    if not st.get("wd_skipped"):  # Wikidata aliases
        pend = [t for t, r in st["pages"].items() if r["resolved"] and r["wikidata"] is None]
        for i in range(0, len(pend), 50):
            chunk = pend[i:i + 50]
            res = {st["pages"][t]["resolved"]: t for t in chunk}
            d = get(WD, {"action": "wbgetentities", "format": "json", "sites": "enwiki", "props": "aliases|sitelinks", "sitefilter": "enwiki",
                         "languages": "en", "normalize": 1, "titles": "|".join(res)}, soft=True)
            if d is None:
                st["wd_skipped"] = True; print("wikidata unreachable; skipped", file=sys.stderr); break
            if "error" in d or not d.get("entities"):
                st.setdefault("wd_errors", []).append({"titles": list(res)[:3], "resp": json.dumps(d)[:300]})
            for e in (d.get("entities") or {}).values():
                tt = ((e.get("sitelinks") or {}).get("enwiki") or {}).get("title")
                if tt in res:
                    st["pages"][res[tt]]["wikidata"] = [x["value"] for x in (e.get("aliases") or {}).get("en", [])]
            for rt, t in res.items():
                if st["pages"][t]["wikidata"] is None: st["pages"][t]["wikidata"] = []
            if "wd_sample" not in st: st["wd_sample"] = json.dumps(d, ensure_ascii=False)[:1500]
            save(); time.sleep(a.pause)
    st["by_concept"] = {cid: t for t, ids in wanted.items() for cid in ids}
    save()
    print("done", len(st["pages"]), "pages", file=sys.stderr)


if __name__ == "__main__":
    main()
