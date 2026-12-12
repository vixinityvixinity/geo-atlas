# Night-01 table and figure candidate: checkpoint (2026-12-12, after the second number check)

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
| First Haiku number check against the scan | 263 match, 11 mismatch, 2 unreadable, 1 unchecked |
| Second, stricter Haiku check of the 14 not matched | 11 OK, 2 mismatch, 1 unreadable; 6 released, 5 kept held after a look at the scan (below) |
| Records with numbers confirmed | 269 of 277 |
| Held, not a claim (source record only) | 8, all number-check failures (7 mismatch, 1 unreadable) |
| Records classified | 558 |
| Deterministic label match against current Core | 12 (0 ambiguous, 546 unmatched) |
| Sonnet classification of the 546 | 524 attach, 10 new concept, 12 source only, 0 undecided |
| Evidence on a concept already in Core | 417 records on 168 Core concepts |
| Evidence on a pending (not in Core) concept | 59 records on 26 concepts (20 registry/PR 37 proposals, 6 night-01 held candidates) |
| Evidence in the candidate's own concepts | 70 records on 36 candidate concepts (10 new, 26 registry proposals that now have evidence) |
| Source only | 12 (ISBN, print year, image and data sources, a matching exercise, one health survey line, 3 of the 6 released records) |

Check: 417 + 59 + 70 = 546 = 536 attach + 10 new. 546 + 12 source only = 558. 558 + 8 held = 566.

Known concepts for matching: 1,074 = 551 Core, 290 registry proposals, 196 PR 37 candidate concepts, 19 held
night-01 candidates, 18 families. A candidate or proposal that Core now holds is merged onto its permanent ID, so
no duplicate is created.

## Number check

First pass (29 Haiku calls): every record whose final gloss states a number went to Haiku 5.5 with the scan page.
Second pass (`recheck`, 3 calls, $0.008): the 14 records not confirmed went to Haiku again with a fresh, stricter
prompt (row/column or item, unit, year; Buddhist Era conversion allowed) and 170 dpi scans. Result: 11 OK, 2
mismatch (PHYS-03-p0014-x002 dust storm not heavy rain; TECH-01-p0103-x002 band description), 1 unreadable
(PHYS-01-p0026-x006).

I did not release all 11. The second Haiku flipped five records to OK although the first pass had named a concrete
discrepancy, and I checked those scans myself: PHYS-02-p0013-x006/x007 (panel (a) shows playa/inselberg landforms,
panel (b) shows sand patterns; the glosses give both to each panel), PHYS-02-p0047-x001 (the figure on the page is
the forest cover map, Borneo is only in the text), TECH-01-p0065-x006 (the sentence says only two levels are
shown), PHYS-03-p0052-x002 (a map, not a table; "by region" not on the page). These five stay held
(`manual.json` `keep_held`, with reasons). The 6 released are the records whose first note was a conclusion Haiku
itself called consistent (TECH-02-p0005-x003, TECH-02-p0006-x002, TECH-02-p0006-x007, TECH-02-p0007-x002), the
rotated world-totals list that a scan read at 400 dpi had already repaired (PHYS-02-p0053-x001) and a reply that
had been unparsable (PHYS-02-p0085-x011). The 6 were classified as a batch of their own: 3 attach, 3 source only.
Lesson: a single Haiku OK is not reliable on figures; the second Haiku pass said OK on 11 of the 14 the first had not confirmed.
Reasons quote the scan, so they are in the workspace only (`numbers-details.json`,
`numbers-recheck-details.json`, `held-details.json`).

## New concepts (10) and parents

- Migration (G000047): Immigration, Emigration, **Migrant**. Migrant stays a concept; its parent is Migration, not
  Population. A migrant is defined by the process of migration, and a good encyclopedia files migrant, immigrant
  and emigrant with human migration (Population is the discipline that studies it). Claude judgment; no reference
  retrieved.
- **Immigrant and Emigrant are children of Migrant** (owner request). Immigration and Emigration stay under
  Migration: they are processes, not wrong. Migration now has 3 children, Population 5.
