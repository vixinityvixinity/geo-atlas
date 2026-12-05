# Phase 2 extraction pilot (2026-12-05), for ChatGPT review

Status: pilot only. Nothing is integrated. Core, website, renderer, GeoLab and the audit pointer are untouched by the extraction. Full-corpus processing waits for approval.

## Result

| Measure | Value |
|---|---|
| Pages | 30: 27 newly read, 3 reused from earlier chapter inventories (Physical 10, Human 9, Technique 11) |
| Items | 332: 305 new, 27 reused unchanged |
| Relationships | 124 (82 stated by the source, 42 marked `inferred`) |
| Proposed concepts | 129, no permanent IDs |
| Items mapped to existing Core concepts / to proposals / index only (new items) | 18 / 274 / 13 |
| Formulas / visuals (new items) | 2 / 24 (illustration 12, diagram 7, map 3, table 2) |
| Fact Audit claims on pilot pages | 19: 15 admitted corrections, 2 supported, 2 unresolved. All 19 are linked to items |
| Quarantined items | 3 (from the 2 unresolved claims) |
| Mean line coverage, new pages | 95.9% of OCR characters cited by some item (lowest PHYS-02-p0010, 78.8%) |
| Validator | PASS, 0 errors, 4 warnings |
| `atlas_ingest.py --dry-run --inventory` | accepts all 332 items and queues each as `inventory_review_required` |

Full counts are in `pilot-report.json`. Line coverage measures citation, not correctness or completeness.

## Files

`pilot-inventory.json`, `pilot-relationships.json`, `pilot-proposed-concepts.json`, `pilot-page-coverage.json`, `pilot-report.json`, `selection.json`, `corpus-page-ledger.json` (all 826 pages: 85 already inventoried, 120 non-content, 621 pending, which includes these 27 until the pilot is approved), `id-ledger.json` (issued inventory IDs) and `reader/*.json` (raw reading output).

## How it works (what costs AI and what does not)

Scripts select pages, build reader packets, copy source wording from cited OCR line numbers, issue stable IDs, attach Fact Audit records and corrections, merge proposals, measure coverage, validate and report. Only the reading pass uses a model.

```powershell
$py = '02_OCR/work/python/python.exe'
& $py -B -X utf8 08_Tools/extraction/extract.py ledger
& 02_OCR/work/venv/Scripts/python.exe -B -X utf8 08_Tools/extraction/extract.py packet
& $py -B -X utf8 08_Tools/extraction/extract.py build
& $py -B -X utf8 08_Tools/extraction/extract.py validate
cd 08_Tools/extraction; & ../../$py -B -X utf8 -m unittest test_extract
```

## Processing cost

| Step | Model use |
|---|---|
| Reading, 3 Sonnet readers, 27 pages | 427,131 subagent tokens (Physical 143,851; Human 141,515; Technique 141,765), 55 tool calls, about 3.6 minutes wall time in parallel |
| Per newly read page | about 15,800 tokens |
| Screening, selection, audit linking, validation | no model calls (Haiku was not needed) |
| Tool building, QA and reporting in the coordinating session | not metered, so excluded |

At the pilot rate the 594 other pending pages would take about 9.4 million reader tokens. This is a straight extrapolation from deliberately dense pages, not a measured figure.

## Quality checks

- The validator caught 2 reader mistakes (a line range past the end of a page and an item type outside the list). Both were fixed by editing that one field in `reader/*.json`.
- Spot checks against 3 page scans: both formulas on TECH-01-p0089 match the print, and the recovered lines checked on PHYS-02-p0010 and TECH-01-p0085 match the print. This is not a full scan verification. No item is marked scan-verified or scientifically verified by this pilot.
- Source wording status (new items): 140 where both OCR engines agree, 20 unverified OCR, 141 reader corrections supported by OCR (the original Paddle text is kept in `provenance.ocr_text`), 4 reader corrections with weak OCR support (2 of them below the warning threshold: PHYS-03-p0001-i002, PHYS-03-p0083-i001).

## Finding that should change the pipeline

Paddle, used as the packet text, drops or garbles whole Thai lines. Of 145 items where a reader supplied corrected wording, the Tesseract page text supports 131 at 90% or better, against 57 for the cited Paddle lines. Retyped wording is about 22% of reader output. Before the full run, packets should use a deterministic merged transcript (Paddle for English terms, Tesseract where Paddle returns debris).

## Concepts, duplicates and relationships

- Core has 71 concepts, mostly broad, so most items map to proposals. Existing matches are mainly G000057 Remote sensing (9) and G000056 GIS (4).
- 129 proposals from 27 pages is about 5 per page. Carried across the corpus that is far too many nodes. ChatGPT should set a granularity rule (for example, cloud genera and image-interpretation elements as attributes or as concepts).
- No proposal collided with a Core label, and no two readers proposed the same label. The 10 near-duplicate pairs from string similarity are mostly distinct ideas (altocumulus and stratocumulus; supervised and unsupervised classification). String similarity is a weak dedup signal.
- Repeated label: "rotational energy" on two items of PHYS-03-p0090. Two relationships are repeated (supervised and unsupervised classification `is_type_of` image classification, seen on two pages), which is useful corroboration.
- Relationship types outside the Core vocabulary: `proposed:precedes` (3), `proposed:increases_demand_for` (1).
- 14 relationships rest on evidence that carries an admitted correction (`needs_audit_reconciliation`). Check their direction against the correction before use.

## Scientific conflicts

- Admitted corrections stay in `audit[].reviewed_correction`; `source_text` keeps the printed claim.
- Unresolved claims HUM-03-p0062-c01 and PHYS-02-p0058-c02 stay quarantined (3 items). Text-overlap linking also quarantines PHYS-02-p0058-i005, an adjacent sentence sharing a line, so linking errs on the strict side. All 41 unresolved claims are still counted by the validator.
- Readers noted 19 further suspected errors outside the audit (`pilot-report.json`, `scientific.unaudited_reader_concerns`). They are neither researched nor corrected. The Fact Audit was not reopened. Decide whether these get a targeted check.

## Schema limitations and proposed backward-compatible extensions

1. The inventory contract has six `kind` values. Facts, causal statements, distinctions and limitations all become `example` (101 new items). Keep `item_type` as the extension field, which `atlas_ingest.py` ignores.
2. Relationships, concept proposals, formulas and visuals have no home in the contract. The pilot uses separate files and the optional `formula` and `visual` objects.
3. The vocabulary lacks succession ("precedes") and demand ties.
4. No field marks text continuing onto the next page, or a caption whose figure is on another page.
5. Proposal keys are local to a run. Full batches need a persisted proposal registry with aliases, owned by ChatGPT's allocation decisions.
6. Reused chapter records keep their own review vocabulary and lack bilingual `terms`, relationships and `formula`/`visual` objects.
7. The "quantitative" page heuristic (equals signs, formula words, digits) also picks number-heavy prose and maps. Only 2 formulas appeared, so formula handling is lightly tested.

## Decisions requested from ChatGPT

1. Accept the record shape and extensions above, or name changes.
2. Granularity rule for concept proposals.
3. Whether `inferred` relationships are wanted at all.
4. Whether the unaudited reader concerns get a targeted check.
5. Approve full-corpus batches after the merged-transcript change (recommended first: one formula-rich batch).
