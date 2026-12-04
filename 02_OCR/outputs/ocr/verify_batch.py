import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUN = ROOT / "batch" / "300dpi"
REQUIRED = ("scan.png", "page.json", "tesseract.txt", "tesseract.tsv", "paddle.txt", "paddle.json")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--progress", action="store_true", help="Verify pages already checkpointed")
    args = parser.parse_args()
    manifest = json.loads((ROOT / "sources.json").read_text(encoding="utf-8-sig"))
    expected = {
        f"{source['id']}-p{number:04d}": (source, number)
        for source in manifest
        for number in range(1, source["pages"] + 1)
    }
    rows = json.loads((RUN / "results-both.json").read_text(encoding="utf-8"))
    ids = {row["page_id"] for row in rows}
    if len(ids) != len(rows) or ids - expected.keys() or (not args.progress and ids != expected.keys()):
        raise ValueError(f"Batch incomplete or inconsistent ({len(ids)} of {len(expected)} page IDs)")
    review = []
    for row in rows:
        page_id = row["page_id"]
        source, number = expected[page_id]
        folder = RUN / page_id
        if any(not (folder / name).is_file() for name in REQUIRED):
            raise ValueError(f"Missing output for {page_id}")
        meta = json.loads((folder / "page.json").read_text(encoding="utf-8"))
        if (meta["page_id"], meta["pdf"], meta["pdf_page"], meta["pdf_sha256"], meta["dpi"]) != (
            page_id, source["file"], number, source["sha256"], 300
        ):
            raise ValueError(f"Invalid source metadata for {page_id}")
        if not (folder / "scan.png").stat().st_size:
            raise ValueError(f"Empty scan for {page_id}")
        paddle = json.loads((folder / "paddle.json").read_text(encoding="utf-8"))["res"]
        if "\n".join(paddle["rec_texts"]) != (folder / "paddle.txt").read_text(encoding="utf-8"):
            raise ValueError(f"Inconsistent PaddleOCR text for {page_id}")
        with (folder / "tesseract.tsv").open(encoding="utf-8", newline="") as handle:
            if "text" not in (csv.DictReader(handle, delimiter="\t").fieldnames or ()):
                raise ValueError(f"Invalid Tesseract coordinates for {page_id}")
        if row["review"] == "check scan":
            review.append({"page_id": page_id, "pdf": source["file"], "pdf_page": number,
                           "engine_disagreement": row["engine_disagreement"],
                           "scan": f"{page_id}/scan.png"})
    if args.progress:
        print(f"Verified {len(rows)} of {len(expected)} pages. {len(review)} flagged so far.")
        return
    temp = RUN / "review-queue.tmp"
    with temp.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["page_id", "pdf", "pdf_page", "engine_disagreement", "scan"])
        writer.writeheader()
        writer.writerows(sorted(review, key=lambda row: row["engine_disagreement"], reverse=True))
    temp.replace(RUN / "review-queue.csv")
    print(f"Verified {len(rows)} pages. {len(review)} pages flagged for visual review.")


if __name__ == "__main__":
    main()

