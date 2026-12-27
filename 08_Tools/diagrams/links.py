#!/usr/bin/env python3
"""Diagram part -> concept links: validate and build. Deterministic, no model calls.

  python3 08_Tools/diagrams/links.py validate   # exit 1 on errors, prints gap report
  python3 08_Tools/diagrams/links.py build      # linked SVGs, reverse index, preview page

Part lists: 03_Atlas_Core/visuals/links/VIS-*.json (contract in links/README.md).
Source files are never edited. Our own SVGs get tagged copies in visuals/diagrams/linked/; a third-party
raster image (Commons) keeps its exact bytes (checked by sha1) and gets a separate overlay SVG of tappable regions.
"""
import hashlib
import os
import html
import struct
import json
import re
import unicodedata
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VIS = ROOT / "03_Atlas_Core/visuals"
LINKS = VIS / "links"
CORE = ROOT / "03_Atlas_Core/data"
STATUSES = {"proposed", "accepted", "rejected", "gap"}
ROLES = ("subject", "mention")
TEXT_RE = re.compile(r"<text\b([^>]*)>([^<]*)</text>")


sys.path.insert(0, str(Path(__file__).parent))
import subjects as S  # noqa: E402
import duplicates as D  # noqa: E402


def load_core():
    concepts = {c["id"]: c for c in json.loads((CORE / "concepts.json").read_text("utf-8"))}
    try:
        heads = json.loads((CORE / "headings.json").read_text("utf-8"))
        heads = heads if isinstance(heads, list) else heads.get("headings", [])
        for h in heads:
            concepts.setdefault(h.get("id"), h)
    except FileNotFoundError:
        pass
    return concepts


def load_lists():
    return [json.loads(p.read_text("utf-8")) for p in sorted(LINKS.glob("VIS-*.json"))]


IMAGE_SLOT = "__TGEO_IMAGE__"  # build_regions.py swaps in the image as a data URI


THIRD_PARTY = ("commons", "textbook")


def raster(path):
    return path.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif")


def overlaid(d, path):
    """A third-party image (any raster, or someone else's SVG) is shown unmodified under a separate overlay."""
    return raster(path) or (path.suffix.lower() == ".svg" and d.get("source", {}).get("origin") in THIRD_PARTY)


