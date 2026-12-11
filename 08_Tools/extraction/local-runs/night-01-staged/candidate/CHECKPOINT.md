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

Open before ingestion:

- Owner or reviewer go-ahead; evidence claims for each concept; Thai names of the new families unreviewed.
- Geologic eras were added as navigation families because no record names them as concepts; they are real
  concepts and may deserve to be concepts.
- The audit in `taxonomy.py` covers Core plus the PR 37 candidate. This candidate is checked by
  `clean_candidate.py check` and is not yet in `overlay.json`.
- Five children skipped a registry proposal that has no evidence (soil orders, ore deposit); see
  `parents_skipped_unevidenced_proposal`.

Rebuild without API calls (from `08_Tools/local_model`): `python clean_candidate.py check`.
