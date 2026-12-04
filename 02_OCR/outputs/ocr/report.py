import json
from pathlib import Path
from statistics import median
import unicodedata

ROOT = Path(__file__).resolve().parent
PILOT = ROOT / "pilot"
RUN = PILOT / "300dpi"
PRINTED_PAGES = {
    "HUM-01-p0045": 27, "HUM-02-p0053": 125, "HUM-03-p0040": 218, "HUM-04-p0037": 295,
    "PHYS-01-p0026": 10, "PHYS-02-p0049": 85, "PHYS-03-p0058": 192, "TECH-01-p0052": 40,
}


def normalize(text):
    return "".join(unicodedata.normalize("NFC", text).split()).casefold()


def main():
    checks = json.loads((PILOT / "spot-checks.json").read_text(encoding="utf-8-sig"))
    results = json.loads((RUN / "results-both.json").read_text(encoding="utf-8"))
    expected = {page for page, _, _ in checks}
    if {row["page_id"] for row in results} != expected:
        raise ValueError("Run the complete two-engine 300 dpi pilot before generating the report.")
    text = ["# TGeo OCR pilot", "",
            "Nine midpoint pages, one per PDF, rendered at 300 dpi. The sample covers Thai prose with embedded English, headings, lists, maps, captions, a two-column figure layout, and a flowchart.",
            "", "[Pilot contact sheet](pilot-contact-sheet.png) · [Raw page metrics](pilot/300dpi/results-both.json)",
            "", "| Page ID | Printed page | Paddle time (s) | Tesseract time (s) | Text disagreement |",
            "|---|---:|---:|---:|---:|"]
    for row in results:
        printed = PRINTED_PAGES.get(row["page_id"], "—")
        text.append(f"| {row['page_id']} | {printed} | {row['paddle_seconds']:.2f} | "
                    f"{row['tesseract_seconds']:.2f} | {row['engine_disagreement']:.1%} |")
    text += [
        "",
        f"Median time per page was {median(r['paddle_seconds'] for r in results):.1f} seconds for PaddleOCR "
        f"and {median(r['tesseract_seconds'] for r in results):.1f} seconds for Tesseract. "
        "Times cover per-page OCR and exclude rendering and model initialization. "
        "Disagreement is normalized edit distance between the engine outputs. Read it as a review cue. "
        "Character error rate requires full reference transcriptions.",
        "", "## Scan spot checks", "",
        "Selected strings were read on the scans and searched in each full-page OCR output after Unicode normalization, "
        "case folding and whitespace removal. A match somewhere on the page counts. "
        "These selected strings measure local text recovery. The visual audit still needs to capture reading order, "
        "map and flowchart relationships, and labels missed by both engines.",
        "", "| Page ID | Content | Scan text | PaddleOCR | Tesseract |",
        "|---|---|---|---|---|",
    ]
    hits = dict.fromkeys(("paddle", "tesseract"), 0)
    for page, kind, reference in checks:
        checks_for_page = []
        for engine in hits:
            output = (RUN / page / f"{engine}.txt").read_text(encoding="utf-8")
            match = normalize(reference) in normalize(output)
            hits[engine] += match
            checks_for_page.append("Found" if match else "Missed")
        text.append(f"| {page} | {kind} | {reference} | {' | '.join(checks_for_page)} |")
    text += ["", f"PaddleOCR matched **{hits['paddle']}/{len(checks)}** strings. "
             f"Tesseract matched **{hits['tesseract']}/{len(checks)}**.", ""]
    (ROOT / "benchmark.md").write_text("\n".join(text), encoding="utf-8")


if __name__ == "__main__":
    main()

