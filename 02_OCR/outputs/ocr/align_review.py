from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import re
import unicodedata

from rapidfuzz.distance import Levenshtein

ROOT = Path(__file__).resolve().parent
RUN = ROOT / "batch" / "300dpi"
REVIEW = ROOT / "review"

BLANKS = {
    "HUM-01-p0002", "HUM-02-p0082", "HUM-03-p0054", "PHYS-01-p0002",
    "TECH-01-p0047", "TECH-02-p0013", "TECH-02-p0051", "TECH-02-p0087",
}
CAPTION = re.compile(r"(?:ภาพที่|รูปที่|ตารางที่|แผนที่ที่|figure|table)\s*\d", re.IGNORECASE)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


@dataclass(frozen=True)
class Line:
    box: tuple[int, int, int, int]
    text: str


def compact(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text)
                   if not c.isspace() and unicodedata.category(c) != "Cf")


def union(boxes):
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def tesseract_lines(folder):
    groups = defaultdict(list)
    with (folder / "tesseract.tsv").open(encoding="utf-8", newline="") as handle:
        for word in csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
            if word["level"] != "5" or not (word["text"] or "").strip():
                continue
            x, y, w, h = (int(word[key]) for key in ("left", "top", "width", "height"))
            key = tuple(word[key] for key in ("block_num", "par_num", "line_num"))
            groups[key].append(Line((x, y, x + w, y + h), word["text"].strip()))
    lines = []
    for words in groups.values():
        # Tesseract can put distinct columns or labels on the same TSV line.
        if [w.box[0] for w in words] != sorted(w.box[0] for w in words):
            lines.append(Line(union([w.box for w in words]), " ".join(w.text for w in words)))
            continue
        height = sorted(w.box[3] - w.box[1] for w in words)[len(words) // 2]
        segment = []
        for word in words:
            if segment and word.box[0] - segment[-1].box[2] > max(78, 2.8 * height):
                lines.append(Line(union([w.box for w in segment]), " ".join(w.text for w in segment)))
                segment = []
            segment.append(word)
        lines.append(Line(union([w.box for w in segment]), " ".join(w.text for w in segment)))
    return lines


def paddle_lines(folder):
    result = json.loads((folder / "paddle.json").read_text(encoding="utf-8"))["res"]
    return [Line(tuple(box), text) for box, text in zip(result["rec_boxes"], result["rec_texts"], strict=True)
            if text.strip()]


def adjacent(a, b):
    ax, ay, ar, ab = a.box
    bx, by, br, bb = b.box
    aw, bw, ah, bh = ar - ax, br - bx, ab - ay, bb - by
    if min(aw, bw, ah, bh) <= 0 or max(ah, bh) > 2.5 * min(ah, bh):
        return False
    horizontal = min(ar, br) - max(ax, bx)
    vertical = min(ab, bb) - max(ay, by)
    return (
        horizontal >= 0.26 * min(aw, bw)
        and vertical >= 0.48 * min(ah, bh)
        and abs(ay + ab - by - bb) <= 0.88 * max(ah, bh)
    )


def aligned(paddle, tess):
    lines = paddle + tess
    parent = list(range(len(lines)))

    def root(index):
        while index != parent[index]:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for i, left in enumerate(paddle):
        for j, right in enumerate(tess, start=len(paddle)):
            if adjacent(left, right):
                parent[root(j)] = root(i)
    groups = defaultdict(lambda: ([], []))
    for i, line in enumerate(lines):
        groups[root(i)][int(i >= len(paddle))].append(line)
    return groups.values()


def reading_order(lines):
    if not lines:
        return []
    heights = sorted(line.box[3] - line.box[1] for line in lines)
    tolerance = max(8, heights[len(heights) // 2] * .55)
    rows = []
    for line in sorted(lines, key=lambda line: (line.box[1] + line.box[3]) / 2):
        center = (line.box[1] + line.box[3]) / 2
        if not rows or center - rows[-1][0] > tolerance:
            rows.append((center, []))
        rows[-1][1].append(line)
    return [line for _, row in rows for line in sorted(row, key=lambda line: line.box[0])]


def numbers(text):
    return Counter("".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in token)
                   for token in NUMBER.findall(unicodedata.normalize("NFKC", text)))


def finding(paddle, tess):
    texts = ["\n".join(line.text for line in reading_order(lines)) for lines in (paddle, tess)]
    left, right = map(compact, texts)
    if left == right:
        return None
    length = max(len(left), len(right))
    useful = max(sum(c.isalnum() for c in left), sum(c.isalnum() for c in right))
    score = Levenshtein.normalized_distance(left, right)
    caption = any(CAPTION.search(text) for text in texts)
    numeric = numbers(texts[0]) != numbers(texts[1]) and useful >= 4
    max_lines = max(len(paddle), len(tess))
    if not paddle or not tess:
        kind = "PaddleOCR only" if paddle else "Tesseract only"
        tier = "Priority" if useful >= 16 or caption else "Review" if useful >= 4 else "Minor"
    elif max_lines > 3:
        kind, tier = "Complex alignment", "Review"
    elif numeric:
        kind, tier = "Number differs", "Priority" if useful >= 8 else "Review"
    elif caption:
        kind, tier = "Caption differs", "Priority" if score >= .20 else "Review"
    else:
        kind = "Text differs"
        tier = "Priority" if useful >= 18 and score >= .50 else "Review" if useful >= 5 and score >= .23 else "Minor"
    return {
        "box": union([line.box for line in paddle + tess]), "paddle": texts[0], "tesseract": texts[1],
        "kind": kind, "tier": tier, "difference": round(score, 3),
    }


def build():
    rows = json.loads((RUN / "results-both.json").read_text(encoding="utf-8"))
    if len({row["page_id"] for row in rows}) != 826:
        raise ValueError("Expected all 826 distinct OCR pages")
    pages = []
    for row in rows:
        page_id = row["page_id"]
        folder = RUN / page_id
        meta = json.loads((folder / "page.json").read_text(encoding="utf-8"))
        regions = []
        exact = 0
        if page_id not in BLANKS:
            for left, right in aligned(paddle_lines(folder), tesseract_lines(folder)):
                item = finding(left, right)
                if item is None:
                    exact += 1
                else:
                    regions.append(item)
        regions.sort(key=lambda item: (item["box"][1], item["box"][0]))
        for index, region in enumerate(regions, start=1):
            region["id"] = f"{page_id}-r{index:03d}"
        pages.append({"id": page_id, "pdf": meta["pdf"], "pdf_page": meta["pdf_page"],
                      "width": meta["width"], "height": meta["height"], "blank": page_id in BLANKS,
                      "old_score": row["engine_disagreement"], "exact_regions": exact, "regions": regions})
    for page in pages:
        if page["blank"] or page["old_score"] < .50:
            continue
        candidates = [region for region in page["regions"] if region["tier"] != "Minor"]
        for region in sorted(candidates, key=first_pass_rank, reverse=True)[:2]:
            region["first_pass"] = True
    return pages

def first_pass_rank(region):
    left, right = region["paddle"], region["tesseract"]
    caption = bool(CAPTION.search(left) or CAPTION.search(right))
    numeric_difference = bool(numbers(left).keys() ^ numbers(right).keys()) if left and right else False
    signal = (
        any(c.isalpha() for c in left + right),
        region["tier"] == "Priority",
        caption,
        numeric_difference,
        region["kind"] != "Complex alignment",
    )
    affected = region["difference"] * min(120, max(len(compact(left)), len(compact(right))))
    return (*signal, affected)


def main():
    pages = build()
    REVIEW.mkdir(exist_ok=True)
    counts = Counter(region["tier"] for page in pages for region in page["regions"])
    summary = {
        "pages": len(pages), "blank": sum(page["blank"] for page in pages),
        "exact_regions": sum(page["exact_regions"] for page in pages),
        "regions": dict(counts),
        "first_pass_pages": sum(any(r.get("first_pass") for r in p["regions"]) for p in pages),
        "first_pass_regions": sum(bool(r.get("first_pass")) for p in pages for r in p["regions"]),
        "pages_by_tier": {tier: sum(any(region["tier"] == tier for region in page["regions"])
                                  for page in pages) for tier in counts},
    }
    checks = json.loads((REVIEW / "scan-checks.json").read_text(encoding="utf-8-sig"))
    decisions_path = REVIEW / "priority-decisions.json"
    decisions = json.loads(decisions_path.read_text(encoding="utf-8-sig")) if decisions_path.exists() else {}
    first_pass_ids = {region["id"] for page in pages for region in page["regions"] if region.get("first_pass")}
    if decisions.keys() - first_pass_ids:
        raise ValueError("A priority decision refers to a region outside the first pass")
    summary["reviewed_regions"] = len(decisions)
    payload = {"summary": summary, "pages": pages, "checks": checks, "decisions": decisions}
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    (REVIEW / "regions.json").write_text(encoded, encoding="utf-8")
    template = (ROOT / "review-template.html").read_text(encoding="utf-8-sig")
    (REVIEW / "index.html").write_text(template.replace("<!--REVIEW_DATA-->", encoded.replace("<", "\\u003c")),
                                       encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()




