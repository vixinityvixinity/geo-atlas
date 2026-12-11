# Ingestion preparation (stage 6)

Reviewed ontology-enrichment runs become Core only through this procedure. It never writes `03_Atlas_Core/data`; the last step, the real ingestion with `08_Tools/atlas_ingest.py`, runs on the workspace only after the owner authorizes it.

```
enrichment run (03_Atlas_Core/enrichment/<run>: scope-input, candidates, review-decisions, strength-assessment)
  -> ingest_plan.py plan     gates, reserved IDs, draft inventory rows, candidate Core validated (both modes)
  -> ingest_plan.py preview  staged overlay for Atlas World -> build_world.py --staged --out -> check-preview.cjs
  -> independent review of INDEPENDENT_REVIEW_PACKET.md (ChatGPT or the owner), recorded in review-decisions.json
  -> evidence claims for new concepts (admitted claims at each new_concept locator)
  -> owner authorization -> atlas_ingest.py on the workspace with the plan's rows -> snapshot -> website build
```

## Commands (repository root)

```powershell
python -B -X utf8 08_Tools/extraction/ingest_plan.py plan --run 03_Atlas_Core/enrichment/<run>
python -B -X utf8 08_Tools/extraction/ingest_plan.py preview --run 03_Atlas_Core/enrichment/<run> --out <tmp>/staged
python -B -X utf8 04_Website/build_world.py --staged <tmp>/staged --out <tmp>/preview
$env:ATLAS_WORLD_DIST="<tmp>/preview"; $env:ATLAS_PREVIEW_STAGED="<tmp>/staged"; node 04_Website/world/check-preview.cjs
python -B -X utf8 08_Tools/extraction/ingest_plan.py backlog --out 03_Atlas_Core/ingestion/BACKLOG.md
python -B -X utf8 -m unittest discover -s 08_Tools/extraction -p "test_ingest_plan.py"
```

## Evidence claims (owner decision 2026-12-10)

Each new concept gets a textbook claim generated from its approved item (`ingest_plan.py claims --plan ... --editorial <workspace editorial-decisions-HUM-02> --out <workspace-only dir> --manifest .../claims-manifest.json`). The claim quotes source text, so `claims.json` and `verifications-draft.json` stay on the workspace; the committed manifest holds only ids, subjects and hashes. Following the C000072 precedent, a claim's subject is the nearest Core concept above the new concept. No scientific verdict is generated: the independent reviewer gives one per claim, and a claim whose item has an admitted Fact Audit correction needs a `corrected` verdict. An excerpt verification is drafted only where the editorial review recorded that the transcription matches the scan; every other quote needs a scan transcript check first (flag `quote_needs_scan_transcript`). `--transcripts` takes a reader pass's scan transcripts (workspace-only): a usable transcript replaces the OCR quote (the OCR text's hash stays in the manifest) and drafts an excerpt verification credited to the reader pass. The 2026-12-10 pilot pass (Sonnet, owner-authorized, 31 pages, about 197k subagent tokens) is provisional self-review, not independent.

## Modes and gates

`plan` evaluates two modes over the same projection. **independent** admits only records with no gate: this is what may enter production Core. **preview** also admits records whose only gates are review gates, so the reviewer sees the full projection; it is never an ingestion input. Both candidate Cores must pass `03_Atlas_Core/validate.py`.

| Gate | Cleared by |
|---|---|
| `self_review_only` | an independent reviewer (ChatGPT or the owner) accepting the case in `review-decisions.json` with `reviewer.independent: true` |
| `flagged` | the same, for cases the self-review explicitly left open |
| `relevance_unconfirmed` | confirming the relevance judgment in `strength-judgments.json` (STRENGTH_RUBRIC.md) |
| `needs_evidence_claim` | an admitted claim at the new concept's locator (03_Atlas_Core/INGESTION.md); an approved inventory item is not a claim |
| `other_scope` | that concept's own scope run |
| `endpoint_not_admitted` | its endpoints being admitted |

## Identifiers

Permanent numbers are reserved in `id-reservations.json`, append-only and deterministic (category anchors, then classes, then staged concepts, then context concepts, each by provisional id; relationships by provisional id). A reservation is not an allocation. If another branch allocates numbers first, delete nothing: re-run `plan` after rebasing, and new reservations start above the new Core maximum.

## Rollout of the remaining reviewed batches

`BACKLOG.md` lists the reviewed backlog (batches 0003-0021, as staged for Atlas World) by primary category, with cross-volume merges and nested-label pairs for the reviewer. Each further scope repeats the same steps without changing the pipeline: `enrich.py collect` (workspace, adds the scope to `SCOPES`), discovery, `enrich.py build`, review, `strength.py`, `enrich.py dry-run`, then this procedure. Batch 0022 is extracted but not editorially reviewed and stays out.

## Consolidated review packet

`ingest_plan.py packet` builds one packet for the independent reviewer: the private `REVIEW_PACKET.md` with the quote transcripts and cropped scan images (workspace only, never committed) and the public `INDEPENDENT_REVIEW_PACKET.md` with `review-decisions-template.json` (54 claims, 8 flagged ontology decisions, 45 relationship strengths). `ingest_plan.py check-review <file>` checks a returned decision file for completeness. The two partial quotations were finished from their continuation pages only (HUM-03 pdf p12 and p62).

## Backlog scopes

`enrich.py collect --scopes tourism|culture|economic|agriculture|political|population|other` plus `hints` ran for each remaining scope into `03_Atlas_Core/enrichment/backlog-<scope>/` (`scope-input.json`, `hints.json`; no source text, no model calls). `BACKLOG.md` lists them under prepared scopes. Next for each scope: one AI discovery pass, then `enrich.py build`, review, `strength.py`, `dry-run` and this procedure, started only after the pilot clears independent review.

## Claude secondary review (not independent)

When the owner cannot wait for ChatGPT, a fresh Claude reviewer without the implementation context answers the same packet. `secondary-review.json` holds its decisions and the changes applied (`applied`); `ingest_plan.py plan` then adds mode `secondary`, which admits a record only if every decision covering it is a confirm or an applied change, nothing is uncertain, each new concept's claims match the scan with verdict approved or corrected, and its parent and endpoints are admitted. Everything else is listed in `quarantine-secondary.json`. `id-mapping-secondary.json` maps provisional to reserved permanent ids (reversible; reserved, not allocated), `candidate-delta-secondary.json` holds the added Core rows, and `verdicts-secondary.json` is in `atlas_ingest.py --verdicts` shape (the OCR revision and queue ids fill on the workspace). Production mode (`independent`) still admits 0. The secondary mode is not an ingestion input until the owner authorizes it.
