# Ingestion checkpoint (2026-12-10, for a fresh small-context session)

Production Core is unchanged. Nothing is merged, ingested or deployed; no permanent ID is allocated (G000074-G000138 and R000038-R000082 are reserved only). PR 37, branch `claude/project-thread-27qfo0`. Model runs go one capped step at a time; the owner asked on 2026-12-10 for the remaining review runs to use Sonnet.

## State

| Piece | State | Where |
|---|---|---|
| Pilot (Development and Settlement) enrichment | built, Claude self-review | `03_Atlas_Core/enrichment/pilot-development-settlement/` |
| Pilot claims (54) | quotes transcribed from scans (reader pass), verdicts from the secondary review | `ingestion/pilot-development-settlement/claims-manifest.json`, `secondary-review.json`, `verdicts-secondary.json`; claim text and scan images stay on the workspace (`controller-runs/ingestion-claims-pilot/`) |
| Pilot secondary review | Claude secondary review, NOT independent ChatGPT confirmation. 53/65 nodes and 33/45 edges admitted; candidate Core 125 concepts / 70 relationships validates | `ingest_plan.py plan` mode `secondary`; `id-mapping-secondary.json`, `candidate-delta-secondary.json`, `quarantine-secondary.json` |
| Production mode | admits 0 | `INGESTION_PLAN.md` |
| Backlog scopes (161 scoped concepts, 156 outside the pilot) | discovery done by Claude (textbook and inferred tiers, no web), build, strength and dry-run exit 0, all relationships `accepted_provisional` (self-review) | `03_Atlas_Core/enrichment/backlog-<scope>/` (tourism, culture, economic, agriculture, political, population, other) |
| Backlog claims | political, population, other, economic: claims and secondary review done; agriculture: claims, plan and secondary review done (run 21, 12/12 nodes, 7/9 edges); tourism: claims, plan and secondary review done (run 24, 61/61 nodes, 53/55 edges); culture: claims, plan and secondary review done (run 25, 39/45 nodes, 29/34 edges) | `ingestion/backlog-<scope>/`; transcripts on the workspace only |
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

## Run log: fresh-session run 12 (2026-12-10, economic reader pass part 2)

PC, Claude session via Remote Control (secondary review, NOT independent ChatGPT). Branch read through the GitHub API at b419a60; Python 3.12 from `02_OCR/work/venv`; PyMuPDF 110 dpi from `01_Textbooks/OCR source set` (pdf page = page id number). 8 page images read: HUM-02 p63 (first), p23, p28, p40, p41, p50, p55, p56.
- HUM-02-p0064-x007 resolved: uncertain -> transcribed. The locator was already cross-page (`HUM-02-p0063 92; HUM-02-p0064 2,3,4`, with a continuation_ref to p63 line 92); the p63 scan's last body line is the aviation-policy relaxation sentence opening ("2555) อีกหนึ่งตัวอย่าง คือ การผ่อนปรนนโยบายการบริการด้านการบิน..."), and p64 continues it. No locator fix needed; run 11 had read only the p64 half. The sentence sits in the p63 "ข." deregulation section and supports its gloss.
- 14 new queued items read: 10 transcribed, 4 partial (HUM-02-p0028-x003 ends mid-sentence; p0040-x001 starts and ends mid-sentence; p0063-x003 ends on "เช่น"; p0063-x004 starts mid-sentence and ends inside the citation). Uncertain: 0. Number conflicts: 0. All 14 scans support their gloss.
- Economic reader totals so far: 45 items, 27 transcribed, 18 partial, 0 uncertain.
- Reader notes for the reviewer: p63-x004 is written before 2015 ("ภายใน พ.ศ. 2558 นี้ จะทำให้"), so a definition must state AEC in the past tense. p41-x001 says GNP; the FAO map legend gives only "percent", so GNP vs GDP cannot be checked from the page. p50-x003 locator interleaves the Fig 3.14 caption line, excluded from the transcript. p50-x001 merged OCR dropped "หรือตัดต่อ" (printed). p63-x003 / x004 / p64-x007 are one passage (deregulation -> AEC example -> aviation example).
- Workspace only (no source text in the repo): `08_Tools/extraction/controller-runs/ingestion-claims-economic/` transcripts.json (45), reader-run12.json (counts, remaining pages); backup of the run-11 state in `_backup-2026-12-10-run12/`. Page images in the session scratchpad only.
- Not run (pages remain): `claims --transcripts`, `plan --after-reservations`. No reservations made.
- Remaining reader queue: 12 items on 8 pages: HUM-02 p57, p65, p67, p68, p94; HUM-03 p13, p14, p34 (list in `reader-run12.json`).
- Tests: branch snapshot at b419a60, 105 run, OK (7 skipped). The PC workspace copy of `08_Tools/extraction` holds a larger suite (128 tests) with 2 failures in `test_enrich.Pilot` (saved dry-run and preview snapshots differ from regenerated ones); these do not read the economic files and do not occur on the branch: workspace drift, not a regression from this run. Not fixed here.
- About 30 tool calls. Model calls: none beyond this session's reading of 8 page images. Tokens: roughly 0.35M (estimate; no counter).

