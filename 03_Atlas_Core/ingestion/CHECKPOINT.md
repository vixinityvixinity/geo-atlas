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
| Backlog claims | political, population, other: claims and secondary review done; economic, agriculture, culture, tourism: not started | `ingestion/backlog-<scope>/`; transcripts on the workspace only |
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

## Run log: fresh-session run 4 (2026-12-10, population reader pass)

Done on the PC (Claude fresh session). The PC has no git or pdftoppm: the branch was taken as a zip snapshot at 1809ecb, pages rendered with PyMuPDF at 110 dpi (same pdf page numbering), commit made through the GitHub API.
- Reader pass: 6 claims from the 7 queued items (HUM-03-p0016-x004 is a relationship item, no claim). 5 transcribed, 1 partial (HUM-01-p0084-x004: locator starts and ends mid-sentence; the gloss rests on the complete middle sentences). All 6 support their gloss; no number contradicted by its page. Transcripts on the workspace only: `08_Tools/extraction/controller-runs/ingestion-claims-population/` (transcripts.json, claims.json, verifications-draft.json).
- `claims --transcripts`: 6 drafted, 6 excerpt verifications drafted, flags transcript_partial 1, ready for a verdict 5. `plan --after-reservations <pilot> <political>`: reserved G000145-G000152, R000085-R000089 (no overlap). Independent admits 0; preview 8 nodes / 5 edges, candidate Core validates (80 concepts, 42 relationships). Gates: claim_unverified 6, self_review_only 6 nodes / 3 edges, other_scope 2, flagged 2 edges, relevance_unconfirmed 5.
- Reader notes for the reviewer: push factor (p0039) and pull factor (p0040) are CBD-decline / suburbanization factors in the textbook, not general migration push-pull, which bears on push-pull-scope and on the flagged edges ENR-0b86a9d733 and ENR-c68877f992 (factor -> Migration). Population growth (p0014) is urban growth in LEDCs; population density (HUM-02 p47) is a fishing-location factor.
- Tests: 105 run, OK (7 skipped).
- Model calls: none besides this session's own reading of 6 page images. Tokens: roughly 0.2M (estimate; no counter).

## Run log: fresh-session run 5 (2026-12-10, population secondary review)

Population secondary review done (Claude fresh session, NOT independent ChatGPT): `ingestion/backlog-population/secondary-review.json`. Plan rerun with `--after-reservations <pilot> <political>`: secondary mode admits 3/6 nodes (population growth, push factor, pull factor) and 0/5 edges, candidate Core 75 concepts / 37 relationships; independent mode 0. Scans re-read from the repo evidence images: HUM-03 p14, p39, p40 (3 images); the other 3 claims (pyramid p16, density HUM-02 p47, Jewish dispersal HUM-01 p84) have no scan in the cloud container, so they are quarantined, not approved.
- Edges (0 admitted): the two flagged push/pull -> Migration edges are quarantined. p39/p40 teach push and pull factors only for CBD decline and suburbanization (intra-urban relocation); the Migration link rests on the Lima table (p16), not scan-verified. ENR-3a6b81743f (Migration -> population growth) is quarantined: p192 says migration drives rapid URBAN growth; it does not raise total population, so retarget to an urban-population-growth / urbanization concept. The two good edges (push -> central-city decline, pull -> Suburbanization) wait for their other-scope endpoints.
- Decisions: push-pull-scope = keep the general push/pull nodes, link them only to the CBD-decline / suburbanization concepts the textbook states, not to Migration. unlinked-population-concepts = leave pyramid, density and Jewish dispersal unlinked (no endpoint staged; do not invent one). zionism-dispersal still open (no owning scope).
- Rule set: a Migration edge needs a page that states the migration context; CBD relocation is not demographic migration. An edge that changes total population needs a population-level mechanism, not a movement between places.
- To finish population: on the PC re-read p16, HUM-02 p47, HUM-01 p84 against `controller-runs/ingestion-claims-population/transcripts.json` and update the three claim verdicts; then rerun plan. Model calls: none beyond this session's 3 page images. Tokens: roughly 0.3M (estimate).

