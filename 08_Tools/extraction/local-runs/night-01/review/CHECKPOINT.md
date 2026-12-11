# night-01 flag review checkpoint (2026-12-11, chunk 01)

Staging only. Nothing merged, no permanent IDs, nothing ingested into Core, nothing marked verified.
`inventory.json` is unchanged: dispositions are in `triage.json`, Claude's decisions in `decisions.json`.

## Counts (1,256 flagged)
- 1,155 handled by script. Includes audit links by rule (642 source record only, 70 hold, 64 audit supports;
  overlaps with other reasons), 122 unsupported Thai terms marked to drop, 189 Thai terms found elsewhere on the page.
- 45 decided by Claude: 14 gloss fixes, 8 accept, 14 reject, 9 need the scan image.
- 56 open: gloss numbers, all single digits.

## Re-read pages (`../night-01-retry/`, local model, pages split in halves)
20 pages (failed HUM-04-p0031 and thin pages), 172 items, 42 flagged: 34 handled by script, 8 open.
HUM-04-p0067 still has 0 items, TECH-02-p0012 has 1. Original night-01 records for these pages are still there,
so a later build must take the retry version for these 20 pages, not both.

## Token estimate for this chunk
About 80k new tokens; about 1M including cached re-reads. Estimate, not measured.

## Chunk 02 (2026-12-11): open numbers cleared, 0 open in both runs
- 72 closed (56 + 8 retry + 8 reopened by a new year rule in `triage_flags.py`): 37 accept, 32 reject
  (bibliography or table of contents), 2 source record only (forest claims that look wrong:
  PHYS-02-p0045-x002, PHYS-02-p0046-x007), 1 gloss fix (TECH-01-p0053-x002 mixed up two photo flights).
- The 8 reopened were gloss years that did not match the cited B.E. year. 7 were wrong or bibliography.
- Not done: bibliography and table-of-contents records that were never flagged are still in the inventory.
  A build must exclude those pages by rule before any ingest.
- Not done: no local OCR or GPU work was needed; checks used the existing page transcripts, not the scans.
- Token estimate: about 60k new tokens, about 600k including cached re-reads. Estimate, not measured.

## Chunk 03 (2026-12-11): page-image checks, build problems, non-content filter
- 9 `needs_scan` items checked against the scans: 6 gloss fixes, 1 source record only with a corrected number,
  1 accept, 1 reject (see `decisions.json`, `by: claude chunk-03 (scan)`). Local OCR settled 1 alone.
- It invented most values from the rotated mineral figure (PHYS-02-p0053) and mixed table columns on
  TECH-01-p0095: 6 of that page's 14 records were wrong, one of them never flagged.
  **Numbers from tables and figures are not reliable in this run.** Earlier "number found in page text"
  acceptances compare against the same OCR text, not the scan.
- 10 build problems: the audit claims stand. 1 local record held and 3 set to source record only because
  they repeat an audit claim without a link. Nothing else to ingest from those claims.
- `triage_flags.py` now writes `review/excluded.json`: contents and reference-list records, flagged or not
  (663 in night-01, 132 in the retry run). 15 and 7 records on those pages are listed as unsure.
- Token estimate: about 70k new tokens, about 900k including cached re-reads. Estimate, not measured.

## Chunk 04 (2026-12-11): spot check of 60 unflagged records (`spot_check.py`, seed 20261211)
Population 2,496 unflagged, undecided, content records (1,940 prose, 556 table, figure or short-line).

| Group | Wrong | 95% interval | Wrong or imprecise |
|---|---|---|---|
| Prose (45 checked) | 2 (4%) | 1-15% | 11 (24%) |
| Table, figure, short line (15) | 5 (33%) | 15-58% | 7 (47%) |
| Weighted to the population | 11% | about 4-18% | 29% |

- Wrong: 4 invented additions (3 are bare term or heading entries), 1 OCR misread (Cirque read as Church),
  1 table with swapped units, 1 misnamed foundation in the preface.
- Most common fault: 8 prose records cite too few lines to carry their own gloss (correct on the page).
- Limits: one Claude reviewer, not independent. Prose was checked against the OCR text, not the scans,
  so OCR errors in prose may be undercounted. Small groups give wide intervals.