## Run log: fresh-session run 13 (2026-12-10, economic reader pass part 3 with the local checker, claims, plan)

PC, Claude session via Remote Control (secondary review, NOT independent ChatGPT). Branch snapshot b419a60 in `C:\t12\x` (only CHECKPOINT.md changed since); commit through the GitHub API; Python 3.12 from `02_OCR/work/venv`, `PYTHONUTF8=1`.
- First run with the local quote checker (`08_Tools/local_model/quote_check.py batch`, Typhoon OCR 1.5 3B, PR 39). Input: the 12 remaining items' stored merged-OCR `source_text` from the workspace `approved-inventory.json`. Result: 8 supported, 3 unclear, 1 unsupported. All 4 misses were OCR noise digits in the stored text (margin marks, a table), not wrong quotes.
- Claude read 3 scan pages only (HUM-02 p68, HUM-03 p14, p34; 110 dpi) for the 4 misses: all 4 found and support their gloss. p68-x002 retail table: every figure matches; the source is dated 2542 (1999), so brand examples (Tesco Lotus) are historical. p68-x004 ends mid-sentence (partial). p14-x006 industrial competition is a cause of LEDC rural-urban migration in the Flint and Flint list, not a standalone economic concept (bears on industrial-competition-link). p34-x004 complete.
- The 8 supported items use the stored merged OCR as transcript (`checked_by` local model, noted per row); Claude judged gloss support and completeness from the text only. p67-x004 starts mid-sentence (partial).
- Reader totals: 57 items, 37 transcribed, 20 partial, 0 uncertain. Reader pass for economic is complete.
- `plan --after-reservations <pilot> <political> <population> <other>`, `claims --transcripts`, `plan` again: 18 claims, 18 excerpt verifications drafted, flags transcript_partial 8, needs_correction_verdict 1 (ASEAN Economic Community, ENRC-HUM-02-p0063-x004; run 13 first named Global industrial shift in error), 10 ready for a verdict. Reserved G000168-G000188 (21) and R000094-R000106 (13), reserved only. Independent admits 0; preview 21 nodes / 13 edges, candidate Core validates (93 concepts, 50 relationships).
- Files: `ingestion/backlog-economic/` (claims-manifest, ingestion-plan, id-reservations, INGESTION_PLAN). Workspace only: `controller-runs/ingestion-claims-economic/` transcripts.json (57), claims.json, verifications-draft.json, reader-run13.json; backup of the run-12 state in `_backup-2026-12-10-run13/`.
- Tests: 105 run, OK (7 skipped). About 35 tool calls. Claude read 3 page images (runs 11 and 12 read 8 each). Secondary review not started (one step per run).

## Run log: fresh-session run 14 (2026-12-10, economic secondary review)

