# Night-01 prose candidate: checkpoint (2026-12-11)

State: matching done; paid classification run for batch 08 only (1 of 16). The rest waits for the owner's go.
Nothing is ingested, no permanent ID is reserved or allocated.

- Input: 2,399 records reviewed `accept` or `fix` (all 15 prose chunks). The 42 `source_only` and the 650
  table and figure records are left out.
- `match.json`: 121 records matched one known concept by label, none ambiguous, 2,278 unmatched.
- Batch 08 (150 records): 44 new concepts, 106 attached. `candidate-delta.json` and `report.json` are partial:
  2,128 records are still `undecided`.
- Spend: 5 Sonnet 5.5 calls on batch 08 while tuning the prompt, $0.25. The last, current-prompt call cost
  $0.057. Estimate for the other 15 batches: about $0.70.
- Known slips in batch 08, for review: "Ore deposit" under "Reservoir rock"; "OPEC" under "Petroleum".

Resume (from `08_Tools/local_model`, with `ANTHROPIC_API_KEY` in the process, never printed):

```
python build_candidate.py classify all
python build_candidate.py assemble
```

The PC copy of Core lags main by concept G000073. Set `TGEO_CORE_DATA` to a copy of main's
`03_Atlas_Core/data` before running.

After the full run: check parents with more than 10 children, merge near-duplicate new concepts, and run the
taxonomy audit (`00_Master/TAXONOMY.md`) before any ingestion.