## Run log: fresh-session run 6 (2026-12-10, population PC re-read)

PC re-read of the 3 quarantined population pages (Claude session via Remote Control, PyMuPDF 110 dpi, 3 page images, ~15 tool calls; secondary review, NOT independent). No page contradicts its claim.
- HUM-03 p16 (pyramids, rural Peru / Lima): faithful; labels, brackets and migration arrows match; Lima 600,000 / 10% in 1940, about 35% today, no conflict.
- HUM-02 p47 (population density): faithful; supports the gloss only as a fishing-location factor.
- HUM-01 p84 (Jewish dispersal): partial; quote matches but starts and ends mid-sentence ("...centre of"); the full sentences between support the gloss. Recommend trimming the quote to whole sentences. Numbers (4,000 years; Israel about 40.5% of world's Jews) do not conflict.
- Workspace files updated (not in repo): `controller-runs/ingestion-claims-population/` verifications-draft.json (reviewer field), transcripts.json (note), new reread-notes-2026-12-10.json.
- Not done: `ingest_plan.py plan` was NOT rerun, so the repo population plan and secondary-review.json still show those 3 claims quarantined. The edge decisions (0/5) are unchanged by this re-read. `backlog_audit.py` on "other" was NOT run (needs the workspace editorial files, PC only). Model calls: none beyond the page reading. Tokens: roughly 0.2M (estimate).

## Run log: fresh-session run 7 (2026-12-10, population verdicts applied, other audit)

PC, Claude session via Remote Control (secondary review, NOT independent ChatGPT). Branch taken as a zip snapshot at 75425ef; commits through the GitHub API; Python 3.12 from `02_OCR/work/venv` (the system `py` 3.9 fails `enrich.dump`). No page images read.
- Population verdicts: p16 pyramids and HUM-02 p47 density (fishing-location factor only) admitted as re-read in run 6. HUM-01 p84 Jewish dispersal: quote trimmed to the whole sentences between the mid-sentence boundaries (verbatim substring of the re-read transcript, status partial -> transcribed) in the workspace `transcripts.json`; `claims --transcripts` regenerated the claim (new sha fb28ef55...; the other 5 shas unchanged; flags now none, 6/6 ready) and it is admitted. Workspace backups: `controller-runs/ingestion-claims-population/_backup-2026-12-10-run7/`. Zionism type/owner stays open (not decided by this admission).
- `plan --after-reservations <pilot> <political>`: secondary admits 6/6 new nodes and 0/5 edges (edge decisions unchanged); candidate Core 78 concepts / 37 relationships; independent 0; preview 80 / 42. Reservations unchanged (G000145-G000152, R000085-R000089). `check-review --secondary` not applicable (population has no review template).
- Other scope: `backlog_audit.py` -> `ingestion/backlog-other-audit.json`: 17 records, 0 clean, 17 flagged (17 quote flags, 16 of them quote_needs_scan_transcript, 1 needs_correction_verdict TGP-c0f28a2ba5; 1 strength_consistency ENR-3ffaa95deb); reader queue 18 items on 12 pages (HUM-02 p1, p2, p9, p40, p45, p46, p47, p49, p50, p86; HUM-03 p63, p76). Open questions: village-forms-pilot, coastal-landforms, environment-evidence, environmental-determinism-link. No reader pass.
- Tests: 105 run, OK (7 skipped). About 25 tool calls; tokens roughly 0.15M (estimate; no counter). Model calls: none beyond this session.

## Run log: fresh-session run 8 (2026-12-10, other reader pass, first half)

PC, Claude session via Remote Control (secondary review, NOT independent ChatGPT). Branch read through the GitHub API at 4e646fb; PyMuPDF 110 dpi from `01_Textbooks/OCR source set` (pdf page = page id number). 8 page images read: HUM-02 p1, p2, p9, p40, p45, p46, p47, p49.
- 12 queued items read: 9 transcribed, 3 partial (p0009-x002 and p0040-x003: locator starts mid-sentence, gloss rests on a complete sentence; p0045-x001: page opens mid-sentence, locator line 1 is the running header). Uncertain (number contradicting the quote): 0. All 12 scans support their gloss.
- Flagged, not decided: HUM-02-p0002-x003 grid village (TGP-c0f28a2ba5) needs the correction verdict; the scan does read "20th century". Walled village (p0002-x001) is in the pilot quarantine; village forms stay pilot-sourced (village-forms-pilot).
- Reader notes: p0049-x001 supports its gloss (population growth -> sustainable fishing) but whether it evidences the concept "environment" is the open question environment-evidence. p0009-x002 is a cultural-innovation passage listing land use as one effect. HUM-02 p46 page figures (capture "about +480%", aquaculture 178.5 Mt) disagree with Fig 3.9 (178 Mt is the total); they are not in any quote but must not be used as evidence.
- Workspace only (no source text in the repo): `08_Tools/extraction/controller-runs/ingestion-claims-other/` transcripts.json (12; extra keys item_id, number_conflict are ignored by `claims`), verifications-draft.json (claim_sha256 null until `claims --transcripts`), reader-run8.json. claims.json NOT generated (waits for all 12 pages).
- Remaining for run 9: HUM-02 p50, p86; HUM-03 p63, p76 (6 items: HUM-02-p0050-x004, HUM-02-p0086-x002, HUM-03-p0063-x002/x004, HUM-03-p0076-x005/x006). Append to the same transcripts.json, then `claims --transcripts`, `plan --after-reservations <pilot> <political> <population>`.
- About 20 tool calls. Model calls: none beyond this session's reading of 8 page images. Tokens: roughly 0.25M (estimate; no counter).

## Run log: fresh-session run 9 (2026-12-10, other reader pass done, claims, plan)

PC, Claude session via Remote Control (secondary review, NOT independent ChatGPT). Branch taken as a zip snapshot at cd05545; commit through the GitHub API; Python 3.12 from `02_OCR/work/venv`. 4 page images read (PyMuPDF 110 dpi): HUM-02 p50, p86; HUM-03 p63, p76.
- 6 queued items read: 5 transcribed, 1 partial (HUM-03-p0063-x002: page opens mid-sentence "...หย่อนใจ (RBD)" and the locator ends before "สายหลัก"; the gloss rests on the complete middle sentences). Uncertain: 0. All 6 scans support their gloss. Reader pass for "other" is now complete: 18 items, 14 transcribed, 4 partial, 0 uncertain.
- Reader notes: p50-x004 locator lines 79-80 are the adjacent body column, excluded; the map evidences Coal only as UK coalfield distribution. p86 environmental determinism is presented without critique (reviewer: frame as a historical theory; bears on environmental-determinism-link). p63-x002 is the same RBD passage as the pilot quarantine item. p76 sea arch / stack: the matching exercise prints no answer key; ซุ้มหินทรายฝั่ง is printed as such (likely misprint for ชายฝั่ง).
- `plan --after-reservations <pilot> <political> <population>`, then `claims --transcripts`, then `plan` again: 13 claims drafted (one per new concept; the other 5 transcripts are supporting items, not claim locators), 13 excerpt verifications drafted, flags needs_correction_verdict 1 (TGP-c0f28a2ba5 grid village), transcript_partial 1 (Land use, claim at HUM-02-p0040-x003), 12 ready for a verdict. Reserved G000153-G000167, R000090-R000093 (above population; reserved only). Independent admits 0; preview 15 nodes / 4 edges, candidate Core validates (87 concepts, 41 relationships). Gates: claim_unverified 13, self_review_only 14, other_scope 2, flagged 1, relevance_unconfirmed 4.
- Files: `ingestion/backlog-other/` (claims-manifest, ingestion-plan, id-reservations, INGESTION_PLAN). Workspace only: `controller-runs/ingestion-claims-other/` transcripts.json (18), claims.json, verifications-draft.json (regenerated by `claims`), reader-run9.json; backup of the run-8 state in `_backup-2026-12-10-run9/`.
- Tests: 105 run, OK (7 skipped). About 25 tool calls. Model calls: none beyond this session's reading of 4 page images. Tokens: roughly 0.2M (estimate; no counter).
- Next for other: secondary review (decisions in `ingestion/backlog-other/secondary-review.json`, correction verdict for TGP-c0f28a2ba5, open questions village-forms-pilot, coastal-landforms, environment-evidence, environmental-determinism-link), then `plan` for secondary mode.

## Run log: fresh-session run 10 (2026-12-10, other secondary review)

Cloud container, Claude fresh session (secondary review, NOT independent ChatGPT). No page images read; relies on the run 8-9 transcripts. `ingestion/backlog-other/secondary-review.json` written; `plan --after-reservations <pilot> <political> <population>` rerun: secondary admits 5/15 nodes (Land use, continental shelf, coast, Coal, Environmental determinism) and 2/4 edges (Land use studied_by Agricultural geography, Von Thunen associated_with Land use); candidate Core 77 concepts / 39 relationships validates; independent 0; preview 15/4. Reservations unchanged. Tests 105 OK (6 skipped).
- Finding: the 5 village nodes (round, grid, irregular cluster, walled, dispersed settlement) carry TWO reservations, pilot (G000098, G000111, G000113, G000125, G000106) and other (G000156, G000161, G000162, G000165, G000160). Decision village-forms-pilot: the pilot is the single source; the copies in "other" are quarantined as duplicates and their other-scope reservations stay unused (ids are append-only, never allocate them). Grid village correction verdict: `corrected`, same finding as the pilot (grid layouts are ancient, not a modern 20th-century form). The "other" dispersed settlement is still typed phenomenon while the pilot changed it to entity: keep the pilot version only.
- coastal-landforms: sea arch and sea stack quarantined. Concepts are real coastal erosional landforms, but the Thai labels rest on a matching exercise with no answer key (printed ซุ้มหินทรายฝั่ง, likely misprint) and are unconfirmed; needs a Thai term check, then placement under coast.
- environment-evidence: Environment quarantined (one fishing passage, no link); recommend index-only until more passages support it.
- environmental-determinism-link: admitted unlinked on purpose (no development-inequality endpoint staged); the definition must frame it as a historical, largely rejected theory.
- Edges: Innovation modulates Land use and continental shelf contributes_to Fishing are confirmed but wait for their other-scope endpoints (Innovation G000166, Fishing G000167).
- Rule set: a node already reserved by an earlier scope is quarantined in the later scope as a duplicate, not re-admitted.
- About 12 tool calls, no model calls, tokens roughly 0.15M (estimate).

## Run log: fresh-session run 11 (2026-12-10, economic audit, reader pass part 1)

PC, Claude session via Remote Control (secondary review, NOT independent ChatGPT). Branch taken as a zip snapshot at 4ba0cf1 (extracted to a short path: the full repo path hits the Windows 260-char limit); commit through the GitHub API; Python 3.12 from `02_OCR/work/venv`. Set `PYTHONUTF8=1` for the tests (without it two `test_ingest_plan` tests fail on cp1252 decoding in `validate.py`; not a code regression).
- `backlog_audit.py` for economic -> `ingestion/backlog-economic-audit.json`: 31 records, 0 clean, 31 flagged; reader queue 57 items on 24 pages; open questions activity-node-type, weber-global-shift, industrial-competition-link, secondary-activities-concept, consumption-evidence.
- Reader pass, 8 page images (PyMuPDF 110 dpi), chosen by item density: HUM-02 p11, p12, p46, p52, p53, p54, p64, p66. 31 of 57 items read: 16 transcribed, 14 partial (locator starts or ends mid-sentence; gloss rests on complete sentences), 1 uncertain. 30 support their gloss.
- Uncertain: HUM-02-p0064-x007 (deregulation). The locator's first OCR line (the aviation-policy relaxation sentence, which carries the gloss) is not on the p64 scan; the page opens mid-sentence. It must be the bottom of p63 (already queued): re-read p63 and fix the locator page before any verdict.
- Reader notes for the reviewer: p53-x004 (Global industrial shift, needs_correction_verdict): the textbook names Southern Europe and Latin America for post-1960 low-wage growth and lists Japan among 1970-80s expansion. p12-x001 is food/consumer culture as globalization (bears on consumption-evidence). p54-x005 evidences organisational change only indirectly. p66 supply-chain stage items are one run-on side note, so all stage quotes are partial; the diagram spans demand chain management over the whole chain while the text gives it to stage 3. p46 numbers outside the quotes (+480%, 178.5 Mt) still disagree (see run 8); not evidence. p12-x003 sixth photo caption is illegible in print.
- Workspace only (no source text in the repo): `08_Tools/extraction/controller-runs/ingestion-claims-economic/` transcripts.json (31), reader-run11.json (counts, remaining pages). Page images in the session scratchpad only.
- Not run (pages remain): `ingest_plan.py claims --transcripts` and `plan --after-reservations`. No claims-manifest or plan for economic yet; no reservations made.
- Remaining reader queue: 26 items on 16 pages: HUM-02 p23, p28, p40, p41, p50, p55, p56, p57, p63, p65, p67, p68, p94; HUM-03 p13, p14, p34 (list per page in `reader-run11.json` and in the audit's `reader_queue`).
- Tests: 105 run, OK (7 skipped). About 30 tool calls. Model calls: none beyond this session's reading of 8 page images. Tokens: roughly 0.35M (estimate; no counter).

## Budget rule for every run (owner, 2026-12-10)

Target under about 3M tokens per run. A session cannot read its own token counter, so use proxies: one checkpoint step at most per run, read at most about 8 page images, and stop after about 40 tool calls, whichever comes first. Then update this file, comment on PR 37 and stop. Run 3 (political review plus delegated population pass) already reached about 2.1M, so keep runs smaller than that.

## Next steps (fresh session)

1. Political: DONE (run 3). Open: Zionism type/owner and the international-organizations quote (re-read p.135 context).
2. Population: reader pass, claims, plan, secondary review DONE (run 5, 3/6 nodes, 0/5 edges); PC re-read DONE (run 6); verdicts applied DONE (run 7: 6/6 nodes, 0/5 edges, candidate Core 78/37). Open: retarget the migration edge ENR-3a6b81743f; the two good CBD/suburbanization edges wait for their other-scope endpoints; Zionism owner.
3. Other: `backlog_audit.py` DONE (run 7: 17 records, 0 clean). Reader pass DONE (runs 8-9: 12 pages, 18 items, 14 transcribed / 4 partial / 0 uncertain); claims and plan DONE (run 9: 13 claims, 12 ready, G000153-G000167 / R000090-R000093 reserved). Secondary review DONE (run 10: 5/15 nodes, 2/4 edges). Next: economic scope.
4. Economic: `backlog_audit.py` DONE (run 11: 31 records, 0 clean, 57 items / 24 pages queued). Reader pass part 1 DONE (run 11: 8 pages, 31 items, 16 transcribed / 14 partial / 1 uncertain). Next (two runs at 8 pages each): read the remaining 16 pages (26 items; start with HUM-02 p63 to resolve p64-x007), append to the same workspace transcripts.json, then `claims --transcripts` and `plan --after-reservations <pilot> <political> <population> <other>`. Then agriculture, culture, tourism (pass all earlier reservation files to `plan`).
5. Owner authorization before any write of IDs to Core or `atlas_ingest.py` on the PC.

Commands: `08_Tools/extraction/ingest_plan.py` (`plan`, `preview --mode secondary`, `claims`, `packet`, `check-review --secondary`, `backlog`), `backlog_audit.py`, `enrich.py collect --scopes`, `strength.py`. Tests: `python -m unittest discover -s 08_Tools/extraction`.
