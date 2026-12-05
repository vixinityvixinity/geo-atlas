# Phase 2 Pilot 2: optimized extraction

Status: **for controller review. Full-corpus extraction has not been started.** No Core data, permanent IDs, website, renderer, GeoLab, snapshot or deployment was changed. Pilot 1 files are unchanged.

## Verdict

- Quality held or improved on the six re-read pages: all 58 Pilot 1 items are represented, with 75 items in total.
- **The 8,500 token target was not met.** Readers used 12,257 context tokens per page on the first pass and 14,443 including targeted retries, against 15,820 in Pilot 1. Cumulative (billed-style) tokens fell from 63,612 to 44,467 per page including retries, a 30% cut.
- The merged transcript beats both OCR engines on the benchmark.
- Haiku is not good enough for extraction.

## Results

| | |
|---|---|
| Pages | 25: 15 selected new, 4 added to test page-break sentences, 6 re-read from Pilot 1 |
| Inventory items | 301 (formulas 8, diagrams/maps/illustrations/tables 33) |
| Relationships | 109: 78 source, 31 inferred. 1 uses a proposed type |
| Proposal registry | 239 entries: 129 from Pilot 1 (all preserved) and 110 new. 3 new keys resolved to existing entries |
| Levels | 40 level 2, 188 level 3, 11 level 4 candidates (Pilot 1 levels are an unreviewed Haiku screen) |
| Audit claims on these pages | 10 of 10 linked to items. Unresolved claims stay quarantined (3 items) |
| Mean OCR line coverage | 95.2% (not a completeness measure, see below) |
| Validator | 0 errors, 9 warnings (reader wording with little OCR support, mostly diagram labels) |

## OCR reconstruction (`transcript.py`, merge-3)

Tesseract lines are the spine and keep their own order. Paddle boxes attach by page coordinates, unmatched boxes are inserted without splitting a paragraph, and the stronger reading is chosen per segment. Both readings, confidences, flags and repairs are stored in `transcripts/`. Output is always `merged_ocr_unverified`.

Benchmark: 601 passages whose wording was checked on scans (Fact Audit records and Pilot 1 scan corrections). Pages were split by hash into a development half and a test half; test half shown (308 passages).

| Reading | Character error rate | Near exact (≤3%) | Failed (>20%) | Number recall | Latin word recall |
|---|---|---|---|---|---|
| PaddleOCR | 17.7% | 51.0% | 32.5% | 91.6% | 63.0% |
| Tesseract | 6.4% | 66.2% | 13.0% | 97.1% | 92.7% |
| **Merged** | **5.0%** | **68.2%** | **10.1%** | **98.1%** | **95.8%** |

Limits: the truth sets are biased towards passages someone chose to check, and one of them was written by readers who saw Paddle output. Superscripts, subscripts, operators and diagram labels were not benchmarked separately; they remain unreliable in both engines, which is why quantitative and figure pages still load the image. A first merge design (gluing characters into Paddle boxes) was worse than Tesseract alone and was replaced.

## Token consumption

Context = each reader's final request context (the Pilot 1 basis). Cumulative = all input, cache writes, cache reads and output of every request. Totals are measured from reader transcripts (`tokens.json`).

| Per page | Pilot 1 (27 pages) | Pilot 2 first pass (25) | Pilot 2 with retries |
|---|---|---|---|
| Context tokens | 15,820 | 12,257 | **14,443** |
| Output tokens | 4,101 | 2,485 | 2,675 |
| Cumulative tokens | 63,612 | 38,016 | 44,467 |

Fixed baseline (system prompt and tools) fell from about 6,800 to 3,462 per page by hosting readers in the harness's smallest-tool agent type (`statusline-setup`, Read and Edit only; about 8,700 tokens against 61,000). This is an off-label use of that agent type and the controller should decide whether to keep it.

Per-page spread (**estimated split** of measured batch totals, first pass only):

| Group | Pages | Mean | Median | 90th percentile | Max |
|---|---|---|---|---|---|
| All | 25 | 12,257 | 11,621 | 16,336 | 23,107 |
| Dense | 7 | 14,737 | 12,630 | 19,283 | 23,107 |
| Quantitative | 8 | 10,921 | 10,773 | 12,840 | 14,173 |
| Visual | 6 | 12,583 | 11,499 | 16,561 | 19,721 |
| Prose | 3 | 9,177 | 10,175 | 10,185 | 10,187 |
| Terminology | 1 | 12,870 | | | |
| Re-read Pilot 1 pages | 6 | 11,482 | 10,728 | 16,175 | 19,721 |

Other measured costs, not in the per-page figures:

| Component | Context | Cumulative |
|---|---|---|
| Targeted retries (2 readers, included in the third column above) | 54,654 | 161,287 |
| Haiku comparison (2 readers) | 94,228 | 246,270 |
| Haiku level screen of 129 proposals | 28,213 | 65,052 |
| Sonnet completeness audit (5 pages) | 32,537 | 93,349 |
| Agent-overhead probes | 60,903 | 121,291 |
| **Coordinating session** during Pilot 2 (66 requests, tool building included) | n/a | 16.9M cache reads, 277k cache writes, 121k output |