PC, Claude session via Remote Control (secondary review, NOT independent ChatGPT). Same snapshot as run 13. No page images read and no local checks needed: all 18 claims already had scan or local-checker transcripts. `ingestion/backlog-economic/secondary-review.json` written; `plan --after-reservations <pilot> <political> <population> <other>` rerun: secondary admits 15/21 nodes and 8/13 edges; candidate Core 87 concepts / 45 relationships validates; independent 0. Tests 105 OK (7 skipped).
- Claims: 17 approved, 1 corrected (AEC: established 31 Dec 2015; the textbook predates it, state in the past tense). All quotes match the scan (3 by the local checker only, noted per claim).
- Quarantined nodes (3): Consumption (consumption-evidence: one food-culture passage evidences cultural globalization, not consumption; index-only), Industrial competition (industrial-competition-link: one LEDC urbanization cause; label misleading as a standalone concept; index-only like Improved communications), Fishing (duplicate reservation: other scope reserved G000167 first; content approved; admit once under G000167 at integration, G000183 unused).
- Duplicates owned by earlier scopes, not re-admitted: Urbanization (pilot G000097), residential segregation (pilot G000115), continental shelf (other G000157); economic reservations G000186-G000188 stay unused.
- Quarantined edges (5): Consumption exemplifies globalization (endpoint), Fishing is_type_of Primary and continental shelf contributes_to Fishing (wait for Fishing), Industrial Revolution contributes_to Urbanization and residential segregation (confirmed, wait for the pilot endpoints at integration).
- Open questions settled: activity-node-type keep `concept` (an activity type is an owner vocabulary decision); weber-global-shift leave unlinked; secondary-activities-concept stage later, not now; consumption-evidence and industrial-competition-link as above. Strength-script note: Tertiary is_type_of Economic activity scores 0.35 while the parallel primary edge scores 0.8.
- About 12 tool calls.

## Run log: fresh-session run 15 (2026-12-10, tourism, culture, agriculture audits and local quote check)

PC, Claude session via Remote Control. No page images read by Claude.
- `backlog_audit.py` for tourism (119 records, 133 quotes on 29 pages; questions demand-supply-split, urban-tourism-development-heading, leisure-endpoint, air-travel-climate-change, sport-event-label, agritourism-primary-parent, tourism-forms-as-phenomenon), culture (76 records, 59 quotes on 19 pages; 10 questions incl. shia-majority-claim, caste-system-home, zionism-dispersal) and agriculture (21 records, 23 quotes on 8 pages; herding-subsistence, mixed-farming-parent, primitive-herding-label, activity-node-type) -> `ingestion/backlog-<scope>-audit.json`.
- Local checker over all 215 quotes (owner's GPU). First pass: 143 supported. Most misses were OCR noise in the stored merged-OCR quotes, so the matcher gained a deterministic noise filter (`clean_quote`: drop all-short or letter-poor lines, a line's last token of at most 2 characters, lone letters; digits inside a line are kept). Re-matched on cached OCR only (no GPU): 171 supported. Benchmark rerun on cache: all wrong-page quotes still rejected (38/38); changed numbers 26/27 caught (the one miss dropped no tokens: the bumped number occurs elsewhere on that page, an existing limit of the page-wide number check, not the filter); positives unchanged (eco 19/20, other 15/18). Filter and a thermal wrapper (`cool_batch.py`: waits for 65 C before every model call; the first batch peaked at 80 C without it) are on a separate branch/PR off main.
- Results per scope (ids, verdicts, scores; no text): `ingestion/backlog-<scope>-quote-check.json`. Tourism 104/133 supported, Claude queue 29 quotes on 21 pages. Culture 51/59, queue 8 on 6 pages. Agriculture 16/23, queue 7 on 3 pages. Pages listed in each file's `claude_pages`.
- Not run: reader pass for the queues, claims, plan. Stopped at the action cap.

## Run log: fresh-session run 16 (2026-12-10, tourism reader pass part 1)

PC, Claude session via Remote Control. No GPU used (no new local OCR; Claude read the scans). Claude read 8 page images (HUM-03 p55, 56, 57, 60, 63, 65, 66, 67; 110 dpi) plus one 220 dpi crop of table 6.1 on p65.
- 12 of the 29 queued quotes: 7 transcribed, 5 partial, 0 uncertain, 0 wrong. Every miss was checker noise, not a wrong quote: garbled OCR lines, heading numbers ('21' = 2.1), page numbers, figure labels, a table the OCR could not read (all 220 dpi figures match), and one quote that spans the page break (p65-x001: first line is the foot of p64, not read; partial).
- Partial = ends at a lead-in or mid-sentence (p55-x004, p66-x004, p67-x001, p67-x003) or starts on the previous page (p65-x001). p56-x002 skips the leisure-definition paragraph (marked [...]). p67-x003 is a 2014 forecast (21.6 million cruise passengers); p67-x005 is a commercial advert, weak evidence.
- Files: `ingestion/backlog-tourism-reader-run16.json` (ids, statuses, notes; no text). Workspace only: `controller-runs/ingestion-claims-tourism/reader-run16.json` (scan-corrected transcripts). Tourism transcripts.json not assembled yet (do it with the claims step: 104 checker-supported + all reader items).
- About 25 tool calls.

