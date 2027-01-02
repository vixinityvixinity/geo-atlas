#!/usr/bin/env python3
"""Find diagrams that show the same figure twice. Deterministic, no model calls.

  python3 08_Tools/diagrams/duplicates.py    # exit 1 while an unresolved pair exists (needs Pillow)

A pair is reported for: identical bytes; raster images with near-identical luminance (colour and grayscale or
re-saved versions); SVGs sharing most of their path shapes (translated or recoloured versions); or a title or file
name that differs only by a colour or language suffix. Also run by `links.py validate`.

Resolve a pair in its link file (links/VIS-*.json), never by deleting the diagram:
  "retired": {"duplicate_of": "VIS-A042" or a list, "reason": "..."}   not shown on the site; the ID and file stay
  "distinct_from": {"VIS-A049": "why these are two figures"}  keep both
"""
import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VIS = ROOT / "03_Atlas_Core/visuals"

IMAGE_MATCH = 0.80   # luminance correlation; 2026-12-27: the soil colour/grayscale pair scores 0.84, the nearest other pair of similar shape 0.62
ASPECT_SLACK = 0.10
SHAPE_MATCH = 0.60   # share of the smaller SVG's long path shapes found in the other
MIN_SHAPES = 5
VARIANT = re.compile(r"[\s_-]+(colou?r(ed)?|gr[ae]yscale|bw|monochrome)$|[_-](en|th|gu|de|fr|es|it|ja|zh|ru|pt|ar|hi)$")


def name_key(text):
    s = text.strip().lower()
    while True:
        cut = VARIANT.sub("", s)
        if cut == s:
            return re.sub(r"[^a-z0-9]+", " ", s).strip()
        s = cut


def luminance(path):
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGBA")
        flat = Image.new("RGBA", im.size, "white")
        flat.alpha_composite(im)
        pixels = flat.convert("L").resize((64, 64), Image.LANCZOS).tobytes()
        aspect = im.width / im.height
    mean = sum(pixels) / len(pixels)
    v = [p - mean for p in pixels]
    norm = sum(x * x for x in v) ** 0.5 or 1.0
    return [x / norm for x in v], aspect


def shapes(path):
    return set(re.findall(r'\sd="([^"]{20,})"', path.read_text("utf-8", "replace")))


def features(d, title, images=True):
    path = ROOT / d["file"]
    f = {"id": d["diagram"], "sha1": hashlib.sha1(path.read_bytes()).hexdigest(),
         "names": {name_key(title), name_key(path.stem)} - {""}}
    if path.suffix.lower() == ".svg":
        f["shapes"] = shapes(path)
    elif images:
        f["pixels"] = luminance(path)
    return f


def why_same(a, b):
    """The reason two diagrams look like one figure, or None."""
    if a["sha1"] == b["sha1"]:
        return "identical file"
    if a["names"] & b["names"]:
        return "same title or file name apart from a colour or language suffix"
    if "pixels" in a and "pixels" in b:
        (va, ra), (vb, rb) = a["pixels"], b["pixels"]
        score = sum(x * y for x, y in zip(va, vb))
        if abs(ra / rb - 1) <= ASPECT_SLACK and score >= IMAGE_MATCH:
            return f"near-identical image ({score:.2f})"
    sa, sb = a.get("shapes", set()), b.get("shapes", set())
    if min(len(sa), len(sb)) >= MIN_SHAPES:
        share = len(sa & sb) / min(len(sa), len(sb))
        if share >= SHAPE_MATCH:
            return f"same SVG shapes ({share:.0%})"
    return None


def retired(d):
    return bool(d.get("retired"))


def subjects(d):
    return {p["concept"] for p in d.get("parts", []) if p.get("status") == "accepted" and p.get("role") == "subject" and p.get("concept")}


def check(lists, titles):
    """(errors, warnings) for the retire marks and for every unresolved look-alike pair among shown diagrams."""
    errors, warnings = [], []
    by_id = {d["diagram"]: d for d in lists}
    for d in lists:
        mark = d.get("retired")
        if mark:
            names = mark.get("duplicate_of")
            names = names if isinstance(names, list) else [names]  # a figure may be replaced by several
            keeps = [by_id.get(n) for n in names]
            if not keeps or any(k is None or k is d or retired(k) for k in keeps):
                errors.append(f"{d['diagram']}: retired.duplicate_of must name another diagram that is still shown")
            else:
                lost = subjects(d) - set().union(*map(subjects, keeps))
                if lost:  # nothing the retired copy was listed under may lose its figure
                    errors.append(f"{d['diagram']}: {', '.join(names)} is missing subject links {sorted(lost)}; carry them over")
        for other in d.get("distinct_from", {}):
            if other not in by_id:
                errors.append(f"{d['diagram']}: distinct_from names unknown diagram {other}")
    try:
        import PIL  # noqa: F401
        images = True
    except ImportError:
        images = False
        warnings.append("Pillow is not installed: raster look-alikes were not compared")
    shown = [d for d in lists if not retired(d) and (ROOT / d.get("file", "")).is_file()]
    feats = {d["diagram"]: features(d, titles.get(d["diagram"], ""), images) for d in shown}
    for a, b in itertools.combinations(shown, 2):
        x, y = a["diagram"], b["diagram"]
        if y in a.get("distinct_from", {}) or x in b.get("distinct_from", {}):
            continue
        reason = why_same(feats[x], feats[y])
        if reason:
            errors.append(f"{x} and {y} look like the same figure: {reason}; mark one 'retired' or add 'distinct_from'")
    return errors, warnings


def load():
    lists = [json.loads(p.read_text("utf-8")) for p in sorted((VIS / "links").glob("VIS-*.json"))]
    titles = {i["id"]: i.get("title_en", "") for i in json.loads((VIS / "diagrams/specs.json").read_text("utf-8"))["items"]}
    return lists, titles


def main():
    try:
        import PIL  # noqa: F401
    except ImportError:
        sys.exit("duplicates.py needs Pillow: pip install pillow")
    lists, titles = load()
    errors, _ = check(lists, titles)
    for e in errors:
        print("ERROR", e)
    print(f"{len(lists)} diagrams, {sum(map(retired, lists))} retired, {len(errors)} unresolved")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
