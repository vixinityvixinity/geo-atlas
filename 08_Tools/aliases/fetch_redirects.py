"""Fetch Wikipedia redirect titles (other names for the same article) for Core concepts. $0, serial, resumable.

For every concept whose description names an English Wikipedia article (or whose label is used as a title) it asks the
MediaWiki API for prop=redirects, 50 titles per request, one request at a time with a pause, backing off on HTTP 429.
Section redirects (those with a fragment) are recorded separately: they name narrower topics, not synonyms.
Output: 03_Atlas_Core/proposals/aliases/redirects-raw.json  (checkpointed after every request; rerun resumes).
Usage: python -B -X utf8 08_Tools/aliases/fetch_redirects.py [--pause 1.5] [--limit N]
"""
import argparse, json, time, urllib.parse, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "03_Atlas_Core/proposals/aliases/redirects-raw.json"
API = "https://en.wikipedia.org/w/api.php"
UA = "TGeoAtlas-synonyms/0.1 (educational geography atlas; redirect names only)"


def title_of(c):
    for s in ((c.get("description") or {}).get("sources") or {}).values():
        if s.get("kind") == "wikipedia_revision" and "://en." in s.get("url", ""):
            return s["title"]
    return c["label"]["en"]


def get(params, tries=6):
    url = API + "?" + urllib.parse.urlencode(params)
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
                body = r.read().decode("utf-8")
            if body.lstrip().startswith("{"): return json.loads(body)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503): raise
        except urllib.error.URLError:
            pass
        time.sleep(min(120, 10 * 2 ** k))
    raise SystemExit("rate limited or unreachable; rerun later to resume")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pause", type=float, default=1.5); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    concepts = json.loads((ROOT / "03_Atlas_Core/data/concepts.json").read_text(encoding="utf-8"))
    state = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"redirects": {}, "section": {}, "resolved": {}}
    todo = [(c["id"], title_of(c)) for c in concepts if c["id"] not in state["resolved"]]
    if a.limit: todo = todo[:a.limit]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    for i in range(0, len(todo), 50):
        chunk = todo[i:i + 50]
        by_title = {}
        for cid, t in chunk: by_title.setdefault(t, []).append(cid)
        d = get({"action": "query", "format": "json", "formatversion": 2, "prop": "redirects", "rdlimit": "max",
                 "rdnamespace": 0, "redirects": 1, "titles": "|".join(by_title)})
        q = d.get("query", {})
        norm = {n["from"]: n["to"] for n in q.get("normalized", [])}
        redir = {n["from"]: n["to"] for n in q.get("redirects", [])}
        pages = {p["title"]: p for p in q.get("pages", [])}
        cont = d.get("continue")
        while cont:  # more redirects for the same pages
            time.sleep(a.pause)
            d2 = get({"action": "query", "format": "json", "formatversion": 2, "prop": "redirects", "rdlimit": "max",
                      "rdnamespace": 0, "redirects": 1, "titles": "|".join(by_title), **cont})
            for p in d2.get("query", {}).get("pages", []):
                pages.setdefault(p["title"], {"title": p["title"], "redirects": []}).setdefault("redirects", []).extend(p.get("redirects", []))
            cont = d2.get("continue")
        for t, cids in by_title.items():
            final = redir.get(norm.get(t, t), norm.get(t, t))
            p = pages.get(final)
            for cid in cids:
                state["resolved"][cid] = {"title": t, "page": final if p and not p.get("missing") else None}
                if not p or p.get("missing"): continue
                for r in p.get("redirects", []):
                    (state["section"] if r.get("fragment") else state["redirects"]).setdefault(cid, []).append(r["title"])
        OUT.write_text(json.dumps(state, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{len(state['resolved'])} concepts resolved", flush=True)
        time.sleep(a.pause)


if __name__ == "__main__":
    main()