## Run log: fresh-session run 17 (2026-12-10, tourism reader pass part 2)

PC, Claude session via Remote Control. No GPU used. Claude read 8 page images (HUM-03 p68, p74, p75; HUM-04 p1-5; 110 dpi).
- 11 quotes: 8 transcribed, 3 partial, 0 wrong. Misses were OCR noise again (item letters read as 'a.'/'9.', 'markets' and 'green chic' garbled, repeated garbled lines, figure-only items).
- Partial: p75-x002 (continues on the page), HUM-04 p1-x005 (starts mid-sentence; tail of p1-x004), p5-x001 (lead-in to 4.1.1). Note for claims: fig. 6.6 caption says 2019 but the body gives the shares (air 57, road 37, water 4, rail 2 %) as UNWTO 2018 data.
- Files: `ingestion/backlog-tourism-reader-run17.json` (no text). Workspace only: `controller-runs/ingestion-claims-tourism/reader-run17.json`.
- Tourism reader totals so far: 23 of 29 queued quotes, 15 transcribed / 8 partial / 0 uncertain.
- About 15 tool calls.

## Run log: fresh-session run 18 (2026-12-10, tourism reader part 3 and agriculture reader pass)

PC, Claude session via Remote Control. No GPU used. Claude read 8 page images (HUM-04 p6, p12, p14, p15, p16; HUM-02 p3, p42, p44; 110 dpi).
- Tourism: last 6 quotes, 6 transcribed. p14-x002 (checker 'unsupported', 0.35) is the CBT hexagon diagram: white-on-colour labels the OCR missed; all match. p12-x004: stored '"7' = RT. Tourism reader pass COMPLETE: 29/29, 21 transcribed / 8 partial / 0 uncertain / 0 wrong.
- Agriculture: all 7 queued quotes, 6 transcribed / 1 partial. Reader pass COMPLETE. p44 is a two-column page with a chart: stored OCR interleaved columns and legend; transcripts rebuilt in reading order. SCIENCE FLAG (HUM-02-p0044-x002): the textbook groups Oceania with less-developed regions (Australia, New Zealand) and ranks Europe and the Americas top for machinery investment, while fig. 3.7 shows Asia's share about as large. Review before any claim uses it.
- Files: `ingestion/backlog-tourism-reader-run18.json`, `ingestion/backlog-agriculture-reader-run18.json` (no text). Workspace only: `controller-runs/ingestion-claims-<scope>/reader-run18.json`.
- About 12 tool calls.

## Run log: fresh-session run 19 (2026-12-10, culture reader pass)

PC, Claude session via Remote Control. No GPU used. Claude read 6 page images (HUM-01 p82; HUM-02 p4, p8, p10, p11, p26; 110 dpi).
- 8 quotes: 5 transcribed, 3 partial, 0 wrong. Culture reader pass COMPLETE.
- HUM-01-p0082-x005/x006: both span the page break to p83; the p82 part matches, the p83 tail (incl. the animism definition) is stored OCR only. Confirm p83 before a claim relies on the animism definition. p10-x005: checker 'unsupported' from the dot diagrams; labels match. p26-x004 starts mid-sentence.
- SCIENCE FLAG (HUM-02-p0008-x006): textbook ties jali screens to a Hindu rule for women; jali/purdah screens are normally described as Indo-Islamic (Mughal, Rajput) architecture. Review before use.
- Files: `ingestion/backlog-culture-reader-run19.json` (no text). Workspace only: `controller-runs/ingestion-claims-culture/reader-run19.json`.
- All three reader queues from run 15 are now done (tourism 29, agriculture 7, culture 8).
- About 10 tool calls.

## Run log: fresh-session run 20 (2026-12-10, agriculture claims and plan)

