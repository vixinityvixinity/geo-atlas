# Full PR 83 excerpt review

Reviewed 10,679 distinct candidate claims in seven batches. **9,610 retained**, including 1,079 verified replacements. Dropped 24 and held 1,045 before downstream identity and source gates.

**Independent substantive error estimate of 4.50%** (Wilson 95% CI 2.39%–8.33%). 9/200 substantive errors, 23 minor edits and 168 acceptable. The point estimate misses the strict below-3% target. The upper bound is at or above 3%.

Codex read each post-fix statement against its excerpt separately from the Sonnet verdicts. [Independent decisions](independent.json) follow the [earlier rubric](../claim_sample_83_independent.md). Material changes to scope, conditions, attribution, outcomes or mechanism count as substantive errors. The estimate concerns support in the fresh sample frame, not the truth of every source.

## Final decisions used by fill_preview.py

| Branch | Total | Supported | Corrected | Wrong | Unsure |
|---|---:|---:|---:|---:|---:|
| cat-core | 34 | 26 | 6 | 0 | 2 |
| cat-human | 2592 | 2035 | 263 | 4 | 290 |
| cat-integrated | 511 | 405 | 47 | 3 | 56 |
| cat-physical | 6355 | 5117 | 638 | 16 | 584 |
| cat-regional | 19 | 15 | 1 | 0 | 3 |
| cat-technical | 1168 | 933 | 124 | 1 | 110 |
| All | 10679 | 8531 | 1079 | 24 | 1045 |

The [verdict file](verdicts.json) applies only to full-concepts-01. The earlier fills, links and producer holds are outside this claim audit. Source statements and provisional IDs remain intact. Preview changes exist only in memory.

## Blind first pass

| Branch | Total | Supported | Corrected | Wrong | Unsure |
|---|---:|---:|---:|---:|---:|
| cat-core | 34 | 30 | 4 | 0 | 0 |
| cat-human | 2592 | 2208 | 288 | 0 | 96 |
| cat-integrated | 511 | 434 | 49 | 2 | 26 |
| cat-physical | 6355 | 5485 | 643 | 5 | 222 |
| cat-regional | 19 | 16 | 2 | 0 | 1 |
| cat-technical | 1168 | 998 | 119 | 0 | 51 |
| All | 10679 | 9171 | 1105 | 7 | 396 |

All calls used claude-sonnet-5-5 and the [original system prompt](../claim_sample_review.py). The user message specifies compact IDs and asks for the proposed sentence as the fix. Quotes and URLs were supplied with each statement. No pages were retrieved by Sonnet. This is provisional model self-review of excerpt support.

## Regression and corrections

The initial model pass flagged **10/29** known errors. A second read of selected supported statements brought this to **26/29**. Selection included every known miss plus statements with possible lost qualifiers or proper names, up to a budget-based limit. The second read received neither prior verdicts nor reviewer notes. The independent findings forced 3 unresolved original statements into holds. The [regression ledger](regression.json) separates model detections from those holds. No known erroneous original passed through unchanged. Known replacements also require [independent approval](regression_edits.json) of the exact text. Final regression outcomes include 11 replacements and 18 holds.

Every applied correction received a separate supported verdict on its replacement text with the original quote and URL in a shuffled verification pass. Failed checks, unchanged proposals and invalid edits are held as unsure. See [checks](checks.json) and [scope checks](scope.json).

## Fresh sample

Seed 860200. Simple random sample without replacement from 9,261 retained IDs outside the earlier 400. Each of the [200 draws](sample.json) uses its post-fix text. An editorial check held a replacement containing a reviewer note. Rejection sampling preserved the same 200 draws because none was excluded. All known cases are outside this frame. Retest outcomes do not change the verdict file.

| Branch | Total | Supported | Corrected | Wrong | Unsure |
|---|---:|---:|---:|---:|---:|
| cat-human | 46 | 36 | 9 | 0 | 1 |
| cat-integrated | 13 | 9 | 4 | 0 | 0 |
| cat-physical | 118 | 96 | 20 | 0 | 2 |
| cat-technical | 23 | 21 | 1 | 0 | 1 |
| All | 200 | 162 | 34 | 0 | 4 |

