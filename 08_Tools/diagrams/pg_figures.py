#!/usr/bin/env python3
"""Index figures, captions and per-figure licences of "Physical Geology, 2nd ed." (Steven Earle, BCcampus, CC BY 4.0).

Deterministic, no model calls, no network. Input is the book's Pressbooks PDF (not committed: 260 MB).
  python3 pg_figures.py --pdf Physical-Geology-2nd-Edition.pdf [--out 03_Atlas_Core/visuals/audit/physgeo-figures.json]
Needs `pdftotext` (poppler).

Licence rule: the book is CC BY 4.0 except figures listed in its "Exceptions to the CC BY Licence" page
(all rights reserved, Google permission, CC BY-NC, CC BY-SA, CC BY-NC-ND). A figure is KEPT only if every
listed part is CC BY-SA, or it is not listed (CC BY). A multi-part figure with any other exception is dropped.
Captions that name a non-commercial / no-derivatives / permission / copyright holder are also dropped.
Kept figures are candidates, not approved assets; the page is recorded so the figure can be cropped later.
"""
import argparse, collections, json, pathlib, re, subprocess

ROOT = pathlib.Path(__file__).resolve().parents[2]
CATS = ["All rights reserved", "Permission from Google", "CC BY-NC-ND", "CC BY-NC", "CC BY-SA"]
BAD_CAPTION = re.compile(r"all rights reserved|permission|non-?commercial|\bCC BY-NC|\bND\b|©\s*\w", re.I)


def text_pages(pdf, layout):
    args = ["pdftotext"] + (["-layout"] if layout else []) + [pdf, "-"]
    return subprocess.run(args, capture_output=True, text=True, check=True).stdout.split("\f")


def parse_exceptions(pages):
    txt = "\n".join(pages[:40])
    i = [m.start() for m in re.finditer(r"Exceptions to the CC BY Licence", txt)][1]
    j = txt.index("Acknowledgments", i)
    cat, out = None, collections.defaultdict(set)
    for ln in txt[i:j].splitlines():
        s = ln.strip()
        if s in CATS: cat = s; continue
        m = re.match(r"[•\u2022]\s*(?:Figure|Fig\.)\s+(.*)", s)
        if m and cat:
            ids = re.findall(r"(\d+\.\d+\.\d+|\d+\.\d+|\d+[A-Z])", m.group(1).split(":")[0])
            for n in ids: out[n].add(cat)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--out", default=str(ROOT / "03_Atlas_Core/visuals/audit/physgeo-figures.json"))
    a = ap.parse_args()
    lay = text_pages(a.pdf, True)
    exc = parse_exceptions(lay)
    raw = text_pages(a.pdf, False)
    figs = {}
    for pno, page in enumerate(raw, 1):
        lines = page.splitlines()
        for k, ln in enumerate(lines):
            m = re.match(r"\s*Figure (\d+\.\d+\.\d+)\.?\s*(.*)", ln)
            if not m: continue
            fid, rest = m.group(1), m.group(2)
            blk = [rest]
            for nx in lines[k + 1:k + 8]:
                if not nx.strip(): break
                blk.append(nx.strip())
            text = " ".join(blk).strip()
            f = figs.setdefault(fid, {"figure": fid, "page": pno, "caption": "", "description": ""})
            if re.match(r"image description\s*:", text, re.I) or "image description:" in rest.lower():
                f["description"] = re.sub(r"^image description\s*:\s*", "", text, flags=re.I)[:700]
            elif len(text) > len(f["caption"]) and "image description" not in text.lower()[:20]:
                f["tag"] = f.get("tag") or "[Image Description]" in text
                f["caption"] = re.sub(r"\[Image Description\]", "", text).strip(); f["page"] = pno
    from_core = json.load(open(ROOT / "03_Atlas_Core/data/concepts.json", encoding="utf-8"))
    sl = {i["id"] for i in json.load(open(ROOT / "03_Atlas_Core/visuals/audit/shortlist.json", encoding="utf-8"))["items"]}
    # match only shortlisted concepts or multi-word labels: single generic words ("Valley", "Development") are noise
    labels = [(c["id"], c["label"]["en"]) for c in from_core if len(c["label"]["en"]) >= 5 and (c["id"] in sl or " " in c["label"]["en"].strip())]
    pats = [(i, l, re.compile(r"\b" + re.escape(l.lower()) + r"s?\b")) for i, l in labels]
    out = []
    for fid, f in sorted(figs.items(), key=lambda t: [int(x) for x in t[0].split(".")]):
        if not f["caption"]: continue
        cats = set()
        for n in (fid, fid.rsplit(".", 1)[0]):
            if n == fid: cats |= exc.get(fid, set())
        letters = [k for k in exc if re.fullmatch(re.escape(fid) + r"[a-z]", k)]
        for k in letters: cats |= exc[k]
        kept = (not cats or cats == {"CC BY-SA"}) and not BAD_CAPTION.search(f["caption"])
        lic = "CC BY-SA" if cats == {"CC BY-SA"} else "CC BY"
        hay = (f["caption"] + " " + f["description"]).lower()
        match = [{"id": i, "label": l} for i, l, p in pats if p.search(hay)][:8]
        out.append({**{k: v for k, v in f.items() if k != "tag"}, "kind_guess": "diagram" if (f["description"] or f.get("tag")) else "photo_or_unknown", "exceptions": sorted(cats),
                    "kept": kept, "license": lic if kept else None,
                    "attribution": f"Steven Earle, Physical Geology 2nd ed., BCcampus, Figure {fid}, {lic} (CC BY 4.0 unless noted)" if kept else None,
                    "concepts": match})
    json.dump({"schema": "tgeo-physgeo-figures-0.1", "source": "Physical Geology, 2nd ed., S. Earle, BCcampus, CC BY 4.0",
               "counts": {"figures": len(out), "kept": sum(o["kept"] for o in out), "diagram_like_kept": sum(o["kept"] and o["kind_guess"] == "diagram" for o in out),
                          "kept_with_concepts": sum(o["kept"] and bool(o["concepts"]) for o in out)}, "items": out},
              open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.load(open(a.out, encoding="utf-8"))["counts"], "exception ids:", len(exc))


main()