PC, Claude session via Remote Control. No page images read, no GPU. Snapshot `C:\t12\x` (b419a60 plus this run's outputs).
- `plan --run 03_Atlas_Core/enrichment/backlog-agriculture --after-reservations <pilot> <political> <population> <other> <economic>`, `claims --transcripts`, `plan` again.
- Workspace transcripts.json (12 rows, the 12 drafted claims): 3 from the run-18 scan read (p3-x002, p3-x005, p42-x003), 9 checker-supported with stored merged OCR as transcript (`checked_by` local model; gloss support judged by Claude from the text). 10 transcribed, 2 partial (p40-x002 ends mid-sentence after the definition; p41-x007 ends at the lead-in to the 3 subsistence types).
- Result: 12 claims, 12 excerpt verifications drafted, 10 ready for a verdict, flags transcript_partial 2. Reserved G000189-G000200 (12) and R000107-R000115 (9), reserved only. Independent admits 0; preview 12 nodes / 9 edges, candidate Core validates (84 concepts, 46 relationships). Tests 105 OK (7 skipped).
- The p44 passage (science flag: Oceania grouping, machinery ranking) is NOT among the claims; it stays flagged and unused. Edges flagged by self-review: primitive and semi-nomadic herding is_type_of livestock raising (0.35); the textbook lists them as the 3 subsistence types with mixed farming (open question herding-subsistence, for the secondary review).
- Files: `ingestion/backlog-agriculture/` (claims-manifest, ingestion-plan, id-reservations, INGESTION_PLAN). Workspace only: `controller-runs/ingestion-claims-agriculture/` transcripts.json, claims.json, verifications-draft.json, reader-run18.json.
- Standing review flags (do not assert): HUM-02-p0044-x002 (agriculture, unused), HUM-02-p0008-x006 (culture, jali attribution), HUM-01-p0082-x005/x006 (culture, animism tail on p83 not scan-checked), HUM-03-p0068-x004 (tourism, fig. 6.6 caption year 2019 vs 2018 data).
- About 12 tool calls.

## Run log: fresh-session run 21 (2026-12-10, agriculture secondary review)

PC, Claude session via Remote Control (secondary review, NOT independent ChatGPT). No page images read, no GPU.
- Re-ran `claims` with `--transcript-reviewer` so the manifest credits the real checkers (run-20 manifest said 'Claude Sonnet reader pass' for all 12; now: Claude scan read run 18 for 3, local Typhoon OCR checker run 15 for 9).
- `ingestion/backlog-agriculture/secondary-review.json` written; `plan --after-reservations <pilot> <political> <population> <other> <economic>` rerun: secondary admits 12/12 nodes and 7/9 edges; candidate Core 84 concepts / 44 relationships validates; independent 0. Tests 105 OK (7 skipped).
- Claims: 10 approved, 2 corrected. p41-x005: English label 'primitive herding' is dated; use 'nomadic herding (pastoral nomadism)', keep the Thai. p41-x007: subsistence herding wording overgeneralised (state: relies mainly on natural pasture with little capital or technology; 'no fixed area' does not hold for seminomadic herding).
- Quarantined edges (2): primitive herding and semi-nomadic herding is_type_of livestock raising: the textbook lists both under SUBSISTENCE livestock raising; retarget to TGP-dba7291eba before admitting (herding-subsistence).
- Open questions settled: mixed-farming-parent (leave unlinked: the textbook puts it under subsistence, but mixed farming in Western Europe and the US Corn Belt is commercial); primitive-herding-label (as above); activity-node-type (keep `concept`). 'agriculture' G000196 is not a duplicate of Core G000045 'Agricultural geography' (a discipline; the legacy alias 'agriculture' points to G000045, so check the alias at integration).
- About 12 tool calls.

## Run log: fresh-session run 22 (2026-12-10, tourism claims and plan)

PC, Claude session via Remote Control. No page images read, no GPU.
- `plan --run 03_Atlas_Core/enrichment/backlog-tourism --after-reservations <pilot> <political> <population> <other> <economic> <agriculture>`, `claims --transcripts --transcript-reviewer`, `plan` again.
- Workspace transcripts.json (60 rows, the 60 drafted claims): 13 from the run 16-18 scan reads, 47 checker-supported with stored merged OCR as transcript (`checked_by` local model; gloss support and completeness judged by Claude from the text). 40 transcribed, 20 partial (mid-sentence ends or lead-ins).
- Result: 60 claims, 60 excerpt verifications drafted, 40 ready for a verdict; flags transcript_partial 20, needs_correction_verdict 2 (HUM-03-p0057-x002 Tourist, HUM-03-p0058-x002 Excursionist: editorial corrections pending; decide in the secondary review). Reserved G000201-G000261 (61) and R000116-R000170 (55), reserved only. Independent admits 0; preview 61 nodes / 55 edges, candidate Core validates (133 concepts, 92 relationships). Tests 105 OK (7 skipped).
- Fig. 6.6 (HUM-03-p0068-x004, caption year) is not a claim; it stays flagged and unused.
- Files: `ingestion/backlog-tourism/` (claims-manifest, ingestion-plan, id-reservations, INGESTION_PLAN). Workspace only: `controller-runs/ingestion-claims-tourism/` transcripts.json, claims.json, verifications-draft.json, reader-run16/17/18.json.
- About 10 tool calls.

## Run log: fresh-session run 23 (2026-12-10, culture claims and plan, Sonnet)

PC, Claude Sonnet session via Remote Control. No page images read, no GPU. Snapshot `C:\t12\x`.
- `plan --after-reservations <pilot> <political> <population> <other> <economic> <agriculture> <tourism>`, `claims --transcripts --transcript-reviewer`, `plan` again.
- Workspace transcripts.json (30 rows): 4 from the run-19 scan read, 24 checker-supported with stored merged OCR as transcript (gloss support and completeness judged by Claude from the text), 2 HELD as `uncertain`.
- Result: 40 claims, 38 excerpt verifications drafted, 29 ready for a verdict; flags needs_correction_verdict 11, transcript_partial 9, quote_needs_scan_transcript 2 (the held ones). Reserved G000262-G000306 and R000171-R000204 (reserved only, no overlap). Independent admits 0; preview 45 nodes / 34 edges, candidate Core validates (117 concepts, 71 relationships). Tests 105 OK (7 skipped).
- HELD, do not assert: HUM-01-p0082-x005 and x006 (animism continuation on p83 not scan-checked). HUM-02-p0008-x006 (jali attribution) is not a claim, but the plan lists it as a duplicate item and as evidence for G000275: the secondary review must not accept it as support.
- Files: `ingestion/backlog-culture/` (claims-manifest, ingestion-plan, id-reservations, INGESTION_PLAN). Workspace only: `controller-runs/ingestion-claims-culture/` transcripts.json, claims.json, verifications-draft.json.

## Run log: fresh-session run 24 (2026-12-10, tourism secondary review, Sonnet)

PC, Claude Sonnet session via Remote Control (secondary review, NOT independent ChatGPT). 5 page images read: HUM-03 p57, p58, p65, p68; HUM-04 p6. One web search (UNWTO 2018 transport shares). Snapshot `C:\t13\x`.
- `ingestion/backlog-tourism/secondary-review.json`: 60 claims (52 approved, 8 corrected, 0 uncertain). Plan rerun with all earlier reservation files; reservations unchanged. Secondary admits 61/61 nodes and 53/55 edges; candidate Core 133 concepts / 90 relationships; independent 0.
- Tourist / excursionist: corrected from the admitted Fact Audit records HUM-03-p0057-c01 and p0058-c01 (overnight stay decides; no 24-hour threshold). Domestic tourist also corrected to require an overnight stay.
- Other corrections: mobility wording, rail generalisation, geotourism (surface agents are not crustal change), Fantasy city origin, CBT principle 3 misprint. The candidate delta may still carry the old glosses: apply the verdict findings at integration.
- Fig. 6.6: settled. Data year 2018 (UNWTO 2019 edition); caption "2019" is wrong; basis is international tourist arrivals (UNWTO air 58%, textbook 57%). Not a claim, stays unused.
- Quarantined edges (2): ENR-89a886767f (sport event node is an urban development strategy; relabel first), ENR-a73a465617 (support carries the false 2 C per decade figure).
- Open: air travel -> climate change (exercise text only, needs own evidence), leisure endpoint (use `overlaps`, not part_of), urban tourism development heading, demand/supply split.

## Run log: fresh-session run 25 (2026-12-10, culture secondary review, Sonnet)

PC, Claude Sonnet session via Remote Control (secondary review, NOT independent ChatGPT). No page images read. Snapshot `C:\t14\x`.
- `ingestion/backlog-culture/secondary-review.json`: 40 claims (22 approved, 16 corrected, 2 held). Secondary admits 39/45 nodes and 29/34 edges; candidate Core 111 concepts / 66 relationships; independent 0; reservations unchanged.
- Held nodes: animism, traditional/tribal religion (p83 tail unchecked), secularism (relabel to Irreligion), language family (evidence is about lingua francas), Culture (evidence is about Africa's colonial influence). The sixth unadmitted node is the other-scope Land use endpoint.
- Quarantined edges: Hinduism exemplifies Polytheism, Animism occurs_in Pacific culture area, and 3 with a missing endpoint.
- Jali passage HUM-02-p0008-x006 rejected as support (not in the secondary candidate delta); `ingestion-plan.json` still lists it as an inventory item, so drop it at integration.
- Corrections live in `verdicts-secondary.json`; candidate glosses may still carry the old wording: apply at integration.

## Remaining after all scopes (2026-12-10)

All 8 scopes (pilot + 7 backlog) now have a Claude secondary review. Each candidate Core was built separately on production Core: the combined candidate was built in run 26 (below).

Admitted nodes / edges: pilot 53/65, 33/45; political 4/6, 2/2; population 6/6, 0/5; other 5/15, 2/4; economic 15/21, 8/13; agriculture 12/12, 7/9; tourism 61/61, 53/55; culture 39/45, 29/34.

1. **Independent review** (ChatGPT or owner): every acceptance is Claude review; independent mode admits 0. Includes the node-type question (religions, activities) and the ontology placements.
2. **Flagged passages, do not assert:** HUM-02-p0044-x002 (Oceania grouping, machinery ranking), HUM-02-p0008-x006 (jali), HUM-01-p0082-x005/x006 (animism tail on p83), HUM-03-p0068-x004 (fig. 6.6 caption year; data are 2018), the international-organizations quote HUM-02-p0063-x006, HUM-04-p0002-x005 (false 2 C per decade).
3. **Quarantined records:** each scope's `quarantine-secondary.json` (retargets: migration -> urban growth, herding -> subsistence livestock; relabels: sport event, irreligion; open owner: Zionism / Jewish dispersal, Fishing).
4. **Integration:** apply corrected verdict wording and relabels, build one combined candidate, check the `agriculture` alias, confirm batch 0022 stays out of scope.
5. **Owner authorization** before any merge, permanent ID, write to production Core or `atlas_ingest.py` on the PC.

## Run log: fresh-session run 26 (2026-12-10, combined candidate, Sonnet)

PC, Claude Sonnet session via Remote Control. No page images, no GPU, no model calls besides this session.
- `08_Tools/extraction/combine.py` (tests in `test_combine.py`) merges the 8 secondary-reviewed scopes: **268 concepts / 181 relationships** (196 / 144 new), `validate.py` PASS, tests 109 OK (7 skipped). Output in `ingestion/combined/` (candidate-delta, id-mapping, report, REVIEW_ITEMS.md). IDs stay reserved only.
- 10 cross-scope links admitted once their endpoint was admitted. Fishing admitted once under G000167 (economic content). "primitive herding" relabelled "nomadic herding". Corrected findings attached to 36 concepts as `corrections`. Flagged passages removed as evidence from 5 records. No ID, label or alias collisions. The legacy alias `agriculture` (viewer-v01 -> G000045) coexists with the new concept G000196 "agriculture": decide at integration. R000092 is a textbook-tier link with no evidence row: check before ingestion.
- Held: 17 concepts, 17 links (`REVIEW_ITEMS.md` is the list for the independent review packet).
- Preview: `combine.py --preview <dir>` then `04_Website/build_world.py --staged <dir> --out <dist>`; built (196 nodes marked, no dangling links), not browser-tested.
- Next: independent review (ChatGPT or owner), then owner authorization before any merge, permanent ID or Core write.

## Budget rule for every run (owner, 2026-12-10)

Target under about 3M tokens per run. A session cannot read its own token counter, so use proxies: one checkpoint step at most per run, read at most about 8 page images, and stop after about 40 tool calls, whichever comes first. Then update this file, comment on PR 37 and stop. Run 3 (political review plus delegated population pass) already reached about 2.1M, so keep runs smaller than that.

## Next steps (fresh session)

1. Political: DONE (run 3). Open: Zionism type/owner and the international-organizations quote (re-read p.135 context).
2. Population: reader pass, claims, plan, secondary review DONE (run 5, 3/6 nodes, 0/5 edges); PC re-read DONE (run 6); verdicts applied DONE (run 7: 6/6 nodes, 0/5 edges, candidate Core 78/37). Open: retarget the migration edge ENR-3a6b81743f; the two good CBD/suburbanization edges wait for their other-scope endpoints; Zionism owner.
3. Other: `backlog_audit.py` DONE (run 7: 17 records, 0 clean). Reader pass DONE (runs 8-9: 12 pages, 18 items, 14 transcribed / 4 partial / 0 uncertain); claims and plan DONE (run 9: 13 claims, 12 ready, G000153-G000167 / R000090-R000093 reserved). Secondary review DONE (run 10: 5/15 nodes, 2/4 edges). Next: economic scope.
4. Economic: `backlog_audit.py` DONE (run 11: 31 records, 0 clean, 57 items / 24 pages queued). Reader pass part 1 DONE (run 11: 8 pages, 31 items, 16 transcribed / 14 partial / 1 uncertain). Part 2 DONE (run 12: 8 pages, 14 items, 10 transcribed / 4 partial / 0 uncertain; p64-x007 resolved to transcribed, locator correct; totals 45 items, 27 / 18 / 0). Part 3 DONE (run 13: local checker 8/12 supported, Claude read 3 pages for the other 4; totals 57 items, 37 / 20 / 0). Claims and plan DONE (run 13: 18 claims, 10 ready, G000168-G000188 / R000094-R000106 reserved). Secondary review DONE (run 14: 15/21 nodes, 8/13 edges; 17 approved, 1 corrected). Open at integration: Fishing owner (G000167), cross-scope edges waiting for pilot/other endpoints.
5. Audits and local quote check DONE for tourism, culture, agriculture (run 15). Tourism reader part 1 DONE (run 16: 8 pages, 12 quotes, 7 transcribed / 5 partial). Part 2 DONE (run 17: 8 pages, 11 quotes, 8 transcribed / 3 partial). Part 3 DONE (run 18): tourism reader pass COMPLETE (29/29: 21 transcribed / 8 partial). Agriculture reader pass COMPLETE (run 18: 7/7, 6 transcribed / 1 partial; science flag on HUM-02-p0044-x002). Culture reader pass COMPLETE (run 19: 8/8, 5 transcribed / 3 partial; science flag on HUM-02-p0008-x006). Agriculture claims and plan DONE (run 20: 12 claims, 10 ready, G000189-G000200 / R000107-R000115 reserved). Agriculture secondary review DONE (run 21: 12/12 nodes, 7/9 edges; 10 approved, 2 corrected; 2 herding edges quarantined for retargeting). Tourism claims and plan DONE (run 22: 60 claims, 40 ready, 20 partial, 2 need a correction verdict; G000201-G000261 / R000116-R000170 reserved). Culture claims and plan DONE (run 23). Tourism secondary review DONE (run 24: 61/61 nodes, 53/55 edges). Culture secondary review DONE (run 25); see 'Remaining after all scopes'. Superseded note: culture secondary review (reject HUM-02-p0008-x006 jali passage as support; keep the HUM-01-p0082 animism passages held). Old note for tourism, superseded: secondary review (60 claims, 61 nodes, 55 edges: may need 2 runs; open questions demand-supply-split, urban-tourism-development-heading, leisure-endpoint, air-travel-climate-change, sport-event-label, agritourism-primary-parent, tourism-forms-as-phenomenon), then culture secondary review. After that, per scope: assemble transcripts.json (checker-supported items + reader-run files), then claims and plan, then secondary review. Original plan for run 16: tourism reader pass for the 29 non-supported quotes only, 8 pages per run (21 pages: about 3 runs), stored merged OCR as the transcript where the scan confirms the wording (note the noise), checker-supported quotes go in with `checked_by` the local model; then claims and plan; then secondary review. Agriculture (3 pages) and culture (6 pages) reader passes are small enough for one run each. General order per scope: `backlog_audit.py`, then `quote_check.py batch` on the reader queue's stored source_text BEFORE any Claude scan read (only unclear/unsupported go to Claude), then claims and plan (pass all earlier reservation files, now including `backlog-economic`), then secondary review.
6. Owner authorization before any write of IDs to Core or `atlas_ingest.py` on the PC.

Commands: `08_Tools/extraction/ingest_plan.py` (`plan`, `preview --mode secondary`, `claims`, `packet`, `check-review --secondary`, `backlog`), `backlog_audit.py`, `enrich.py collect --scopes`, `strength.py`. Tests: `python -m unittest discover -s 08_Tools/extraction`.
