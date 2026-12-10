# Ingestion checkpoint (2026-12-10, for a fresh small-context session)

Production Core is unchanged. Nothing is merged, ingested or deployed; no permanent ID is allocated (G000074-G000138 and R000038-R000082 are reserved only). PR 37, branch `claude/project-thread-27qfo0`. Model runs are stopped at the owner's request until the token plan below is approved.

## State

| Piece | State | Where |
|---|---|---|
| Pilot (Development and Settlement) enrichment | built, Claude self-review | `03_Atlas_Core/enrichment/pilot-development-settlement/` |
| Pilot claims (54) | quotes transcribed from scans (reader pass), verdicts from the secondary review | `ingestion/pilot-development-settlement/claims-manifest.json`, `secondary-review.json`, `verdicts-secondary.json`; claim text and scan images stay on the workspace (`controller-runs/ingestion-claims-pilot/`) |
| Pilot secondary review | Claude secondary review, NOT independent ChatGPT confirmation. 53/65 nodes and 33/45 edges admitted; candidate Core 125 concepts / 70 relationships validates | `ingest_plan.py plan` mode `secondary`; `id-mapping-secondary.json`, `candidate-delta-secondary.json`, `quarantine-secondary.json` |
| Production mode | admits 0 | `INGESTION_PLAN.md` |
| Backlog scopes (161 scoped concepts, 156 outside the pilot) | discovery done by Claude (textbook and inferred tiers, no web), build, strength and dry-run exit 0, all relationships `accepted_provisional` (self-review) | `03_Atlas_Core/enrichment/backlog-<scope>/` (tourism, culture, economic, agriculture, political, population, other) |
| Backlog claims | NOT started: no scan transcripts, no claims, no secondary review | needs `ingest_plan.py claims` per scope, then reader pass and secondary review |
| Batch 0022 | extracted, not editorially reviewed, out of scope | |

Backlog counts (relationships / classes / cases / flagged / unresolved): tourism 23/1/43/9/8, culture 16/4/33/8/11, economic 3/0/16/2/6, agriculture 5/0/12/2/5, political 1/0/7/0/5, population 3/0/8/2/4, other 1/0/6/1/5.

## Open uncertainties to review once (consolidated)

Per-scope `candidates.json` `unresolved` lists and `review-decisions.json` flagged confirmations hold them. Recurring themes: no node type for human activities, practices and religions (typed `concept` or `phenomenon`, conditional); Zionism / Jewish dispersal owned by no scope; dated label "primitive herding"; pilot village forms reused by the "other" scope (treat the pilot as the single source); every acceptance is Claude self-review.
Pilot quarantine: peak land value intersection (Thai term and quote), threshold population (Thai term), Pattaya recreational business district (quote starts mid-sentence), walled village and classical theory (claims uncertain), urbanization curve link (needs retarget to development country groups).

## Next steps (fresh session)

1. Owner approves the token plan (see the thread report).
2. Per backlog scope: `ingest_plan.py claims` (deterministic) from the PC editorial files, deterministic scan matching, then only the unmatched passages go to a bounded reader pass.
3. `ingest_plan.py plan` per scope with a `secondary-review.json` from a bounded reviewer; build the candidate; run the preview checks.
4. Owner authorization before any write of IDs to Core or `atlas_ingest.py` on the PC.

Commands: `08_Tools/extraction/ingest_plan.py` (`plan`, `preview --mode secondary`, `claims`, `packet`, `check-review --secondary`, `backlog`), `enrich.py collect --scopes`, `strength.py`. Tests: `python -m unittest discover -s 08_Tools/extraction`.
