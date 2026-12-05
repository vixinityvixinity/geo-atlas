"""Crop scan regions for visual checking (read-only on the workspace).

Usage: factual-audit-claude-crop.py PAGE_ID OUT_PNG (--find TEXT | --lines A B | --box X0 Y0 X1 Y1) [--scale S]
--find locates the Paddle OCR line containing TEXT (whitespace-insensitive) and crops it with one line of context.
--lines crops Paddle lines A..B (0-based, inclusive) of paddle.json.
Requires Pillow (run with an interpreter that has it). Writes only OUT_PNG.
"""
import argparse, json, re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / "02_OCR" / "outputs" / "ocr" / "batch" / "300dpi"


def paddle_lines(page):
    res = json.loads((BATCH / page / "paddle.json").read_text("utf-8"))["res"]
    polys = res.get("rec_polys") or res["dt_polys"]
    out = []
    for text, poly in zip(res["rec_texts"], polys):
        xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
        out.append((text, [min(xs), min(ys), max(xs), max(ys)]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page"); ap.add_argument("out")
    ap.add_argument("--find"); ap.add_argument("--lines", nargs=2, type=int)
    ap.add_argument("--box", nargs=4, type=int); ap.add_argument("--scale", type=float, default=0.6)
    ap.add_argument("--context", type=int, default=1)
    a = ap.parse_args()
    img = Image.open(BATCH / a.page / "scan.png")
    if a.box:
        box = a.box
    else:
        lines = paddle_lines(a.page)
        if a.find:
            key = re.sub(r"\s+", "", a.find)
            idx = [i for i, (t, _) in enumerate(lines) if key[:12] in re.sub(r"\s+", "", t)]
            if not idx:
                raise SystemExit("text not found in paddle lines")
            lo, hi = max(0, idx[0] - a.context), min(len(lines) - 1, idx[0] + a.context + 1)
        else:
            lo, hi = a.lines
        boxes = [lines[i][1] for i in range(lo, hi + 1) if lines[i][1]]
        box = [min(b[0] for b in boxes) - 20, min(b[1] for b in boxes) - 15,
               max(b[2] for b in boxes) + 20, max(b[3] for b in boxes) + 15]
        box = [0 if box[0] < 200 else box[0], box[1], img.width if box[2] > img.width - 200 else box[2], box[3]]
    crop = img.crop(tuple(int(v) for v in box))
    if a.scale != 1:
        crop = crop.resize((int(crop.width * a.scale), int(crop.height * a.scale)), Image.LANCZOS)
    crop.save(a.out)
    print(json.dumps({"box": [int(v) for v in box], "size": crop.size}))


if __name__ == "__main__":
    main()
