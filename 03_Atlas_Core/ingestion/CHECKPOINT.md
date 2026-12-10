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

## Run log: fresh-session trial 1 (2026-12-10, scope political)

`08_Tools/extraction/backlog_audit.py` (new, tested, no model calls): quote check by locator against the reconstruction lines (line set, per-line flags, agreement >= 0.95, text sanity, editorial scan-check wording), placement and type rules, strength recomputed from `strength.py` levels, and a filter. Output `03_Atlas_Core/ingestion/backlog-political-audit.json` (ids, flags, hashes; no source text). Needs the workspace editorial files (`controller-runs/editorial-decisions-HUM-02`), read-only.

Result for political (8 records: 6 staged concepts + 2 edges): placement 0 flags, type 0 flags, strength 0 flags. Quote: 0 clean. 6 items on 3 pages (HUM-01 p85, HUM-02 p63, p89) have only a "gloss and citation match" editorial check, so they need a scan transcript; 2 records only need a correction verdict (Fact Audit). Reader queue: `reader_queue` in the audit file. Model calls this run: 0. Tokens this session: roughly 0.25M (estimate; the harness gives no counter) vs about 2.3M for the pilot's agent work.
Limit found: the scripts cannot confirm a transcription without the scan, so the reader pass for those 6 items stays. Placement and type rules only catch structure errors; they do not replace the owner/ChatGPT ontology review.

## Run log: fresh-session trial 2 (2026-12-10, scopes political, population)

Political: reader pass done on the 6 queued items (3 pages, rendered from the textbook PDFs at 110 dpi, pdf page = the number in the page id; PDFs staged from `01_Textbooks/OCR source set`). Transcripts on the workspace only: project files `ingestion-claims-political/` (claims.json, transcripts.json, verifications-draft.json); copy to `controller-runs/ingestion-claims-political/`. Read results: 3 transcribed, 3 partial (locator's first line starts mid-sentence; the gloss rests on the following sentence). OCR errors seen, none changing meaning: dropped tone mark (ถินฐาน), `[EU]` read as `[ธบ]`, `up 349%` is `up 34%`, `ประะกอบ`. All 14 map value triples on HUM-02 p63 agree with the OCR after that fix.
`ingest_plan.py claims` then `plan` for political: 6 claims drafted, flags transcript_partial 3, needs_correction_verdict 1, ready for a verdict 3. Independent mode admits 0; preview 6 nodes / 2 edges, candidate Core validates (78 concepts, 39 relationships). Files: `ingestion/backlog-political/` (claims-manifest, ingestion-plan, id-reservations, INGESTION_PLAN).
Population: `backlog_audit.py` run, output `ingestion/backlog-population-audit.json`: 11 records, 0 clean, placement/type/strength 0 flags; 7 items on 6 pages need a reader pass: HUM-01 p84, HUM-02 p47, HUM-03 p14, p16, p39, p40 (`reader_queue`). Open questions listed there: unlinked-population-concepts, zionism-dispersal, push-pull-scope. No reader pass or claims for population yet.
Model calls: none besides this session's own page reading (3 page images). Tokens this session: roughly 0.35M (estimate; no counter).

Rules and decisions made this run (keep):
- Reserved IDs: scope runs reserve independently above Core, so they collided with the pilot (G000074...). Fixed with `ingest_plan.py plan --after-reservations <other id-reservations.json ...>`; political now holds G000139-G000144 and R000083-R000084 (still reserved only). Every later scope must pass all earlier scopes' reservation files, in this order: pilot, political, population, then the rest. A test checks pilot and political do not overlap.
- Transcript status: `transcribed` when the transcript is a complete passage that covers the gloss; `partial` when the locator starts mid-sentence or ends before the sentence does. Partial is a flag for the secondary reviewer, not a quarantine.
- Scan source: render with `pdftoppm -f <pdf page> -l <pdf page> -r 110 -jpeg`; page id `HUM-0N-pNNNN` is volume N, pdf page NNNN. Editorial files are in `08_Tools/extraction/controller-runs/editorial-decisions-HUM-02` on the PC (the earlier `controller-runs/editorial-decisions-HUM-02` path was wrong); stage `approved-inventory.json` and `item-decisions.json` only.

## Run log: fresh-session run 3 (2026-12-10, political secondary review)

Political secondary review done (Claude fresh session, NOT independent ChatGPT): `ingestion/backlog-political/secondary-review.json`. Plan rerun with `--after-reservations <pilot>`: secondary mode admits 4/6 nodes and 2/2 edges, candidate Core 76 concepts / 39 relationships validates; independent mode still 0. Files: `id-mapping-secondary.json`, `candidate-delta-secondary.json`, `verdicts-secondary.json`, `quarantine-secondary.json`.
- Corrected verdict: ENRC-HUM-02-p0089-x006 (new imperialism dated c.1873-1914, Britannica) from the admitted Fact Audit record HUM-02-p0089-c01; the quote's first sentence is scan-verified there, the Industrial Revolution sentences were not re-read from a scan.
- Quarantined: Zionism (type held; no scope owns the Jewish dispersal cluster) and international organizations. The latter's only quote (HUM-02-p0063-x006) begins "this continent imports about 2 in 3 of world imports" while the same page's map gives Europe 38% of world imports: a numeric fragment the textbook contradicts, needs the scan re-read for context before admission.
- Rule set: a quote fragment containing a number that the same page contradicts makes the claim uncertain, even if the gloss rests on a later sentence.
- Population reader pass cannot run in the cloud container: the textbook PDFs and the editorial directory (needed by `ingest_plan.py claims`) are on the PC only; the repo evidence images cover only HUM-03 p14, p39, p40 of the 6 pages.

## Next steps (fresh session)

1. Political: DONE (run 3). Open: Zionism type/owner and the international-organizations quote (re-read p.135 context).
2. Population: reader pass on the 7 items (6 pages) with the procedure above, then `ingest_plan.py claims --transcripts` and `plan --after-reservations <pilot> <political>`.
3. Then the same for the next smallest scope: other (1 relationship, 6 cases), economic, agriculture, culture, tourism.
4. Owner authorization before any write of IDs to Core or `atlas_ingest.py` on the PC.

Commands: `08_Tools/extraction/ingest_plan.py` (`plan`, `preview --mode secondary`, `claims`, `packet`, `check-review --secondary`, `backlog`), `backlog_audit.py`, `enrich.py collect --scopes`, `strength.py`. Tests: `python -m unittest discover -s 08_Tools/extraction`.
