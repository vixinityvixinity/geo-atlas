# Local quote check (Ollama)

Moves the mechanical part of the reader pass, "is this stored quote really on its scan page?", from Claude to a local model on the owner's PC. Zero Claude tokens per check.

Scope is transcription matching only. The local model never gives scientific, gloss, relationship or ontology verdicts. Its `supported` means "the quote text and all its numbers appear on that page", nothing more.

## Setup (PC, done 2026-12-10)

- Ollama 0.40.21 (`winget install Ollama.Ollama`), server on `127.0.0.1:11434`.
- Model `scb10x/typhoon-ocr1.5-3b` (Thai/English OCR, 3.2 GB, runs 100% on the RTX 3060).
- Python: `02_OCR/work/venv/Scripts/python.exe` (needs PyMuPDF; standard library otherwise).
- Textbook PDFs from `01_Textbooks/OCR source set` (local only). Page id `HUM-02-p0011` = volume HUM-02, pdf page 11.

## How it works

1. Render the pdf page at 150 dpi and OCR it with the local model; the text is cached in `cache/` (git-ignored, it is textbook text).
2. Normalize (NFC, Thai digits, drop spaces/punctuation) and align the quote against every window of the page text (difflib ratio).
3. If the full-page reading scores below 0.85, OCR the page again in two overlapping halves and keep the better score. Figure-heavy pages make the model describe maps at length and drop body text; halves fix most of these.
4. Every number in the quote must appear in the page text.

Verdict: `supported` (score >= 0.85 and no missing number), `unsupported` (score < 0.60), else `unclear`. Only `supported` may skip Claude; `unclear` and `unsupported` go to the normal Claude reader pass.

```
python quote_check.py check --page HUM-02-p0011 --quote "..."
python quote_check.py batch --in claims.json --out results.json   # [{"id","page" or "item_id","quote"}]
python benchmark.py --transcripts <controller-runs/ingestion-claims-X/transcripts.json> --n 20 --out report.json
```

## Benchmark (2026-12-10)

Ground truth: Claude's scan transcripts (each read from the scan in the reader pass). From each sampled transcript: the transcript against its own page (should be supported), against a different sampled page (should not), and with one number changed (should not).

| Set | Positives supported | Wrong page caught | Changed number caught | Agreement |
|---|---|---|---|---|
| Economic, 20 transcripts, 13 pages (full page only, first try) | 15/20 | 20/20 | 16/16 | 91.1% |
| Economic, same sample, with halves pass | 19/20 | 20/20 | 16/16 | 98.2% |
| Other scope, 18 transcripts, 12 pages, held out (not used for tuning) | 15/18 | 18/18 | 12/12 | 93.8% |

Across both sets with the final settings: 34 of 38 genuine quotes confirmed (89%), and 0 of 66 wrong quotes passed as supported. The misses were all on figure-heavy pages and came out `unclear` or `unsupported`, so they fall back to Claude rather than being wrongly accepted. Changed numbers mostly come out `unclear` (text still matches, number missing), which also routes them to Claude. Run time: about 4 minutes per 20 checks on 12-13 pages, local GPU only.

Reports: `benchmark-economic.json`, `benchmark-economic-v1-fullpage.json`, `benchmark-other-heldout.json` (ids, verdicts and scores only; no source text).

The economic sample was used to add the halves pass, so its 98% is optimistic; the held-out 94% is the better estimate.

## Noise filter and heat limit (2026-12-10)

Stored merged-OCR quotes carry margin marks and stray digits ('9', '๑7', lone letters) that are not printed, which made genuine quotes `unclear`. `clean_quote` drops them before matching: lines made only of short tokens or mostly non-letters (digits do not count, so table rows stay), a line's last token of at most 2 characters, and lone letters. Digits inside a line are kept, so a changed number is still caught. On the tourism, culture and agriculture queues it raised supported from 143 to 171 of 215 with no new OCR; on the cached benchmark all 38 wrong-page quotes stay rejected and 26 of 27 changed numbers are caught (the miss drops no tokens: the bumped number appears elsewhere on the page).

`cool_batch.py LOG IN OUT [IN OUT ...]` runs batches with a heat limit: every model call waits until the GPU is at or below 65 C (a page read heats it 10-15 C; without this a batch peaked at 80 C), and results are written after every quote so a stop loses nothing.

## Limits

- It checks that the wording exists on the page. It does not decide whether the quote supports a gloss, whether a transcript is `partial`, or whether a number is contradicted elsewhere on the page; those stay with the Claude reader and secondary review.
- A stored quote with OCR damage scores lower and comes out `unclear`, so it goes to Claude as before.
- The cache key is the page and model, not the OCR options; delete `cache/` after changing the prompt or options.