### Recommendation
- Nothing is ready for ingest as it stands.
- Prose records: usable as candidates for normal editorial review, after widening cited lines to whole
  sentences (script) and re-checking any number against the scan.
- Table, figure and short-line records: re-check each against the scan, or leave out.
- Leave out bare term entries (108 in the population; their definitions are the model's own),
  everything in `excluded.json`, and `reject` and `hold` decisions.
- A build must also apply `spot-verdicts.json`. The verdicts are kept out of `decisions.json` so the
  sample stays reproducible.
- Token estimate: about 60k new tokens, about 900k including cached re-reads. Estimate, not measured.

## Phase 05 (2026-12-11): staging split (owner approved), no review run
`08_Tools/local_model/stage_candidates.py build` writes `../night-01-staged/` (rebuild is byte-identical).
4,426 records (both runs) = 2,761 prose candidates + 650 re-check required + 1,015 dropped.
- Dropped: 531 reference list, 255 contents, 128 bare term (concept or term citing under 50 characters),
  70 audit hold, 13 reject or hold, 7 spot-check wrong, 11 superseded by the retry run.
- Prose flags: 722 have a number (check against scan), 556 source record only, 1,731 possibly short citation.
  The short-citation rule is weak: on the spot sample it caught 5 of 8 cut citations and also flagged
  16 of 35 others. It only decides which records show their neighbouring lines.
- Re-check queue: 650 records on 306 pages, 281 with numbers (169 pages). All stay excluded.
  `recheck_tables.py --limit N` (local OCR) only reports numbers missing from a second reading; it cannot
  detect swapped columns, so it never releases a record. 4 pages run as a test.
- No relationships: the local runs produced none.

### Proposed bounded review plan (not started)
- One fresh Sonnet session per chunk in `night-01-staged/prose/` (15 chunks, about 200 records; chunk 15 has 15).
  Read `review/NN.txt`, write `review/NN.out.txt` (`rollout.parse_review` format), stop.
- Run chunk-01 first as a pilot; measure tokens and error rate before deciding on the other 14.
- Guess, not measured: 150k to 300k tokens per chunk including cached re-reads and scan images,
  so 2M to 4M for all.

## Reproduce
    02_OCR\work\venv\Scripts\python.exe 08_Tools\local_model\retry_split.py --run night-01
    02_OCR\work\venv\Scripts\python.exe 08_Tools\local_model\triage_flags.py --run night-01
    02_OCR\work\venv\Scripts\python.exe 08_Tools\local_model\spot_check.py report

## Phase 06 (2026-12-11): local first-pass review, built and measured (`review_local.py`)
Checks (unexplained numbers, Thai term on page) plus `qwen3.5:9b` and `gemma4:12b` judging each record with
3 neighbouring lines. 208 records per model (128 reviewed records + 80 altered ones), GPU peak 69 C apart from
one call abandoned at 77 C and rerun. Results: `../night-01-staged/local-review/measure.json`. No chunk reviewed.

| Prose gold | Settled | Bad among settled (95%) |
|---|---|---|
| No review (spot sample, 3 bad of 45) | all | 6.7% |
| Checks + both models (spot sample) | 44 of 45 | 3 of 44, 6.8% (2-18%) |
| Checks + both models (all 88, 12 bad) | 66 | 6 of 66, 9.1% (4-18%) |
| Both models, every numeric record to Claude (spot) | 36 of 45 | 2 of 36, 5.6% (2-18%) |

- Altered records (swapped gloss, changed number): both models caught 80 of 80; checks alone 38 of 80.
- **The local pipeline catches gross faults, not the subtle ones this run really has.** It does not measurably
  lower the error rate. "Settled" means "no gross fault", never "verified". Missed: invented clauses or words,
  a misnamed foundation, a stereoscope called a camera.
- Quote-in-OCR matching adds nothing here (citations are copied from the same OCR). Core vocabulary matches
  the Thai term of only 7 of 2,761 records.
- Gold is small (12 bad), one Claude reviewer, and mostly the same text the judges saw.

### Projected Claude input for all 15 chunks (estimates from payload size, not measured tokens)
Earlier plan (agent session per chunk, scans): 2-4M, a guess. One-shot compact payload, no tools:

| Option | Records sent | Input tokens |
|---|---|---|
| Everything, compact | 2,761 | 0.7-1.15M |
| Only numeric and locally flagged | about 550 | 140k-230k |
| Only locally flagged | about 60 | 15k-26k (misses nearly all real errors) |

Output and reasoning tokens are extra. The compact payload has not itself been tried with Claude.

### Recommendation
Do not review the backlog. Keep records staged as unverified, run the local judges as a gross-fault filter,
and have Claude check a record only when it is about to enter Core (compact payload, numbers against the scan).

## Phase 07 (2026-12-11): compact review of prose chunk 01 only (owner chose "checking it compactly")
`compact_review.py build 01` (186 records, 32 pages, each OCR line once), one Sonnet 5.5 read,
`compact_review.py apply 01`. Files in `../night-01-staged/prose/chunk-01/review/`: `01.compact.txt`,
`01.compact.out.txt` (exceptions), `01.decisions.json` (by record ID), `01.reviewed.json` (141 kept).
Staging only. Claude self-review, not independent.

| Decision | Records |
|---|---|
| Accept unchanged | 78 |
| Fix, citation widened only | 30 |
| Fix, gloss or term changed | 24 |
| Source record only (plus 3 fixes also marked) | 9 |
| Reject | 45 |
| Needs scan (open) | 0 (record 89 settled from the scan: Jainism was missing) |

- All 45 rejects are not geography content (front matter, index, quiz key, headers, references). 4 of them were
  also factually wrong (wrong princess, misnamed foundation) and 8 were model-invented definitions.
- Reviewer's judgment: 6 of the 141 kept were wrong in meaning (about 4%: records 46, 74, 89, 94, 115, 184),
  the same rate as the chunk 04 spot check. Chunk 01 is front-matter heavy, so its reject share may not carry over.
- Numbers: Haiku 5.5 compared the 34 kept numeric records with 18 scan pages, all matched. Control: it caught
  7 of 7 deliberately altered numbers and passed the 1 unaltered record. Prose wording was checked against OCR only.

### Measured tokens (session logs)
- Compact payload: about 48k input tokens; the decision output about 9k. This matches the low end of the
  estimate (47-77k per chunk, 0.7-1.15M for 15).
- **The whole agent session cost far more: about 4.7M Sonnet tokens, 95% cached re-reads, plus about 480k Haiku
  tokens (mostly cached too).** The session starts at about 95k context and re-reads it on every step.
  The estimate holds only for a true one-shot call, not for one agent session per chunk. This chunk also paid
  for writing the script and the Haiku control.
- Next chunk, if run: first drop index, quiz-key, header and front-matter records by rule; send only
  `build NN` output, write decisions, apply, and check numbers with one Haiku call.

## Phase 08 (2026-12-11): scan re-check of the 650 table, figure and short-line records (`table_review.py`)
Owner approved, direct API, $0.6005 (Haiku $0.157 incl. pilot, Sonnet $0.444). No Opus. Staged records unchanged.
Decisions by record ID in `../night-01-staged/recheck/decisions.json`; raw replies in `recheck/review/`.

| Decision | Haiku | Sonnet | Script filter | Total |
|---|---|---|---|---|
| Accept | 457 | 27 | - | 484 |
| Fix | - | 80 | - | 80 |
| Reject | 47 | 2 | 35 | 84 |
| Unresolved | - | 2 | - | 2 |

- Pilot (12 records): 6 of 6 altered numbers caught, 5 of 6 known-good passed.
- Resolved 2026-12-11 (read directly from the scans): PHYS-02-p0053-x001 fixed (rotated mineral figure, all 16 totals re-read), PHYS-02-p0056-x001 fixed (only Luxembourg spelling). Earlier note: (reply line was
  malformed; Claude read the scan: the values match, only "Luxembourg" is misspelled).
- Spot check by the Claude session that ran this (not independent): table TECH-01-p0095 accepts, the 40 values of the
  HUM-02-p0075-x001 fix, and the PHYS-03-p0018 and TECH-01-p0035 fixes match the scans. TECH-01-p0034-x002: the fix
  is usable but drops the ovens that the body text does mention, and its evidence note says there are none.
- Accepts are mostly single Haiku readings. An error rate among them has not been measured.
- Before any ingest: apply these decisions, keep `source_record_only`, and check numbers again for records entering Core.