The coordinating session is by far the largest cost. Engineering and orchestration were not separable. A full run should be driven from a fresh, short session that only runs scripts and launches readers; each launch and completion otherwise re-reads a very large context.

Time: the 10 first-pass readers took 416 reader-seconds in total (17 s per page), longest 62 s; most ran in parallel.

Retries: 12 records were rejected on the first pass of the first 8 batches, plus 1 audited passage that a reader left out. The 2 page-break batches needed none. Two retry rounds repaired them. On retry, the reader retyped 3 newspaper figures as examples instead of supplying visual records; those items carry `retyped_on_retry_from`. Two protocol slips were handled by script without a model call: 9 audit notes without an item number, and 8 page kinds that echoed the complexity label.

## Why the target was missed, and what is untested

Per page: about 3,500 baseline, 2,500 output and 6,300 packet text, images and tool framing. Candidate cuts, **none measured**: batches of 5 to 6 pages instead of about 2.5; one combined retry packet without repeated headers; further Thai space removal in packets; smaller images; dropping images on low-risk pages; a dedicated minimal reader agent definition (needs the user's permission to add to project configuration).

## Completeness and accuracy

- **Re-read pages:** 58 of 58 Pilot 1 items have a counterpart (automatic match on wording or terms, so it can overstate). Items 58 → 75, relationships 21 → 22, formulas 2 → 2 with matching notation, visuals 6 → 6.
- **Independent audit of 5 new pages** (`completeness-audit.txt`, a second Sonnet reader on the scans): 57 of 64 distinct knowledge points covered (89%). One missed point was rated high (country ranking in a rice production figure); six were low, mostly parts of two complex diagrams. No formula, unit or relationship errors reported. One accuracy flag is a false alarm: the auditor saw only the first page of a cross-page item. Three proposals were questioned (`TGP-06a8a9519e`, `TGP-0f38f88602`, `TGP-3f3e9e653d`). Same model family as the reader, so shared blind spots are possible.
- **Cross-page:** the first "adjacent page" pairs turned out to break between paragraphs. A geometry test for sentences that run over the break added two real pairs; both split sentences were captured with continuation references.
- **Wording:** 132 items come from segments where both engines agree, 117 from disagreeing segments, 52 carry reader corrections from the image (20 with little OCR support). None is marked scan-verified. Pilot 1 needed corrections on 145 of 305 new items.
- **Image-free reading:** only one page ran text-only (it matched Pilot 1 once its quarantined passage was recovered). This is not enough evidence to drop images for prose. The image policy loaded 24 of 25 pages.

## Haiku against Sonnet (same packets, 6 pages, first pass)

| | Sonnet | Haiku |
|---|---|---|
| Items | 58 | 41 |
| Relationships | 16 | 0 |
| Rejected records | 1 | 6 |
| Visual items accepted | 11 | 1 |
| Scientific concerns raised | 3 | 0 |
| Mean line coverage | 94% | 68% |
| Context tokens (the two readers) | 62,266 | 94,228 |

Haiku also rewrote a formula in notation that is not on the page. Recommendation: keep Haiku for screening and classification only.

## Review queues

- `relationship-reconciliation.json`: proposed decisions for the 14 Pilot 1 relationships. 13 retained (two with narrower evidence, two with a qualification), 1 withheld (`TECH-01-p0093-r01`, polar orbit as a type of sun-synchronous orbit). Pilot 2 adds 4 relationships marked `needs_audit_reconciliation`.
- `verification-queue.json`: 34 suspected scientific problems (19 from Pilot 1, 15 new), all `pending_targeted_verification`. None was verified or corrected here.
- Inferred relationships stay `provisional_inferred`.
- `../registry/proposals.json`: persistent registry with stable `TGP-` IDs. Near-duplicate labels are flagged, never merged automatically.
- `../registry/proposed-relationship-types.json`: `precedes`, `increases_demand_for`, `studies`.

## Schema additions (backward compatible)

`continuation_refs`, `provenance.reconstruction` (merge version and per-line engine, agreement and flags), `knowledge_level` (4 for attached knowledge), `provenance.retyped_on_retry_from`, and `TGP-` proposal references. Item IDs use `-x###` so re-read pages do not collide with Pilot 1 `-i###` IDs.

## Reproduction

`selection.json` records seed, audit snapshot, merge and packet versions, strata, image reasons and batches. The protocol text was refined during the run (rule for corrections after the first one-page trial; page headers and audit-note wording after the main batches); each batch's exact packet is in `packets/` with local paths replaced by `OUT`.

```
python 08_Tools/extraction/pipeline.py build
python 08_Tools/extraction/pipeline.py validate
python -m unittest discover -s 08_Tools/extraction -p "test_*.py"
```

`build` needs the Fact Audit snapshot named in `selection.json`. `select`, `transcripts`, `packet` and the `LocalOCR*` / `RealPilot` tests need the workspace OCR artifacts and are skipped in CI.

## Decisions requested from the controller

1. Accept the quality and token result, or require a further token pilot before scaling.
2. Approve or replace the reader host agent.
3. Review the 14 reconciliation decisions, the three proposed relationship types and the level assignments.
4. Prioritize the 34 queued scientific concerns.
