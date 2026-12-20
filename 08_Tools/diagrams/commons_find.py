#!/usr/bin/env python3
"""Find openly licensed diagram candidates on Wikimedia Commons for shortlisted concepts.

Deterministic, no model calls, serial requests (1 s apart), generic User-Agent (no project or personal info).
  python3 commons_find.py --top 30 [--ids G000989,G001002] [--out 03_Atlas_Core/visuals/audit/commons-candidates.json]
Keeps only PD / CC0 / CC BY / CC BY-SA (no NC, ND, GFDL-only, fair use). Records author, license, source URL, attribution.
Candidates are NOT approved assets: a person must check scientific fit before any is integrated.
"""
import argparse, urllib.error, html, json, pathlib, re, time, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
API = "https://commons.wikimedia.org/w/api.php"
UA = "GeoImageFinder/0.1 (educational research script; serial requests)"
OK_EXT = (".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp")
KEY = re.compile(r"diagram|cross.?section|schematic|profile|process|cycle|structure|map|chart|graph|model|scheme|formation|types", re.I)


def get(params):
    q = urllib.parse.urlencode({**params, "format": "json", "formatversion": "2", "maxlag": "10"})
    err = None
    for a in range(6):
        try:
            time.sleep(2.0)
            r = json.load(urllib.request.urlopen(urllib.request.Request(API + "?" + q, headers={"User-Agent": UA}), timeout=60))
            if "error" in r:  # e.g. maxlag: HTTP 200 with an error body, must not be read as "no results"
                err = RuntimeError(r["error"].get("code")); time.sleep(10 * (a + 1)); continue
            return r
        except urllib.error.HTTPError as e:
            err = e; time.sleep(min(120, int(e.headers.get("Retry-After") or 15 * (a + 1))))
        except Exception as e:
            err = e; time.sleep(5 * (a + 1))
    raise RuntimeError(err)


def clean(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def license_ok(m):
    lic = clean((m.get("LicenseShortName") or {}).get("value", "")).lower()
    if not lic: return None
    if "public domain" in lic or lic == "pd" or lic.startswith(("pd-", "pd ", "cc0")): return "PD/CC0"
    if any(x in lic for x in ("nc", "nd", "fair", "gfdl", "non-free", "all rights")): return None
    if lic.startswith("cc by-sa"): return "CC BY-SA"
    if lic.startswith("cc by"): return "CC BY"
    return None


def find(label, limit=12):
    seen = {}
    for q in (f"{label} diagram", f"{label} cross section schematic"):
        r = get({"action": "query", "list": "search", "srsearch": q, "srnamespace": "6", "srlimit": str(limit)})
        for h in r.get("query", {}).get("search", []):
            seen[h["title"]] = 1
    titles = [t for t in seen if t.lower().endswith(OK_EXT)][:20]
    if not titles: return []
    r = get({"action": "query", "titles": "|".join(titles), "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime",
             "iiurlwidth": "640", "iiextmetadatafilter": "LicenseShortName|LicenseUrl|Artist|Credit|ImageDescription|Attribution"})
    out = []
    words = [w for w in re.findall(r"[a-z]+", label.lower()) if len(w) > 3]
    for p in r.get("query", {}).get("pages", []):
        ii = (p.get("imageinfo") or [None])[0]
        if not ii: continue
        m = ii.get("extmetadata", {}); lic = license_ok(m)
        if not lic or ii.get("width", 0) < 400: continue
        t = p["title"].lower()
        if words and not any(re.search(r"\b" + w, t) for w in words): continue
        score = sum(bool(re.search(r"\b" + w + r"\b", t)) for w in words) * 2 + (1 if KEY.search(t) else 0) + (1 if t.endswith(".svg") else 0)
        author = clean((m.get("Artist") or {}).get("value", "")) or "unknown"
        out.append({"file": p["title"], "score": score, "license": lic, "license_name": clean(m["LicenseShortName"]["value"]),
                    "license_url": clean((m.get("LicenseUrl") or {}).get("value", "")), "author": author[:200],
                    "source_url": ii["descriptionurl"], "thumb_url": ii.get("thumburl"), "width": ii.get("width"), "height": ii.get("height"),
                    "description": clean((m.get("ImageDescription") or {}).get("value", ""))[:200],
                    "attribution": f"{author[:120]}, {clean(m['LicenseShortName']['value'])}, via Wikimedia Commons"})
    return sorted(out, key=lambda c: -c["score"])[:3]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=30); ap.add_argument("--ids", default="")
    ap.add_argument("--out", default=str(ROOT / "03_Atlas_Core/visuals/audit/commons-candidates.json"))
    a = ap.parse_args()
    items = json.load(open(ROOT / "03_Atlas_Core/visuals/audit/shortlist.json", encoding="utf-8"))["items"]
    ids = [i for i in a.ids.split(",") if i]
    want = [i for i in items if i["id"] in ids]
    sel = want + [i for i in items if i not in want][: a.top]
    out = pathlib.Path(a.out)
    prev = {i["id"]: i for i in json.load(open(out, encoding="utf-8"))["items"]} if out.exists() else {}
    res = []
    for it in sel:
        if prev.get(it["id"], {}).get("candidates"):  # resume: keep earlier hits, retry only empty ones
            res.append(prev[it["id"]]); continue
        try: c = find(it["label"])
        except RuntimeError as e: print("skip", it["id"], e, flush=True); c = []
        res.append({"id": it["id"], "label": it["label"], "candidates": c})
        print(it["id"], it["label"], len(c), flush=True)
        json.dump({"schema": "tgeo-commons-candidates-0.1", "items": res + [prev[i["id"]] for i in sel[len(res):] if i["id"] in prev]},
                  open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
