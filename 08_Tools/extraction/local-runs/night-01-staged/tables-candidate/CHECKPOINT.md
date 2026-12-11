# Night-01 table and figure candidate: checkpoint (2026-12-12)

State: candidate only. Nothing is ingested, no permanent ID is reserved or allocated, Core is untouched.
Source: the 566 accepted/fixed records of the PR 50 re-check as merged on main (484 accept, 82 fix; the 2 that the
first run left unresolved were settled by a later scan read, `claude-scan-sonnet-5.5`, and are included).
Script: `08_Tools/local_model/build_tables_candidate.py` (reuses `build_candidate.py` matching, prompt, parsing and
assembly, and `candidate_claims.py` for claims). All model review below is Claude (Haiku, Sonnet), **not
independent**: a transcription and placement check, not a scientific verdict.

## Counts

| Step | Result |
| --- | --- |
| Records in scope | 566 (484 accepted, 82 fixed) |
| Records with a number in the final gloss | 277 (226 accepted, 51 fixed; 168 pages) |
| Haiku number check against the scan | 263 match, 11 mismatch, 2 unreadable, 1 unchecked |
| Held, not a claim (source record only) | 14, all number-check failures |
| Records classified | 552 |
| Deterministic label match against current Core | 12 (0 ambiguous, 540 unmatched) |
| Sonnet classification of the 540 | 521 attach, 10 new concept, 9 source only, 0 undecided |
| Evidence on a concept already in Core | 414 records on 166 Core concepts |
| Evidence on a pending (not in Core) concept | 59 records on 26 concepts (20 registry/PR 37 proposals, 6 night-01 held candidates) |
| Evidence in the candidate's own concepts | 70 records on 36 candidate concepts (10 new, 26 registry proposals that now have evidence) |
| Source only | 9 (ISBN, print year, image and data sources, a matching exercise, one health survey line) |

Check: 414 + 59 + 70 = 543 = 533 attach + 10 new. 543 + 9 source only = 552.

Known concepts for matching: 1,074 = 551 Core, 290 registry proposals, 196 PR 37 candidate concepts, 19 held
night-01 candidates, 18 families. A candidate or proposal that Core now holds is merged onto its permanent ID, so
no duplicate is created. Most records are captions, data rows and examples, so they attach as evidence; label
matching finds few because their labels name a figure, not a concept.

## Number check (step 2)

Every record whose final gloss states a number went to Haiku 5.5 with the scan page: is each number, unit, year and
its row or item on the scan? Anything not `OK` is held: a held record is not a claim and none of its numbers can
reach Core. 14 failed: 11 mismatches, 2 unreadable (rift depth PHYS-01-p0026-x006; the rotated "world totals"
list PHYS-02-p0053-x001, which the later scan read had repaired), 1 conflicting reply lines (PHYS-02-p0085-x011).
In 4 of the 11 mismatches Haiku's own note says the gloss is consistent with the scan (TECH-02-p0005-x003,
TECH-02-p0006-x002, TECH-02-p0006-x007, TECH-02-p0007-x002); PHYS-03-p0052-x002 is right on the numbers but says
"table" and "by region" for what is a map. All stay held because the check did not return OK. The rest are
genuine: wrong panel (PHYS-02-p0013-x006/x007), a figure not on the page (PHYS-02-p0047-x001), wrong phenomenon
(PHYS-03-p0014-x002), a level the table does not show (TECH-01-p0065-x006), a band description
(TECH-01-p0103-x002). PHYS-02-p0056-x001 (34 OECD recycling values) passed. Reasons quote the scan, so they are in
the workspace only (`numbers-details.json`, `held-details.json`). A second pass on the 14 would cost under $0.05
if the owner wants it.

## New concepts (10) and parents

