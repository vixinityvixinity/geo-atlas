#!/usr/bin/env python3
"""Crop kept, diagram-like Physical Geology 2e figures out of the PDF as PNGs, with credits.

Deterministic, no model calls, no network. Needs poppler (pdftohtml, pdftoppm) and Pillow.
  python3 pg_crop.py --pdf Physical-Geology-2nd-Edition.pdf [--all-kept] [--out-dir 03_Atlas_Core/visuals/pg-figures]
Input: audit/physgeo-figures.json (from pg_figures.py). Writes PG-<figure>.png (<=1000 px wide) and
manifest.json (figure, page, caption, license, attribution, source book). A figure's image is the embedded
raster closest above its caption line on the same page; figures with no such image are listed as "no_image".
PNGs are saved with a 256-colour palette (about 100 KB each) so they can be committed for the diagram overlays.
"""
import argparse, json, pathlib, re, subprocess, tempfile, xml.etree.ElementTree as ET
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]
MIN_W, MIN_H = 120, 70  # pdftohtml units (zoom 1.5): ignore small icons


def page_layout(pdf, page, tmp):
    base = pathlib.Path(tmp) / f"p{page}"
    subprocess.run(["pdftohtml", "-xml", "-f", str(page), "-l", str(page), "-q", pdf, str(base)], check=True, capture_output=True)
    root = ET.parse(str(base) + ".xml").getroot()
    pg = root.find("page")
    imgs = [dict(top=float(i.get("top")), left=float(i.get("left")), w=float(i.get("width")), h=float(i.get("height")))
            for i in pg.iter("image")]
    caps = {}
    for t in pg.iter("text"):
        txt = "".join(t.itertext())
        m = re.match(r"\s*Figure (\d+\.\d+\.\d+)\b", txt)
        if m and "image description" not in txt.lower(): caps.setdefault(m.group(1), float(t.get("top")))
    return float(pg.get("width")), float(pg.get("height")), imgs, caps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True); ap.add_argument("--all-kept", action="store_true")
    ap.add_argument("--figures", default="", help="comma list of figure ids to crop even if kind_guess is not 'diagram' (caption says diagram, merged into the existing manifest)")
    ap.add_argument("--out-dir", default=str(ROOT / "03_Atlas_Core/visuals/pg-figures"))
    ap.add_argument("--dpi", type=int, default=150)
    a = ap.parse_args()
    items = json.load(open(ROOT / "03_Atlas_Core/visuals/audit/physgeo-figures.json", encoding="utf-8"))["items"]
    extra = {f for f in a.figures.split(",") if f}
    want = [i for i in items if i["kept"] and (a.all_kept or i["kind_guess"] == "diagram" or i["figure"] in extra)]
    if extra: want = [i for i in want if i["figure"] in extra]
    out = pathlib.Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    manifest, cache = [], {}
    with tempfile.TemporaryDirectory() as tmp:
        for it in want:
            pno = it["page"]
            if pno not in cache:
                W, H, imgs, caps = page_layout(a.pdf, pno, tmp)
                subprocess.run(["pdftoppm", "-png", "-r", str(a.dpi), "-f", str(pno), "-l", str(pno), "-singlefile", a.pdf, f"{tmp}/r{pno}"], check=True)
                cache[pno] = (W, H, imgs, caps, Image.open(f"{tmp}/r{pno}.png").convert("RGB"))
            W, H, imgs, caps, rend = cache[pno]
            ctop = caps.get(it["figure"])
            cand = [i for i in imgs if i["w"] >= MIN_W and i["h"] >= MIN_H and (ctop is None or i["top"] + i["h"] <= ctop + 25)]
            rec = {k: it[k] for k in ("figure", "page", "caption", "license", "attribution", "concepts")}
            rec["source"] = "Physical Geology, 2nd ed., Steven Earle, BCcampus, CC BY 4.0 (https://opentextbc.ca/physicalgeology2ed/)"
            if not cand:
                rec["status"] = "no_image"; manifest.append(rec); continue
            im = max(cand, key=lambda i: i["top"] + i["h"])  # nearest above the caption
            s = rend.width / W
            box = [int(im["left"] * s), int(im["top"] * s), int((im["left"] + im["w"]) * s), int((im["top"] + im["h"]) * s)]
            crop = rend.crop(box)
            if crop.width > 1000: crop = crop.resize((1000, int(crop.height * 1000 / crop.width)), Image.LANCZOS)
            fn = f"PG-{it['figure']}.png"; crop.quantize(256, method=Image.Quantize.MEDIANCUT).save(out / fn)  # 256 colours: a third of the size, so the crops can live in git
            rec.update(status="cropped", file=f"03_Atlas_Core/visuals/pg-figures/{fn}", width=crop.width, height=crop.height)
            manifest.append(rec)
    mp = out / "manifest.json"
    if extra and mp.exists():  # merge: keep earlier crops, replace same figures
        old = [m for m in json.load(open(mp, encoding="utf-8"))["items"] if m["figure"] not in extra]
        manifest = old + manifest
    json.dump({"schema": "tgeo-pg-figures-0.1", "items": manifest}, open(out / "manifest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(want), "figures,", sum(m["status"] == "cropped" for m in manifest), "cropped,", sum(m["status"] == "no_image" for m in manifest), "no image")


main()