def image_size(path):
    b = path.read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", b[6:10])
    if path.suffix.lower() == ".svg":
        head = re.search(rb"<svg\b[^>]*>", b).group(0).decode("utf-8", "replace")
        vb = re.search(r'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', head)
        if vb:
            return round(float(vb.group(1))), round(float(vb.group(2)))
        wh = [re.search(r'\b%s="([\d.]+)' % k, head) for k in ("width", "height")]
        return round(float(wh[0].group(1))), round(float(wh[1].group(1)))
    i = 2
    while i < len(b):  # JPEG: walk the markers to the frame header
        marker, size = b[i + 1], struct.unpack(">H", b[i + 2:i + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
            return w, h
        i += 2 + size
    raise ValueError(f"cannot read image size of {path}")


def texts_in(svg):
    return [html.unescape(m.group(2)) for m in TEXT_RE.finditer(svg)]


def validate(lists, concepts):
    errors, gaps = [], []
    specs = {i["id"]: i for i in json.loads((VIS / "diagrams/specs.json").read_text("utf-8"))["items"]}
    for d in lists:
        vid = d.get("diagram")
        where = f"{vid}"
        if d.get("schema") != "tgeo-diagram-links-0.1":
            errors.append(f"{where}: bad schema tag")
        if vid not in specs:
            errors.append(f"{where}: not in diagrams/specs.json")
        elif not specs[vid].get("alt_en"):
            errors.append(f"{where}: spec has no alt_en")
        svg_path = ROOT / d.get("file", "")
        svg = ""
        if not svg_path.is_file():
            errors.append(f"{where}: file missing {d.get('file')}")
        elif overlaid(d, svg_path):
            if hashlib.sha1(svg_path.read_bytes()).hexdigest() != d.get("source", {}).get("file_sha1"):
                errors.append(f"{where}: image bytes differ from source.file_sha1 (third-party files stay unmodified)")
        else:
            svg = svg_path.read_text("utf-8")
        src = d.get("source", {})
        if src.get("origin") in THIRD_PARTY:
            for k in ("license", "author", "source_url", "attribution", "file_sha1"):
                if not src.get(k):
                    errors.append(f"{where}: {src['origin']} source missing {k}")
        elif src.get("origin") != "original_drawing":
            errors.append(f"{where}: source.origin must be original_drawing, commons or textbook")
        if d.get("main_concept") and d["main_concept"] not in concepts:
            errors.append(f"{where}: main_concept {d['main_concept']} not in Core")
        if foreign(specs.get(vid, {}).get("title_en", "")) or any(foreign(p.get("label_en", "")) for p in d.get("parts", [])):
            errors.append(f"{where}: title_en and label_en must be English; cover foreign text in the image with translation.labels")
        if d.get("translation") and not (svg_path.is_file() and overlaid(d, svg_path)):
            errors.append(f"{where}: translation applies only to a third-party image")
        for c in d.get("translation", {}).get("labels", []):
            box = c.get("box", [])
            if len(box) != 4 or not (0 <= box[0] < box[2] <= 1 and 0 <= box[1] < box[3] <= 1) or not isinstance(c.get("en"), list) or not c.get("fill"):
                errors.append(f"{where}: translation label needs box [x0,y0,x1,y1] in 0..1, en lines and fill")
        seen, present = set(), texts_in(svg)
        for p in d.get("parts", []):
            w = f"{vid}/{p.get('part')}"
            if p.get("part") in seen:
                errors.append(f"{w}: duplicate part id")
            seen.add(p.get("part"))
            if p.get("listed"):
                errors.append(f"{w}: 'listed' is replaced by role + reviewed (see links/README.md)")
            if p.get("status") == "accepted" and p.get("concept") and p.get("role") not in ROLES:
                errors.append(f"{w}: accepted part needs role 'subject' (the diagram is about it) or 'mention' (it only appears in it)")
            if p.get("reviewed") and p.get("role") != "subject":
                errors.append(f"{w}: reviewed:true only applies to role 'subject'")
            st = p.get("status")
            if st not in STATUSES:
                errors.append(f"{w}: bad status {st}")
            c = p.get("concept")
            if c is None:
                if st == "accepted":
                    errors.append(f"{w}: accepted part needs a concept")
                gaps.append(f"{w}: '{p.get('label_en')}' has no Core concept")
            elif c not in concepts:
                errors.append(f"{w}: concept {c} not in Core")
            if not p.get("caption_en"):
                errors.append(f"{w}: caption_en required (fallback when concept has no description)")
            r = p.get("region", {})
            if "svg_text" in r and overlaid(d, svg_path):
                errors.append(f"{w}: a third-party image is not tagged; use norm_polygon")
            elif "svg_text" in r:
                for t in r["svg_text"]:
                    if t not in present:
                        errors.append(f"{w}: no <text> '{t}' in SVG")
            elif "norm_polygon" in r:
                poly = r["norm_polygon"]
                if len(poly) < 3 or any(not (0 <= x <= 1 and 0 <= y <= 1) for x, y in poly):
                    errors.append(f"{w}: norm_polygon needs >=3 points in 0..1")
            else:
                errors.append(f"{w}: region needs svg_text or norm_polygon")
        subj = {p["concept"] for p in d.get("parts", []) if p.get("role") == "subject" and p.get("status") == "accepted" and p.get("concept")}
        if subj and d.get("main_concept") in concepts:
            keep, _ = S.subject_cluster(S.Graph(), d["main_concept"], subj)
            for p in d["parts"]:  # a subject part unrelated to the others in the Atlas is the signature of a mislink: needs a human reviewed flag
                if p.get("role") == "subject" and p.get("status") == "accepted" and p["concept"] not in keep and not p.get("reviewed"):
                    errors.append(f"{vid}/{p['part']}: subject {p['concept']} is unconnected to the diagram's other subjects; fix the link, mark role 'mention', or set reviewed:true")
    titles = {k: v.get("title_en", "") for k, v in specs.items()}
    dup_errors, warnings = D.check(lists, titles)
    for w in warnings:
        print("warn ", w)
    return errors + dup_errors, gaps


def is_subject(p):
    return p["status"] == "accepted" and bool(p.get("concept")) and p.get("role") == "subject"


def live(p):
    return p["status"] in ("accepted", "gap")


def tag_svg(svg, parts):
    for p in parts:
        if not live(p) or "svg_text" not in p.get("region", {}):
            continue
        for t in p["region"]["svg_text"]:
            def wrap(m, p=p, t=t):
                if html.unescape(m.group(2)) != t:
                    return m.group(0)
                a = m.group(1)
                x = float(re.search(r'\bx="([-\d.]+)"', a).group(1))
                y = float(re.search(r'\by="([-\d.]+)"', a).group(1))
                fs = 15 if 'class="t"' in a else 11.5 if 'class="s"' in a else 13
                fm = re.search(r"font-size:([\d.]+)px", a)
                fs = float(fm.group(1)) if fm else fs
                w = max(len(t) * fs * 0.56, 40) + 12
                if "text-anchor=\"middle\"" in a:
                    x0 = x - w / 2
                elif "text-anchor=\"end\"" in a:
                    x0 = x - w
                else:
                    x0 = x - 6
                cid = p.get("concept") or ""
                cls = "part" + ("" if cid else " gap")
                return (f'<g class="{cls}" id="p-{p["part"]}" data-part="{p["part"]}" data-concept="{cid}" '
                        f'role="button" tabindex="0" aria-label="{html.escape(p["label_en"])}">'
                        f'<rect class="tap" x="{x0 - 4:.1f}" y="{y - fs * 0.95 - 6:.1f}" width="{w + 8:.1f}" height="{fs * 1.3 + 12:.1f}"/>'
                        f'<rect class="hit" x="{x0:.1f}" y="{y - fs * 0.95 - 2:.1f}" width="{w:.1f}" height="{fs * 1.3 + 4:.1f}" rx="5"/>'
                        f'{m.group(0)}</g>')
            svg = TEXT_RE.sub(wrap, svg)
    return svg


def covers(d, w, h):
    """English text drawn over a third-party image's non-English labels; the image itself is not edited."""
    out = []
    for c in d.get("translation", {}).get("labels", []):
        x0, y0, x1, y1 = c["box"]
        lines = c["en"]
        lh = (y1 - y0) * h / max(1, len(lines))  # no lines: a plain patch over what is left of a label
        size = min([12.5, lh * 0.8] + [(x1 - x0) * w / (0.54 * len(t)) for t in lines])
        out.append(f'<g class="translated" style="pointer-events:none"><rect x="{x0 * w:.1f}" y="{y0 * h:.1f}" width="{(x1 - x0) * w:.1f}" height="{(y1 - y0) * h:.1f}" fill="{c["fill"]}"/>')
        for i, t in enumerate(lines):
            out.append(f'<text x="{x0 * w + 1:.1f}" y="{y0 * h + lh * (i + 0.5):.1f}" text-anchor="start" dominant-baseline="central" '
                       f'style="font:{size:.1f}px Helvetica,Arial,sans-serif;fill:#231f20">{html.escape(t)}</text>')
        out.append('</g>')
    return "".join(out)


def foreign(text):
    """Letters outside the Latin and Greek alphabets: the Atlas is English-first."""
    return any(ch.isalpha() and not unicodedata.name(ch, "").startswith(("LATIN", "GREEK", "MICRO")) for ch in text)


def overlay_svg(d, w, h, href, alt):
    """The untouched image plus a layer of tappable regions on top, one per live part."""
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" class="overlay" role="img" aria-label="{html.escape(alt)}">',
           f'<image href="{href}" x="0" y="0" width="{w}" height="{h}" preserveAspectRatio="none"/>', covers(d, w, h)]
    for p in d["parts"]:
        if not live(p) or "norm_polygon" not in p.get("region", {}):
            continue
        pts = [(x * w, y * h) for x, y in p["region"]["norm_polygon"]]
        xs, ys = [x for x, _ in pts], [y for _, y in pts]
        cid = p.get("concept") or ""
        out.append(f'<g class="part{"" if cid else " gap"}" id="p-{p["part"]}" data-part="{p["part"]}" data-concept="{cid}" '
                   f'role="button" tabindex="0" aria-label="{html.escape(p["label_en"])}">'
                   f'<rect class="tap" x="{min(xs):.1f}" y="{min(ys):.1f}" width="{max(xs) - min(xs):.1f}" height="{max(ys) - min(ys):.1f}"/>'
                   f'<polygon class="hit" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}"/>'
                   + (f'<text class="overlay-label" x="{sum(xs) / len(xs):.1f}" y="{sum(ys) / len(ys):.1f}" text-anchor="middle" dominant-baseline="middle">{html.escape(p["label_en"])}</text>'
                      if p["region"].get("draw_label") else "") + '</g>')
    return "".join(out) + "</svg>"


def build(lists, concepts):
    out = VIS / "diagrams/linked"
    out.mkdir(exist_ok=True)
    specs = {i["id"]: i for i in json.loads((VIS / "diagrams/specs.json").read_text("utf-8"))["items"]}
    reverse, bundle = {}, []
    graph = S.Graph()
    lists = [d for d in lists if not D.retired(d)]  # retired duplicates keep their ID and file but are not shown
    for d in lists:
        src = ROOT / d["file"]
        if overlaid(d, src):
            w, h = image_size(src)
            name = d["diagram"] + ".overlay.svg"
            rel = Path(os.path.relpath(src, out))  # the standalone overlay opens with the original beside it
            (out / name).write_text(overlay_svg(d, w, h, rel.as_posix(), specs[d["diagram"]]["alt_en"]), "utf-8")
            d["_image"] = src.relative_to(ROOT).as_posix()
        else:
            name = src.name
            (out / name).write_text(tag_svg(src.read_text("utf-8"), d["parts"]), "utf-8")
        subjects = {p["concept"] for p in d["parts"] if is_subject(p)}  # what the diagram is about; mentions stay tappable only
        if subjects and d["main_concept"] not in {p["concept"] for p in d["parts"] if live(p)} \
                and d["main_concept"] in S.subject_cluster(graph, d["main_concept"], subjects | {d["main_concept"]})[0]:
            subjects.add(d["main_concept"])  # an unlabelled main concept counts only when the Atlas connects it to the subject labels
        subjects = sorted(subjects)
        d["_subjects"] = subjects
        d["_main"] = d["main_concept"] if d["main_concept"] in subjects else (S.subject_cluster(graph, subjects[0], set(subjects))[1] if subjects else d["main_concept"])
        for p in d["parts"]:  # a concept lists the diagram only through a subject part; every part stays tappable
            if is_subject(p):
                reverse.setdefault(p["concept"], []).append({"diagram": d["diagram"], "part": p["part"]})
        if d["_main"] in subjects and d["_main"] not in {p["concept"] for p in d["parts"] if live(p)}:
            reverse.setdefault(d["_main"], []).append({"diagram": d["diagram"], "part": None})
        svg_out = (out / name).read_text("utf-8")
        if d.get("_image"):
            svg_out = re.sub(r'<image href="[^"]*"', f'<image href="{IMAGE_SLOT}"', svg_out, count=1)
        bundle.append({"id": d["diagram"], "title": specs[d["diagram"]]["title_en"], "svg": svg_out, "source": d["source"],
                       "image": d.get("_image"), "parts": [p for p in d["parts"] if live(p)]})
    (LINKS / "reverse_index.json").write_text(json.dumps(reverse, indent=1, sort_keys=True), "utf-8")
    need = set(reverse) | {p["concept"] for b in bundle for p in b["parts"] if p["concept"]}
    cinfo = {}
    for c in need:
        rec = concepts[c]
        desc = (rec.get("description") or {}).get("en") or rec.get("summary") or ""
        cinfo[c] = {"name": rec["label"]["en"], "desc": desc}
    tpl = (Path(__file__).parent / "links_viewer.html").read_text("utf-8")
    def inline(b):  # the standalone preview (in links/) points at the original image beside it in the repo
        if not b.get("image"):
            return b
        return dict(b, svg=b["svg"].replace(IMAGE_SLOT, Path(os.path.relpath(ROOT / b["image"], LINKS)).as_posix()))
    data = json.dumps({"diagrams": [inline(b) for b in bundle], "concepts": cinfo, "reverse": reverse}, ensure_ascii=False).replace("</", "<\\/")
    compact = [{"id": b["id"], "title": b["title"], "svg": b["svg"], "source": b["source"], **({"image": b["image"]} if b.get("image") else {}),
                "main": next(d["_main"] for d in lists if d["diagram"] == b["id"]),
                "subjects": next(d["_subjects"] for d in lists if d["diagram"] == b["id"]),
                "parts": [{k: p[k] for k in ("part", "label_en", "concept", "caption_en")} for p in b["parts"]]}
               for b in bundle]
    (LINKS / "diagrams.json").write_text(json.dumps({"schema": "tgeo-diagram-bundle-0.1", "diagrams": compact},
                                                    ensure_ascii=False, separators=(",", ":")), "utf-8")
    (LINKS / "preview.html").write_text(tpl.replace("/*DATA*/null", data), "utf-8")
    print(f"built {len(bundle)} diagrams, {sum(len(v) for v in reverse.values())} links, preview.html")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "validate"
    lists, concepts = load_lists(), load_core()
    errors, gaps = validate(lists, concepts)
    for e in errors:
        print("ERROR", e)
    for g in gaps:
        print("gap  ", g)
    graph = S.Graph()  # section-vote warnings: advisory, never an error
    for d in lists:
        live_c = {p["concept"] for p in d["parts"] if live(p) and p["concept"]} | {d["main_concept"]}
        for c, sc in S.vote_scores(graph, live_c).items():
            if sc is not None and sc < S.WARN_BELOW:
                print(f"warn  {d['diagram']}: {concepts[c]['label']['en']} ({c}) scores {sc} against the other labels' sections; check the link")
        if not any(is_subject(p) for p in d["parts"]):
            print(f"warn  {d['diagram']}: no subject part, so it is listed on no concept's panel")
    print(f"{len(lists)} diagrams, {len(errors)} errors, {len(gaps)} gaps")
    if errors:
        sys.exit(1)
    if cmd == "build":
        build(lists, concepts)


if __name__ == "__main__":
    main()
