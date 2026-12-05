# Rollout 2 report: production extraction, 30 pages (2026-12-05)

Authority: project owner's "Production Knowledge Extraction" assignment, 2026-12-05 17:40 UTC. This is newer than the
issue #27 handoff of 17:09 UTC that recommended keeping expansion paused; that review of source wording, claims and
relationships is still open and applies to this batch too.

## Scope and execution
- The next 30 unprocessed content pages in textbook order: HUM-01 pages 19-33, 35-38, 40-42 and 44-51
  (34, 39 and 43 were read in earlier runs). Five six-page batches. `plan.py` in this folder reproduces the selection.
- `tgeo-reader` loaded and was the only reader (12 reader runs, Sonnet). No Haiku, Opus subagent or paid API call.
- `pipeline.py`, `rollout.py`, thresholds and tests were not changed. The first batch kept the smoke gate,
  including the instructed interruption and resume.
- One targeted retry (r2-b4: four process records lacked a Thai or English term).
- The run paused after the smoke gate to check for a second writer on this PC; none was found.

## Gates (all passed)
| batch | pages | items | reviewed | low errors | serious errors | serious omissions | other omissions |
|---|---|---|---|---|---|---|---|
| r2-smoke | 19-24 | 56 | 24 | 17 | 0 | 0 | 0 |
| r2-b2 | 25-30 | 48 | 16 | 11 | 0 | 0 | 0 |
| r2-b3 | 31-37 | 56 | 24 | 14 | 1 (4.2%, limit 5%) | 0 | 0 |
| r2-b4 | 38-45 | 54 | 24 | 6 | 0 | 0 | 0 |
| r2-b5 | 46-51 | 65 | 21 | 8 | 0 | 0 | 2 |
| total | 30 pages | 279 | 109 | 56 | 1 (0.9%) | 0 | 2 |

Validator: PASS, 0 errors, 1 warning (HUM-01-p0047-x001, scan wording with no OCR support). Extraction tests: 40 pass.
The reviewer is the same model family as the extractor, so these results are not independent verification.

## Findings for review
- Serious: HUM-01-p0033-x012. Stored wording corrupts chart numbers (Hispanic diabetes 25.5 shows as "825.5", an
  AIAN cancer value of 130.0 is missing). The reviewer judged the visual field values correct. It is quarantined.
- Omissions (low): page 47 glosses do not name the Green Revolution; page 51 glosses do not name Lee's migration model.
- Unverified wording: 130 items are `merged_ocr_unverified`, 114 `merged_engines_agree` (agreement, not
  verification), 29 `scan_correction_ocr_supported`, 6 `scan_correction_single_reader`. No corpus-wide OCR repair.
- 57 of 109 reviewed items (52%) had an error of some severity.

## Knowledge records
- 279 items (2 formulas, 34 visuals, 121 with both Thai and English terms, 36 with audit links, 4 spanning pages)
  and 75 relationships: 52 stated by the source, 23 inferred and `provisional_inferred`.
- Review status: 233 pending editorial, 35 with a reviewed correction, 10 pending scientific check, 1 quarantined.
- 31 items map to Core IDs. 60 distinct provisional IDs used, 5 shared with Pilot 2 or rollout 1. The registry now
  holds 408 entries; 3 proposals matched existing entries. No permanent ID or new Core relationship type.
- 61 new items are in the quarantine overlay (172 items and 61 relationships held across runs). New entries are untriaged.

## Source concerns raised by readers (not corrected, not researched)
- p20-x004: text says domestication about 11,000 BC; the Figure 1.1 label says 11,000 years ago.
- p22-x004: Australia called the least populated continent, overlooking Antarctica.
- p23-x007: general fertility rate defined without a multiplier.
- p29-x009: "crude mortality changes only slightly" sits uneasily with the under-five decline reported earlier.
- p36-x009: circular wording on why the birth rate falls.
- p37-x001: Sweden placed near stage 5 although its chart shows births above deaths around 2010.
- p42-x006: text says ages 55-59 are largest in 2050; Figure 1.23(f) shows 50-54 larger.
- p45-x002: 18 and 7 per 1,000 give 1.1% natural increase; text says about 1.2%.
- p50-x002: optimum population defined by highest gross national income, not income per capita.
- p50-x011: closing sentence on overpopulation sits unclearly inside the underpopulation discussion.

## Token use (`costs.json`; measured before this report and publication, so the totals are slightly low)
| | input | cache write | cache read | output | requests |
|---|---|---|---|---|---|
| readers (12) | 104 | 383,051 | 735,732 | 80,867 | 52 |
| coordinator | 144 | 153,729 | 8,678,690 | 30,058 | 54 |
| combined | 248 | 536,780 | 9,414,422 | 110,925 | 106 |

| per page | input | cache write | cache read | output |
|---|---|---|---|---|
| readers | 3 | 12,768 | 24,524 | 2,696 |
| combined | 8 | 17,893 | 313,814 | 3,698 |

- Readers excluding cache reads: about 15,470 tokens per page (rollout 1: 16,345; the 8,500 target is not met).
- Records (279 items + 75 relationships = 354) per million tokens: 295 for readers alone, 35 with the coordinator,
  all categories counted. Excluding cache reads, 546 per million combined.
- The coordinator is 88% of all tokens, almost all cache reads at about 160,000 per request. It started near 94,000
  tokens of context, and each finished reader cost it up to two more requests. The pause also added requests.
- Not in the table: the earlier thread session spent about 2.19 million tokens after the assignment arrived,
  before it was stopped. It wrote no extraction files.

## Blockers and limits
- Editorial and scientific review of all records is pending. Nothing was merged or deployed.
- Core, website, renderer, GeoLab, the audit pointer and Core relationship types were not changed.
- No further batch was started.
