#!/usr/bin/env python3
"""Diagram part -> concept links: validate and build. Deterministic, no model calls.

  python3 08_Tools/diagrams/links.py validate   # exit 1 on errors, prints gap report
  python3 08_Tools/diagrams/links.py build      # linked SVGs, reverse index, preview page

Part lists: 03_Atlas_Core/visuals/links/VIS-*.json (contract in links/README.md).
Source SVGs are never edited; tagged copies go to visuals/diagrams/linked/.
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VIS = ROOT / "03_Atlas_Core/visuals"
LINKS = VIS / "links"
CORE = ROOT / "03_Atlas_Core/data"
STATUSES = {"proposed", "accepted", "rejected", "gap"}
TEXT_RE = re.compile(r"<text\b([^>]*)>([^<]*)</text>")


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
        if not svg_path.is_file():
            errors.append(f"{where}: file missing {d.get('file')}")
            svg = ""
        else:
            svg = svg_path.read_text("utf-8")
        src = d.get("source", {})
        if src.get("origin") == "commons":
            for k in ("license", "author", "source_url", "attribution"):
                if not src.get(k):
                    errors.append(f"{where}: commons source missing {k}")
        elif src.get("origin") != "original_drawing":
            errors.append(f"{where}: source.origin must be original_drawing or commons")
        if d.get("main_concept") and d["main_concept"] not in concepts:
            errors.append(f"{where}: main_concept {d['main_concept']} not in Core")
        seen, present = set(), texts_in(svg)
        for p in d.get("parts", []):
            w = f"{vid}/{p.get('part')}"
            if p.get("part") in seen:
                errors.append(f"{w}: duplicate part id")
            seen.add(p.get("part"))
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
            if "svg_text" in r:
                for t in r["svg_text"]:
                    if t not in present:
                        errors.append(f"{w}: no <text> '{t}' in SVG")
            elif "norm_polygon" in r:
                poly = r["norm_polygon"]
                if len(poly) < 3 or any(not (0 <= x <= 1 and 0 <= y <= 1) for x, y in poly):
                    errors.append(f"{w}: norm_polygon needs >=3 points in 0..1")
            else:
                errors.append(f"{w}: region needs svg_text or norm_polygon")
    return errors, gaps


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


def build(lists, concepts):
    out = VIS / "diagrams/linked"
    out.mkdir(exist_ok=True)
    specs = {i["id"]: i for i in json.loads((VIS / "diagrams/specs.json").read_text("utf-8"))["items"]}
    reverse, bundle = {}, []
    for d in lists:
        svg = (ROOT / d["file"]).read_text("utf-8")
        name = Path(d["file"]).name
        (out / name).write_text(tag_svg(svg, d["parts"]), "utf-8")
        for p in d["parts"]:
            if live(p) and p["concept"]:
                reverse.setdefault(p["concept"], []).append({"diagram": d["diagram"], "part": p["part"]})
        if d.get("main_concept"):
            reverse.setdefault(d["main_concept"], []).append({"diagram": d["diagram"], "part": None})
        bundle.append({"id": d["diagram"], "title": specs[d["diagram"]]["title_en"], "svg": (out / name).read_text("utf-8"), "source": d["source"],
                       "parts": [p for p in d["parts"] if live(p)]})
    (LINKS / "reverse_index.json").write_text(json.dumps(reverse, indent=1, sort_keys=True), "utf-8")
    need = set(reverse) | {p["concept"] for b in bundle for p in b["parts"] if p["concept"]}
    cinfo = {}
    for c in need:
        rec = concepts[c]
        desc = (rec.get("description") or {}).get("en") or rec.get("summary") or ""
        cinfo[c] = {"name": rec["label"]["en"], "desc": desc}
    tpl = (Path(__file__).parent / "links_viewer.html").read_text("utf-8")
    data = json.dumps({"diagrams": bundle, "concepts": cinfo, "reverse": reverse}, ensure_ascii=False).replace("</", "<\\/")
    compact = [{"id": b["id"], "title": b["title"], "svg": b["svg"], "source": b["source"],
                "main": next(d["main_concept"] for d in lists if d["diagram"] == b["id"]),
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
    print(f"{len(lists)} diagrams, {len(errors)} errors, {len(gaps)} gaps")
    if errors:
        sys.exit(1)
    if cmd == "build":
        build(lists, concepts)


if __name__ == "__main__":
    main()
