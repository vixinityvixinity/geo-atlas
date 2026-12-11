# Night-01 prose candidate: checkpoint (2026-12-11, after taxonomy cleanup)

State: cleaned candidate in `candidate-clean.json`. Candidate only: nothing is ingested, no permanent ID is
reserved or allocated.

- `candidate-delta.json` (unchanged): 696 candidate concepts from 2,399 reviewed records, $0.84.
- `candidate-clean.json`: 682 concepts and 15 new navigation families. 6 duplicates merged, 8 non-concepts
  folded into their parents, parents changed for wrong placement or grouping, 7 moves of settled entries
  listed in `moves_of_settled_entries`. Evidence is conserved.
- `clean-report.json`: no parent over 10 (was 14), no cycle, unplaced concept, missing parent, bad type or
  duplicate new label. 10 parents have 9 or 10 children and 56 have one.
- Cleanup spend: 3 Sonnet calls, $0.32. Replies in `cleanup/`; hand corrections in `cleanup/manual.json`.
- Validation: `validate.py` passes on Core; `taxonomy.py audit --check` and its 8 tests pass; 14 tests pass in
  `08_Tools/local_model`. `03_Atlas_Core/test_core.py` has 2 failures that this branch does not cause: it
  still expects 71 concepts and 1 coverage row.

All placements are model output with a spot check of the moves, not a scientific review.

## Evidence claims and Thai names (2026-12-11, later run)

- `candidate_claims.py` drafted 682 claims, one per new concept (no model calls). Text is workspace only
  (`08_Tools/extraction/controller-runs/ingestion-claims-night01/claims.json`); `claims-manifest.json` has ids,
  subjects, flags and hashes. No claim is admitted: all 682 quotes are unverified OCR
  (`quote_needs_scan_transcript`), none has a scientific verdict, 123 need a correction verdict, 226 rest on a
  record that does not name the concept by that label, 1 has a number mismatch. The local quote checker uses the
  same OCR engine that produced these quotes, so it would not be an independent check.
- Family Thai names: 5 of 15 changed in `cleanup/manual.json`. Claude judgment plus a short web check (FAO
  AGROVOC for the era form); not confirmed against Royal Institute dictionaries.
- Concept Thai names come from the textbook records and were not reviewed. At least one looks like an OCR or
  print error ("Iron catastrophe").
- `test_core.py` expectations updated to the current Core (72 concepts, 9 coverage rows).

## Scan check of the claims (2026-12-11, owner approved, `scan_check.py`, Sonnet 5.5, $1.46 of a $3 cap)

- 679 of 682 checked against the rendered pages (3 reply lines unusable, left unchecked).
- Quote: 521 exact, 16 minor slips, 142 differ. Support for the statement: 464 yes, 207 partly, 8 no.
- 377 claims are exact and supported and have a drafted excerpt verification (workspace); 213 of them carry no
  other flag. Reviewer notes are in `controller-runs/ingestion-claims-night01/scan-check/` (workspace only).
- A model check of transcription and support, not independent and not a scientific verdict. Nothing is admitted.

## Ingestion (2026-12-11, owner authorized, `ingest_night01.py`)

- Claude Sonnet reviewed the 213 claims with no flag ($0.16): 173 passed, 40 held (21 science, 8 scope, 5 type,
  4 name, 3 place). 172 ingested (one duplicate name): G000307-G000478 with one claim each (C000073 onward).
  Numbers start above every reservation of other runs. `ingestion-record.json` maps ids, lists holds, and says how
  to roll back. Review is not independent and each record says so. 52 Thai names were proposed by the review
  (`label_th_status: claude_proposed_unverified`). Quotes stay on the workspace.
- A concept whose parent was not ingested hangs under its nearest ancestor in Core, so the 15 families are not in
  Core. Two parents now have more than 10 children (Integrated geography 19, Geology 12).
- Core, website data and both local builds updated. Not deployed, not merged.
- The pilot snapshot tests now read `08_Tools/extraction/fixtures/core-before-night01`; taxonomy audit regenerated.

Open after ingestion:

- 510 candidate concepts remain: 40 held by the review, 469 not clean at the scan check, 1 duplicate.

Earlier list, before ingestion:

- Owner go-ahead, and how to treat the unverified claims. No Core write and no permanent ID until then.
- Geologic eras were added as navigation families because no record names them as concepts; they are real
  concepts and may deserve to be concepts.
- The audit in `taxonomy.py` covers Core plus the PR 37 candidate. This candidate is checked by
  `clean_candidate.py check` and is not yet in `overlay.json`.
- Five children skipped a registry proposal that has no evidence (soil orders, ore deposit); see
  `parents_skipped_unevidenced_proposal`.

Rebuild without API calls (from `08_Tools/local_model`): `python clean_candidate.py check`.

Resolution pass (2026-12-11, `resolve_held.py`, $2.77): all 37 batches run. 272 ingested, 38 source only, 107 rejected, 93 held; see `resolution-record.json`.

Second pass on the 93 held (2026-12-11, `settle_held.py`, $0.51): 35 ingested, 18 source only, 15 rejected, 2 duplicates, 23 held; see `settlement-record.json`.
