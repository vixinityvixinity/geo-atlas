# Night-01 prose candidate: checkpoint (2026-12-11)

State: all 16 batches classified (owner approved the 15 remaining ones). Candidate only: nothing is ingested,
no permanent ID is reserved or allocated.

- Input: 2,399 records reviewed `accept` or `fix` (all 15 prose chunks). The 42 `source_only` and the 650
  table and figure records are left out.
- 121 records matched a known concept by label; Sonnet 5.5 classified the other 2,278.
- `candidate-delta.json`: 542 new concept names from Sonnet, 696 candidate concepts with the proposals that
  gained evidence, 101 further concepts that only gain evidence, 4 records source-only, none undecided.
- Spend: 20 calls, $0.84 ($0.25 tuning batch 08, $0.59 for the other 15 batches).
- Parser repairs on saved replies, no new call: a record filed on a navigation family goes to the concept
  above it (`via_family`); a parent written last on an N line is moved into place.
- Matching used the PC copy of Core, which lags main by `G000073` (Von Thünen's land-use model). Check for
  a duplicate of it before ingestion.

For review before ingestion:

- `report.json` lists 14 parents with more than 10 children (Remote sensing 45, Geology 36, Meteorology 27).
- Near-duplicates: Resources / Natural resource; Recyclable resource / Recyclable natural resource; Natural
  resource management / Resource management.
- Seen slips: "Ore deposit" under "Reservoir rock"; "OPEC" under "Petroleum".
- Not run: taxonomy audit (`00_Master/TAXONOMY.md`), Core validation, evidence claims.

Rebuild without API calls (from `08_Tools/local_model`): `python build_candidate.py assemble`.
