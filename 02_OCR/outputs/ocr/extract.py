import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from time import perf_counter
import unicodedata

import fitz
from rapidfuzz.distance import Levenshtein

ROOT = Path(__file__).resolve().parent
WORK = ROOT.parent.parent / "work"


def normalize(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", text))


def write_json(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", choices=["both", "tesseract", "paddle"], default="both")
    parser.add_argument("--all", action="store_true", help="Extract all pages after reviewing the pilot")
    parser.add_argument("--dpi", type=int, default=300)
    parser.add_argument("--page", action="append", default=[], help="Existing page ID, such as PHYS-01-p0026")
    args = parser.parse_args()
    if args.all and args.page:
        parser.error("--all and --page are mutually exclusive")
    manifest = json.loads((ROOT / "sources.json").read_text(encoding="utf-8-sig"))
    valid_ids = {f"{s['id']}-p{p:04d}" for s in manifest for p in range(1, s["pages"] + 1)}
    if set(args.page) - valid_ids:
        parser.error("Unknown page ID")
    mode = "batch" if args.all else "selection" if args.page else "pilot"
    out = ROOT / mode / f"{args.dpi}dpi"
    out.mkdir(parents=True, exist_ok=True)
    results_path = out / f"results-{args.engine}.json"
    completed = {}
    if args.all and results_path.exists():
        completed = {row["page_id"]: row for row in json.loads(results_path.read_text(encoding="utf-8"))}
    required = ["scan.png", "page.json"]
    if args.engine != "paddle":
        required.extend(["tesseract.txt", "tesseract.tsv"])
    if args.engine != "tesseract":
        required.extend(["paddle.txt", "paddle.json"])
    paddle = None
    if args.engine != "tesseract":
        os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
        os.environ.setdefault("PADDLE_PDX_CACHE_HOME", str(WORK / "paddlex-cache"))
        from paddleocr import PaddleOCR
        paddle = PaddleOCR(
            text_detection_model_name="PP-OCRv5_mobile_det",
            text_detection_model_dir=str(WORK / "models" / "PP-OCRv5_mobile_det_infer"),
            text_recognition_model_name="th_PP-OCRv5_mobile_rec",
            text_recognition_model_dir=str(WORK / "models" / "th_PP-OCRv5_mobile_rec_infer"),
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            text_det_limit_type="max",
            text_det_limit_side_len=2600,
            device="cpu",
            enable_mkldnn=False,
        )
    results = dict(completed)
    for source in sorted(manifest, key=lambda s: s["id"]):
        pages = range(1, source["pages"] + 1) if args.all or args.page else [source["pilot"]]
        path = ROOT / "sources" / source["file"]
        with path.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != source["sha256"]:
                raise ValueError(f"Source hash changed: {path.name}")
        with fitz.open(path) as document:
            if len(document) != source["pages"]:
                raise ValueError(f"Source page count changed: {path.name}")
            for number in pages:
                page_id = f"{source['id']}-p{number:04d}"
                if args.page and page_id not in args.page:
                    continue
                folder = out / page_id
                if page_id in completed and all((folder / name).is_file() for name in required):
                    continue
                folder.mkdir(exist_ok=True)
                image = folder / "scan.png"
                pix = document[number - 1].get_pixmap(dpi=args.dpi, alpha=False)
                pix.save(image)
                meta = {"page_id": page_id, "pdf": source["file"], "pdf_page": number,
                        "pdf_sha256": source["sha256"], "dpi": args.dpi,
                        "width": pix.width, "height": pix.height}
                write_json(folder / "page.json", meta)
                row = {"page_id": page_id}
                if args.engine != "paddle":
                    start = perf_counter()
                    subprocess.run([
                        str(WORK / "tesseract" / "tesseract.exe"), str(image), str(folder / "tesseract"),
                        "--tessdata-dir", str(WORK / "tessdata"), "-l", "tha+eng",
                        "--oem", "1", "--psm", "3", "-c", "tessedit_create_txt=1",
                        "-c", "tessedit_create_tsv=1",
                    ], check=True, capture_output=True)
                    row["tesseract_seconds"] = round(perf_counter() - start, 2)
                if paddle is not None:
                    start = perf_counter()
                    result = next(iter(paddle.predict(str(image))))
                    row["paddle_seconds"] = round(perf_counter() - start, 2)
                    write_json(folder / "paddle.json", result.json)
                    (folder / "paddle.txt").write_text("\n".join(result["rec_texts"]), encoding="utf-8")
                texts = {}
                for name in ("tesseract", "paddle"):
                    file = folder / f"{name}.txt"
                    if args.engine in ("both", name) and file.exists():
                        texts[name] = normalize(file.read_text(encoding="utf-8"))
                        row[f"{name}_characters"] = len(texts[name])
                if len(texts) == 2:
                    row["engine_disagreement"] = round(Levenshtein.normalized_distance(*texts.values()), 4)
                    row["review"] = "check scan" if not all(texts.values()) or row["engine_disagreement"] >= .15 else "below disagreement threshold"
                reference = folder / "reference.txt"
                if reference.exists():
                    truth = normalize(reference.read_text(encoding="utf-8"))
                    if not truth:
                        raise ValueError(f"Empty reference: {reference}")
                    for name, content in texts.items():
                        row[f"{name}_cer"] = round(Levenshtein.distance(truth, content) / len(truth), 4)
                print(json.dumps(row), flush=True)
                results[page_id] = row
                write_json(results_path, list(results.values()))


if __name__ == "__main__":
    main()