Sonnet flagged 34/200 as corrected or wrong (17.00%, Wilson 95% CI 12.43%–22.82%). The 4 unsure cases remain in the denominator. This screen includes minor edits. It does not measure substantive errors alone.

The intervals cover sampling variation only. They exclude reviewer error, correlated claims and potential differences between previously sampled and fresh claims.

## Usage

**$10.502790 of $12** ($10.462242 metered plus $0.040548 reserved) across 463 serial attempts. The [ledger](usage.json) uses $2 per million input tokens and $10 per million output tokens. Lost responses retain their full reservation. The earlier 400-claim review was a separate run.

| Stage | USD |
|---|---:|
| batch-01 | 1.278284 |
| batch-02 | 1.217394 |
| batch-03 | 1.217900 |
| batch-04 | 1.236410 |
| batch-05 | 1.204472 |
| batch-06 | 1.057046 |
| batch-07 | 0.542766 |
| scope | 1.688102 |
| checks | 0.888564 |
| retest | 0.171852 |

## Independent sample decisions

| Branch | Draws | Substantive | Minor | Acceptable |
|---|---:|---:|---:|---:|
| cat-core | 0 | 0 | 0 | 0 |
| cat-human | 46 | 3 | 6 | 37 |
| cat-integrated | 13 | 1 | 3 | 9 |
| cat-physical | 118 | 5 | 11 | 102 |
| cat-regional | 0 | 0 | 0 | 0 |
| cat-technical | 23 | 0 | 3 | 20 |

### Remaining substantive errors

The [sample](sample.json) preserves the statements tested. Resolve these cases before any ingestion. No sample-driven changes were made to improve the estimate.

| ID | Subject | Sonnet retest | Assessment |
|---|---|---|---|
| TGC-9a6eaabd79 | [Welfare colonialism](<https://en.wikipedia.org/w/index.php?oldid=1263575435>) | supported | Ostensibly intended describes a professed purpose. Removing the qualifier asserts actual intent. |
| TGC-7b90299e3c | [Import substitution industrialization](<https://en.wikipedia.org/w/index.php?oldid=1391253973>) | corrected | Advocating substitution becomes actually replacing imports. The policy objective alone does not establish implementation. |
| TGC-4d2ad48560 | [Waste hierarchy](<https://www.gov.uk/government/publications/guidance-on-applying-the-waste-hierarchy>) | corrected | The five steps are specified in an EU directive. Restore its jurisdiction rather than making the ranking universal. |
| TGC-9ad2358dad | [Informal housing](<https://doi.org/10.1177/0956247820942086>) | corrected | The excerpt describes movement into and within Mogadishu. The claim loses that boundary and assigns agency to the group. |
| TGC-532a7e8b48 | [Cold-air damming](<https://doi.org/10.1175/1520-0493(1988)116<0137:ACAD>2.0.CO;2>) | supported | A synoptic case study of the Appalachians becomes an unrestricted causal dependency. Identify the study and region. |
| TGC-67e552da96 | [Volcanic cone](<https://doi.org/10.2475/ajs.283.5.385>) | supported | The cited work concerns basaltic tuff cones. The unqualified statement assigns the bedding limit to all tuff cone material. |
| TGC-d38cc8a410 | [Transverse aeolian ridges](<https://doi.org/10.1029/2004JE002247>) | corrected | The study reports where Mars images containing ridges were taken. Treating image frequency as ridge abundance drops the sampling unit and planetary scope. |
| TGC-55530bdaf7 | [Magnetosphere](<https://science.nasa.gov/heliophysics/focus-areas/magnetosphere-ionosphere/>) | supported | The excerpt describes Earth. A generic planetary shielding claim extends beyond the supplied evidence. |
| TGC-2f4093945a | [Diatreme](<https://en.wikipedia.org/w/index.php?oldid=1388119651>) | supported | The fracture is the diatreme itself. The claim instead makes the diatreme the agent leaving a separate fracture. |

Additional context consulted for the independent review included the [root transport paper](https://jacksonlab.stanford.edu/sites/g/files/sbiybj20871/files/media/file/tps00.pdf), [basaltic cone study](https://ajsonline.org/article/60273.pdf) and [Delaunay FAQ](https://www.cs.mcgill.ca/~fukuda/download/paper/polyfaq040618.pdf).
