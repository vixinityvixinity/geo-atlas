# Visuals: diagram audit and original diagrams

Audit pipeline (no AI except step 2; step 2 only on the owner's PC with `ANTHROPIC_API_KEY`):
1. `python 08_Tools/diagrams/shortlist.py --top 800` -> `audit/shortlist.json` (centrality, branch heads, claims, type affinity, syllabus proxy from gapfill-01).
2. `python 08_Tools/diagrams/classify.py --model claude-haiku-5-5 --cap 1.00` -> `audit/classified.jsonl` (need, visual type, what it shows, priority, difficulty). Resumable, stops at cap. Estimated cost about $0.3-0.5 for 800 concepts (rates in the script are conservative).
3. `python 08_Tools/diagrams/rank.py` -> `audit/ranked.json`, `audit/RANKED.md`.

## Diagram spec (`diagrams/specs.json`)
Each item extends the `assets.json` contract (kind, nodes, file, display, status) with `visual_type`, `title_en`, `shows`, `alt_en`, `origin: original_drawing`, `derived_from_textbook_figure: false`, `scientific_basis`, `review.{scientific,design}`. Status flow: `pilot_draft` -> `reviewed` -> `integrated`. Not yet merged into `data/assets.json`.

## Drawing rules
Original SVG only, no copied figures. viewBox-based, system font, one accent, neutral earth tones, labels as text, `<title>`/`<desc>` for accessibility, light-background friendly. Schematic, labelled "not to scale".

Pilots P001-P004 are drafts awaiting design and scientific review.

## Reusing open images (Wikimedia Commons)
`python3 08_Tools/diagrams/commons_find.py --top 30` searches Commons (serial, generic User-Agent, no AI) and keeps only PD/CC0/CC BY/CC BY-SA files with author, license, source URL and attribution in `audit/commons-candidates.json`; it resumes, retrying only concepts with no hits. `commons_preview.py` builds a credited preview page. Candidates are unreviewed; Wikimedia throttles shared IPs, so a full run is slow. Our own SVGs are for gaps only.

## Physical Geology 2e figure index
`python3 08_Tools/diagrams/pg_figures.py --pdf <Physical-Geology-2nd-Edition.pdf>` (poppler `pdftotext`, no network, no AI) writes `audit/physgeo-figures.json`: figure id, caption, image description, PDF page, licence class from the book's "Exceptions to the CC BY Licence" page, matched Core concepts. Kept = CC BY (default) or CC BY-SA only; all other exceptions dropped. Recall is partial (captions not found for some figures); the PDF itself (260 MB) is not committed. Figure images must be cropped from the PDF page later and checked by a person.
`python3 08_Tools/diagrams/pg_crop.py --pdf <book.pdf>` crops the kept diagram-like figures to `pg-figures/PG-<fig>.png` with `manifest.json` (credit, licence, caption, matched concepts). Needs poppler and Pillow; no AI.