- Aged society (under the pending proposal Age structure); Andisols (under the pending Soil orders proposal);
  Volcanic earthquake (under Earthquake classification); Troposphere (under Atmosphere G000334) and Upslope fog
  (under Fog G000386). The last two came back from Sonnet as their own parent; `manual.json` sets the parents.
  Saved replies are unchanged.

Candidate check: no cycle, nothing unplaced, no duplicate label among the 36 candidate concepts.

26 registry proposals (TGP-...: plateau, headland, wave-cut terrace, oceanic ridge, taiga, biome, natural gas,
spatial resolution, ...) received evidence and appear in the delta with their own parent; they are older proposals,
not new decisions of this run.

## Taxonomy audit

- `report.json` `new_parent_fanout`: parents this candidate adds children to, with before/after counts.
- Parents above 10 after adding the candidate: Geology 34, Integrated geography 32, Remote sensing 21,
  Meteorology 19, Geomorphology 18, Climatology 12, Biogeography 11, Agricultural geography 11. All were already
  at or near the limit; this candidate adds 1 to 4 to each. The family pass over Core is left to a separate
  session, as instructed; none was run here.
- `taxonomy.py audit --check` reports `audit.json`/`REPORT.md` stale and 1 taxonomy test fails
  (`test_committed_outputs_are_current`). Not caused by this branch; it dates from the settlement ingestion. Not
  regenerated. `validate.py` passes; 52 tests pass in `08_Tools/local_model`.

## Claims

`claims-manifest.json`: 36 claims drafted (one per candidate concept, ids `ENRT-...`), no model calls. Text is in
`08_Tools/extraction/controller-runs/ingestion-claims-tables/claims.json` (workspace only). Flags: 36
`quote_needs_scan_transcript`, 25 `record_does_not_name_concept`, 14 `number_checked_by_haiku`, 1
`needs_correction_verdict`. Subjects: Migrant, Immigrant and Emigrant claims resolve to Migration (G000047). No
claim is admitted; no excerpt verification and no scientific verdict; the optional scan check of quotes was not run.

## Spend

$0.278 of the $2.00 cap, logged in `api-review/usage.jsonl` under `tables-candidate`: 32 Haiku calls $0.075 (29
first pass, 3 second pass) and 6 Sonnet calls $0.203 (4 batches, 1 repeat of batch 4 after main's two resolved
records, 1 for the 6 released records). No Opus.

## What ingestion would add to Core

- 10 new concepts (provisional TGN-...) and up to 26 registry proposals with evidence, each with one claim, only
  after quote verification and a review; 12 records stay source only.
- 417 evidence records on 168 existing concepts. 59 more wait for 26 pending concepts.
- Numbers: only the 269 confirmed records carry numbers; the 8 failures are source records only.

## Open questions

1. Family pass for the eight crowded parents before ingestion (separate session).
2. Wetland-type, land-cover and similar records attach to coarse parents (for example `nonforested wetland` on
   Geomorphology). Sonnet placement, not reviewed by a geographer.
3. The 8 held records could be repaired by a scan read (a corrected gloss), as was done for the 2 earlier ones.
4. Refresh the stale taxonomy audit (separate from this branch).
5. The workspace has no git and lagged main (`recheck/decisions.json` synced to main's; AGENTS.md, MANIFEST.json,
   CHANGELOG.md differ); this branch edits main's copies of the last two.

Rebuild without API calls (from `08_Tools/local_model`): `python build_tables_candidate.py match`, `assemble`, then
`claims --out ../extraction/controller-runs/ingestion-claims-tables`.

## Ingestion (2026-12-12, branch claude/ingest-tables-candidate, after PR 54 and 55 merged)

State: **4 of the 36 claims ingested**; Core 551 to 555 concepts, 505 to 509 claims. Claude review, not independent;
nothing deployed. Record, held list with reasons and the rollback line: `ingestion-record.json`. Script:
`08_Tools/local_model/ingest_tables.py` (reuses `scan_check.py` and `ingest_night01.py`).

