#!/usr/bin/env python3
"""Build a self-contained preview page (thumbnails inlined) of Commons candidates with credits.
  python3 commons_preview.py [--out preview.html] [--skip "Earth flow,Agricultural systems"]
Serial, generic User-Agent, no model calls."""
import argparse, base64, html, json, pathlib, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
UA = "GeoImageFinder/0.1 (educational research script; serial requests)"


def fetch(url):
    for a in range(4):
        try:
            time.sleep(2)
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60)
            return r.read(), r.headers.get("Content-Type", "image/png").split(";")[0]
        except Exception:
            time.sleep(8 * (a + 1))
    return None, None


ap = argparse.ArgumentParser()
ap.add_argument("--out", default="commons-preview.html"); ap.add_argument("--skip", default="")
ap.add_argument("--per", type=int, default=2)
a = ap.parse_args()
skip = set(a.skip.split(","))
items = json.load(open(ROOT / "03_Atlas_Core/visuals/audit/commons-candidates.json", encoding="utf-8"))["items"]
cards = []
for i in items:
    if i["label"] in skip: continue
    for c in i["candidates"][: a.per]:
        if not c.get("thumb_url"): continue
        b, ct = fetch(c["thumb_url"])
        if not b: print("fail", c["file"]); continue
        uri = f"data:{ct};base64," + base64.b64encode(b).decode()
        cards.append(f'<figure><h2>{html.escape(i["label"])} <small>{i["id"]}</small></h2><img src="{uri}" alt="{html.escape(c["file"])}">'
                     f'<figcaption><b>{html.escape(c["file"][5:])}</b><br>{html.escape(c["attribution"])}<br>'
                     f'<a href="{c["source_url"]}">source</a> · {html.escape(c["license"])}</figcaption></figure>')
        print("ok", c["file"])
page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Commons diagram candidates</title>'
        '<meta name="claude:search" content="Preview of openly licensed diagram candidates from Wikimedia Commons for geography atlas concepts, each with author, license and source link. Simple scrolling list of images with credits. Candidates for review, not approved.">'
        '<style>body{margin:0 auto;padding:16px;max-width:760px;font:15px -apple-system,Helvetica,Arial,sans-serif;color:#1d1d1f}h1{font-size:20px}'
        'h2{font-size:16px;margin:0 0 8px}small{color:#6e6e73;font-weight:400}figure{margin:0 0 26px}'
        'img{width:100%;height:auto;border:1px solid #e5e5ea;border-radius:12px;background:#fff}'
        'figcaption{font-size:12.5px;color:#6e6e73;margin-top:6px;line-height:1.45}a{color:#0071e3}</style></head><body>'
        '<h1>Commons candidates (unreviewed)</h1><p style="color:#6e6e73">Only PD, CC0, CC BY and CC BY-SA files kept. '
        'A person must check scientific fit before use.</p>' + "".join(cards) + "</body></html>")
open(a.out, "w", encoding="utf-8").write(page)
print(len(cards), "cards", len(page), "bytes")