Immigration and Emigration (under Migration); Migrant, Immigrant, Emigrant (under Population); Aged society (under
the pending proposal Age structure); Andisols (under the pending Soil orders proposal); Volcanic earthquake (under
Earthquake classification); Troposphere (under Atmosphere G000334) and Upslope fog (under Fog G000386). The last
two came back from Sonnet as their own parent; `manual.json` sets the parents and the saved replies are
unchanged. Cycles 0, unplaced 0.

26 registry proposals (TGP-...: plateau, headland, wave-cut terrace, oceanic ridge, taiga, biome, natural gas,
spatial resolution, ...) received evidence and so appear in the delta with their own parent; they are older
proposals, not new decisions of this run.

## Taxonomy audit

- `report.json` `new_parent_fanout`: parents this candidate adds children to, with before/after counts.
- Parents above 10 after adding the candidate: Geology 34, Integrated geography 32, Remote sensing 21,
  Meteorology 19, Geomorphology 18, Climatology 12, Biogeography 11, Agricultural geography 11. All were already
  at or near the limit (Geology 33, Integrated geography 30, Remote sensing 18, Geomorphology 14, Meteorology 18,
  Climatology 11, Agricultural geography 10); the crowding comes from the night-01 ingestions and the older
  proposals, and this candidate adds 1 to 4 children to each. A family pass over Core (as `clean_candidate.py` did
  for prose) is recommended before ingestion; none was run here.
- `taxonomy.py audit --check` reports `audit.json`/`REPORT.md` stale and 1 taxonomy test fails
  (`test_committed_outputs_are_current`: the committed audit counts 712 concepts, Core now has 747 in it). Not
  caused by this branch; it dates from the settlement ingestion. Not regenerated, to keep Core-adjacent files
  untouched. `validate.py` passes; 52 tests pass in `08_Tools/local_model` (14 earlier ones plus all others).

## Claims (step 4)

`claims-manifest.json`: 36 claims drafted (one per candidate concept, ids `ENRT-...`), no model calls. Text is in
`08_Tools/extraction/controller-runs/ingestion-claims-tables/claims.json` (workspace only). Flags: 36
`quote_needs_scan_transcript`, 25 `record_does_not_name_concept`, 14 `number_checked_by_haiku`, 1
`needs_correction_verdict`. No claim is admitted; no excerpt verification and no scientific verdict. The optional
scan check of quotes was not run.

## Spend

$0.235 of the $2.00 cap, logged in `api-review/usage.jsonl` under the label `tables-candidate`: 29 Haiku number
calls $0.067 and 5 Sonnet classification calls (claude-sonnet-5-5, medium effort) $0.168, including $0.019 for
batch 4 requested again after main's two resolved records were added (the earlier batch 4 reply is in
`superseded/`). No Opus. A saved reply is never requested again.

## What ingestion would add to Core

- 10 new concepts (provisional TGN-...) and up to 26 registry proposals with evidence, each with one claim, only
  after quote verification and a review; 9 records stay source only.
- 414 evidence records on 166 existing concepts (no new concept). 59 more wait for 26 pending concepts.
- Numbers: only the 263 confirmed records carry numbers; the 14 failures are source records only.

## Open questions

1. Migrant, Immigrant, Emigrant: demographic terms for persons, not processes. Keep as concepts under Population,
   or fold into Migration as terms? Default here: concepts.
2. Wetland-type, land-cover and similar records attach to coarse parents (for example `nonforested wetland` on
   Geomorphology). Sonnet placement, not reviewed by a geographer.
3. Run a family pass for the eight crowded parents before any ingestion.
4. Whether to re-check the 14 held number records with a second pass.
5. Refresh the stale taxonomy audit (separate from this branch).
6. The workspace had no git and was one commit behind main for `recheck/decisions.json`; I replaced it with main's
   (backup in the session scratchpad only). AGENTS.md, MANIFEST.json and CHANGELOG.md differ between workspace and
   main; this PR edits main's copies of the last two.

Rebuild without API calls (from `08_Tools/local_model`): `python build_tables_candidate.py assemble` then
`python build_tables_candidate.py claims --out ../extraction/controller-runs/ingestion-claims-tables`.