| Gate | Result |
| --- | --- |
| Scan check (Sonnet, exact quote and full support) | 15 pass; 21 held. Only 14 of the 15 reach the review: the `biome` proposal is held for its Core overlap |
| `needs_correction_verdict` (Aged society) | held (also failed the scan check) |
| Strict review (Sonnet, 14 claims) | 4 OK; 10 held (8 scope: figure captions that do not describe the concept; 2 place: Andisols, Troposphere) |
| Ingested | G000786 Cloud classification by altitude, G000787 Immigration, G000788 Volcanic earthquake, G000789 Emigration |

Held by the scan check: Upslope fog, Immigrant, Migrant, Emigrant (the passage gives the term, not the definition),
Aged society, External factors of tourism growth, Soil texture triangle, life expectancy, oceanic ridge, Metal mineral
recycling, Headland, Language family, Wave-cut terrace, Spatial resolution, carbon emissions, age structure, natural
environment, Land use and land cover classification, Crop pests and diseases, Satellite orbit, Wave refraction.
`biome` is held and **not resolved**: the pending proposal still overlaps Core `Terrestrial biome` (ontology decision).

Not ingested, gap: the 417 evidence records on 168 existing Core concepts (and 59 on pending concepts). Core attaches
evidence to a concept only through a claim with a verified quote (PR 45/49 added concepts only); no tested mechanism
exists, so none was invented. The 8 number-held records and the 12 source-only records stay source records.
Numbers: no ingested claim carries a number the scan did not confirm.

Spend: scan check $0.123 (3 Sonnet calls), review $0.011 (1 Sonnet call); total for the tables candidate $0.412 of
$2.00. Fix found on the way: `claim_sha256` in `claims-manifest.json` was computed before the ENRC to ENRT rename
(36 hashes rewritten; `claims()` now hashes the renamed claim). `taxonomy.py` now skips candidates Core already holds
(otherwise an ingested concept counted twice and pushed Meteorology to 11); audit: parents over 10 children: 0.

## Follow-up: held concepts and evidence on existing concepts (2026-12-12, branch claude/project-thread-ol67tg, on PR 56)

State: **14 held concepts ingested (G000790-G000803, claims C000556-C000569) and 156 evidence claims on 101 existing
concepts (C000570-C000725)**; Core 555 to 569 concepts, 509 to 679 claims. Claude Sonnet review, not independent;
nothing deployed. Record with ids, reparents, held items, reasons and rollback: `followup-record.json`. Decisions:
`held-resolution.json`. Parsed checks from the PC (no quotes): `followup-checks/`. Spend $1.339 of a $3.00 cap.

| Gate | Concepts (22 drafted) | Evidence (456 drafted, 183 targets) |
| --- | --- | --- |
| Scan check (exact quote, full support) | 19 pass, 3 held (OCR errors in the quote: Life expectancy, Natural environment, Taiga) | 227 pass, 229 held |
| Strict review | 14 OK; held: Headland, Wave-cut terrace (science), Natural gas (place), Spatial resolution (scope), Crop pests and diseases (type) | 160 OK; 50 not about the concept, 17 science |
| Reference quote verbatim on the page (external only) | 6 of 6 (Plateau by script; IOM and AMS in the browser, the script fetch was refused) | n/a |
| Ingested | 14 | 156 (4 more passed but sit on held concepts; 17 records wait in total) |

Editorial (no model): 3 rejected (energy label, external tourism factors, metal demand), 1 folded into Water pollution,
7 held for lack of a supportable passage (metal recycling, soil texture triangle, water pollution sources, forest
resources, emission regions, age structure, language family). Biome is the parent of Terrestrial biome.

Rerun, no API calls: `python ingest_followup.py plan|ingest ../extraction/controller-runs/ingestion-claims-followup`
(needs the workspace claims.json; with the scan and review replies absent it reads `verdicts.json`). Next: re-quote the
3 OCR-error concepts from the scan text and re-check them (a few cents), and a better passage or reference for the 5
review holds.
