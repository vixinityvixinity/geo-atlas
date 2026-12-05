# Phase C reader protocol (Fact Audit, issue 3)

One reading pass per page combines screening, claim extraction and concept identification.
The reader works from a packet (Paddle OCR text with line numbers and `<<flags>>` from the
deterministic screening), the Tesseract text and scan crops. Output is one JSON file per batch;
`factual-audit-claude-phaseC.py build` validates it and produces the register and ingestion inputs.

## Per page

1. **Kind**: `body`, `figures`, `exercises`, `front_matter`, `title`, `bibliography`, `blank` or `other`.
   Title, TOC, bibliography and blank pages: record kind, no claims.
2. **Screen + extract**: list the page's key checkable claims in `extracted` (numbers, dates, rankings,
   definitions, causal statements, named-place facts, figure/table captions and text inside figures).
   Each: `ocr_line`, `thai` (short OCR passage), `gloss` (English), `concept_id` (existing Core G-ID or null).
   These are **screened only** and are never marked verified.
3. **Flag**: a claim is flagged when it is plausibly incorrect, outdated (a superseded value presented as
   current; a correctly dated statistic is not outdated), ambiguous/oversimplified in a way that misleads,
   or when the figure caption contradicts the figure. Do not flag typos, style, or bibliography quality.
4. **Research only flagged, unique claims.** First check `prior-findings.tsv` (2026-12-02 register) and
   claims already researched earlier in the batch; reuse their evidence and set `reused_from`.
   Otherwise use credible sources (agencies, UN/IPCC/USGS/NOAA/NASA, peer-reviewed literature,
   standard references). Each evidence item: `title`, `url`, `locator`, `support`.
5. **Scan-check** the passage of every register claim on the scan (crop tool) and copy `original_thai`
   exactly as printed (keep printed misspellings; note OCR errors in `ocr_note`). For a table row or
   figure label, join the printed cells with single spaces; never add characters that are not printed
   (no `|` separators).
6. **Register row** for each flagged claim (after research; verdict may turn out `supported`):
   `claim_id` (`<PAGEID>-c01`, `-c02`, ...), `locator`, `printed_page`, `original_thai`, `english_gloss`,
   `subject` (discipline label), `verdict` (`supported`, `correct`, `qualify`, `update`,
   `correct_and_update`, `unresolved`), `issue_types`, `finding`, `suggested_thai`, `uncertainty`,
   `evidence`, `reference_date`, `qualification`, `concept_id` (existing G-ID or null: null is quarantined
   for ChatGPT Ingestion), `concept_rationale`, `ocr_note`, `scan_checked: true`.

## Reader rules (from review of batches C01-C04)

- Every register claim except `unresolved` needs at least one evidence URL that you opened or saw in a
  search result in this session; never cite a URL from memory. A text-vs-figure contradiction cites the
  figure's original data source.
- Do not assert country-level values read from a small map unless the crop shows that country clearly.
- Compare like with like (infant vs under-5 mortality; the data year the book used vs today's series).
- `original_thai` starts and ends at printed sentence or clause boundaries.
- When unsure after 1-2 searches, use `unresolved`; it is quarantined, which is cheaper than a wrong correction.
- Evidence seen only in a search-result snippet, or a source that would not open, supports nothing but `unresolved`.
- Do not write helper scripts into the workspace; scratch scripts go under the scratch folder.

## Output shape

```json
{"batch": "C01", "reader": "...", "pages": [
  {"page_id": "HUM-01-p0024", "page_kind": "body", "screen": "flagged|no_issue",
   "note": "optional", "extracted": [{"ocr_line": 3, "thai": "...", "gloss": "...", "concept_id": "G000039"}],
   "register": [{"claim_id": "HUM-01-p0024-c01", "...": "..."}]}]}
```

Crop tool (Pillow interpreter):
`python 08_Tools/factual-audit-claude-crop.py PAGE_ID OUT.png --find "<first words of the OCR line>" --context 1`
or `--box X0 Y0 X1 Y1` (300 dpi pixel coordinates, page about 2480x3508).
