#!/usr/bin/env python3
"""Screen-sized copies of oversized raster diagrams.

A 5370 x 3642 image is a small file but 78 MB once decoded, and an iPad that draws a few such copies freezes and
reloads the page. The atlas shows a smaller copy from 03_Atlas_Core/visuals/display/; the source image is never
changed. Overlay coordinates are in the source's viewBox units, so the copy just stretches into the same box.

  python 08_Tools/diagrams/display_copies.py          (re)make the copies; needs Pillow
  build_regions.py stops if an oversized image has no current copy (no Pillow needed there)
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DISPLAY = ROOT / "03_Atlas_Core/visuals/display"
DIAGRAMS = ROOT / "03_Atlas_Core/visuals/links/diagrams.json"
MAX_SIDE = 2048


def copy_path(image):
    """Named after the source bytes, so a changed source can never show a stale copy."""
    source = ROOT / image
    return DISPLAY / (hashlib.sha1(source.read_bytes()).hexdigest()[:16] + source.suffix.lower())


def size(path):
    from links import image_size
    return image_size(path)


def shown(image):
    """The file the atlas should show for this source image."""
    source = ROOT / image
    if source.suffix.lower() == ".svg" or max(size(source)) <= MAX_SIDE:
        return source
    copy = copy_path(image)
    if not copy.is_file():
        raise SystemExit(f"{image} is too large to show on a tablet: run python 08_Tools/diagrams/display_copies.py")
    return copy


def main():
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    DISPLAY.mkdir(parents=True, exist_ok=True)
    wanted = set()
    for d in json.loads(DIAGRAMS.read_text(encoding="utf-8"))["diagrams"]:
        image = d.get("image")
        if not image or image.lower().endswith(".svg") or max(size(ROOT / image)) <= MAX_SIDE:
            continue
        out = copy_path(image)
        wanted.add(out)
        if out.is_file():
            continue
        with Image.open(ROOT / image) as picture:
            picture.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
            picture.save(out, **({"quality": 90} if out.suffix in (".jpg", ".jpeg") else {"optimize": True}))
        print(f"{image} -> {out.relative_to(ROOT).as_posix()} {picture.size[0]}x{picture.size[1]}")
    for old in set(DISPLAY.iterdir()) - wanted:
        old.unlink()


if __name__ == "__main__":
    main()
