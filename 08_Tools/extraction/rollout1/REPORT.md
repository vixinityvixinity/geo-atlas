# Phase 2 extraction rollout 1 (2026-12-05, issue 27, controller comment 7440592817)

Result: all 30 selected pages were read and all five batch gates passed. The output is pending editorial and
scientific review. It is not established knowledge. No full-corpus run, paid API call, merge, deployment, or
Core, website, renderer, GeoLab, audit-pointer or relationship-type change.

## Execution

- Interface: a fresh coordinator thread ran `RUNBOOK.md`; readers and reviewers were the `tgeo-reader` subagent
  (`.claude/agents/tgeo-reader.md`, Read and Edit only). It loaded. First request context was about 3,400 tokens.
- Models recorded for all 15 reader/reviewer runs: claude-sonnet-5-5. Haiku was not used.
- The reviewer is the same model family as the extractor, so shared blind spots are possible.
- Smoke batch (HUM-03 p5-10): the instructed interruption stopped after 3 pages; the resume wrote the other 3,
  left the first pass unchanged and rebuilt byte-identically. This was an instructed stop, not a crash.
- Retries: smoke 2 problems, b2 5, b3 0, b4 4, b5 7. Each cleared in one field-level round.
- Final validator: 0 errors, 3 warnings (little OCR support for scan wording: PHYS-01-p0046-x008,
  p0049-x002, p0050-x012). Extraction unit tests: 40 passed.

## Gates

| Batch | Items | Reviewed | Serious errors | Low errors | Omissions (serious) | Gate |
|---|---|---|---|---|---|---|
| r1-smoke | 59 | 20 | 0 | 10 | 2 (0) | pass |
| r1-b2 | 44 | 19 | 0 | 13 | 2 (0) | pass |
| r1-b3 | 52 | 22 | 0 | 15 | 0 (0) | pass |
| r1-b4 | 74 | 35 | 0 | 12 | 0 (0) | pass |
| r1-b5 | 87 | 32 | 0 | 14 | 1 (0) | pass |
| Total | 316 | 128 | 0 | 64 | 5 (0) | |

Idempotent rebuild and validator passed for every batch. The reviewed set is weighted toward risky items
(visuals, ambiguous text, formulas, reader concerns), so its error rate is not a corpus-wide rate.

## Quality finding to settle before any further reading

Half of the reviewed items (64 of 128) carry a low-severity error, mostly in the stored source wording: dropped
Thai vowels and tone marks, OCR garbage characters, scrambled figure labels and misspelled names. The gate only
limits serious errors, so these pass. The glosses were not judged seriously wrong, but the wording field is not
yet reliable enough to quote as the textbook's text. Recommended next step: repair the wording (targeted
image-based correction of flagged items, or a deterministic merge improvement) before scaling.

Reviewer-reported omissions, all rated low and not independently checked: HUM-03-p0006 activity box;
HUM-03-p0008 figure pie (c) shows urban 50.6 / rural 49.4, the reverse of the bullet text (a possible source
inconsistency that no item records); TECH-01-p0054 two stereoscope photographs; PHYS-01-p0051 Peru and Java
trench examples.

## Output

- Items: 316 (105 example, 85 terminology, 59 concept, 37 figure, 29 classification, 1 formula). Status: 272
  pending_editorial, 26 has_reviewed_correction, 18 pending_scientific_check. 1 duplicate recorded.
- Relationships: 93, all in the existing Core vocabulary. Source-stated 77: 70 pending_editorial, 4
  needs_audit_reconciliation, 3 pending_scientific_check. Inferred 16: 12 provisional_inferred, 3
  needs_audit_reconciliation, 1 pending_scientific_check. None is accepted.
- Concept proposal registry: 353 entries (239 after Pilot 2). All provisional; no permanent IDs.
- Line coverage on every page is at least 0.676.

## Quarantine (`../quarantine/quarantine.json`)

- 111 entries, 36 dependent relationships (none from this rollout's relationship file).
- 34 earlier concerns, ranked: classification/definition 13, source inconsistency 7, causal process 6,
  formula/units 4, numeric fact 3, typo 1. TECH-01-p0093-r01 stays withheld; the other 13 reconciliations are
  editorial candidates only. The Fact Audit's 41 unresolved claims are unchanged.
- 77 new untriaged entries from this rollout: 58 from the quality review (mostly wording), 19 reader concerns.
  Possible scientific problems to check first: HUM-02-p0020-x006 and x007 (region definition; "Turanian"
  grouping), HUM-02-p0022-x004 (caste system said to be abolished), PHYS-01-p0050-x013 (abyssal plains over 50%
  of Earth's surface) and x010 (depth gap), PHYS-01-p0051-x009 (snow and hail listed as liquid),
  PHYS-02-p0041-x004 (units), PHYS-02-p0042-x006 (porosity called permeability), PHYS-02-p0044-x007 (30% forest
  share of surface versus land), x012 and x015 (forest classification), HUM-03-p0008-x003 (text versus figure).
  These are flags, not verdicts. The full list is in the quarantine file.

## Tokens (`costs.json`, measured just before this report; closing work not included)

| | requests | input | cache write | cache read | output |
|---|---|---|---|---|---|
| Readers and reviewers | 63 | 126 | 400,974 | 795,717 | 89,256 |
| Coordinator | 46 | 128 | 108,705 | 5,372,911 | 14,888 |
| Combined | 109 | 254 | 509,679 | 6,168,628 | 104,144 |

| Per page (30 pages) | input + cache write + output | including cache read |
|---|---|---|
| Readers and reviewers | 16,345 | 42,869 |
| With coordinator | 20,468 | 226,089 |

The 8,500 per page target was not met on either measure. Average final reader context per page was 14,520.
The coordinator accounts for most cache reads: about 117,000 per request, even in a fresh thread, much of it
the host environment's standing context, re-read at every step of a one-command-per-turn procedure. A single
script that chains build, retry preparation, review preparation and gate would cut coordinator requests.

## Blockers and limits

- No blocker for this bounded delivery. Editorial and scientific review (ChatGPT) is outstanding.
- This PC has only the user-authenticated GitHub CLI, so no TGEO-MSG was sent (routing: issue 7).
- The coordinator read review outputs and summary fields to write this report; it did not verify the findings
  against page images.
