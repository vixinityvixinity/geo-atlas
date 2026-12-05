# Rollout 1 runbook (for a fresh, short coordinating session)

Authority: controller decision on issue #27 (comment 7440592817, 2026-12-05). Scope: at most the 30 pages in
`selection.json`. No full-corpus run, no paid API calls, no merge, no deployment, no change to Core, website,
renderer, GeoLab, audit pointer or Core relationship types, no permanent concept IDs.

Keep your own context small: run the commands, read only their output and this file. Do not read the packets,
reader outputs, source code or earlier reports unless a step fails.

Run from the workspace root. `PY` = `02_OCR\work\python\python.exe -B -X utf8`,
`PYI` (needs Pillow) = `02_OCR\work\venv\Scripts\python.exe -B -X utf8`, `X` = `08_Tools\extraction`,
`R` = `08_Tools\extraction\rollout1`.

## Reader

Agent tool, `subagent_type: "tgeo-reader"` (defined in `.claude/agents/tgeo-reader.md`: Read and Edit only,
Sonnet, no CLAUDE.md). Prompt, with absolute paths:

    Input: <input file>
    Output: <output file>

If `tgeo-reader` is not offered, stop and report that as the blocker. Do not substitute another agent type.

## 1. Smoke batch `r1-smoke` (HUM-03 pages 5-10)

1. `PYI X\pipeline.py packet R`
2. Deliberate interruption. Reader with input `R\packets\r1-smoke.txt`, output `R\reader\r1-smoke.txt`, plus:
   "This run stops early on purpose: read only lines 1-156 of the input and write only the first three PAGEs."
3. `PY X\pipeline.py status R`. It records the interruption and prints, under `resume.r1-smoke`, `read_lines`
   and `write_to`. Reader with the same input, output = `write_to`, plus: "Read only these line ranges: ...".
4. `PY X\pipeline.py build R`
5. If it lists problems: `PY X\pipeline.py retry R r1-smoke`, run a reader with the printed `read` and
   `write_to` files, then build again. At most two retry rounds.
6. `PYI X\rollout.py review R r1-smoke`, then a reader with the printed `read` and `write_to` files.
7. `PY X\rollout.py gate R r1-smoke`. It checks the validator, a byte-identical rebuild, the interruption and
   resume, and the review (at most 5% of reviewed items with a serious error, at most 1 serious omission).

This interruption is instructed, not a crash. A page cut off without its end line is covered by unit tests.

If the gate fails, do not change thresholds, tests or findings. A malformed or missing review line may be
re-run once. Otherwise stop here, publish and report.

## 2. Remaining batches `r1-b2` to `r1-b5` (only after the smoke gate passes)

`PYI X\pipeline.py packet R` (regenerates unread packets against the updated proposal registry). Run the four
extraction readers, at most two at a time. Then per batch: build, retry if needed, review, gate. If a batch
fails its gate, start no further batches.

## 3. Close

1. `PY X\pipeline.py validate R` and `PY -m unittest discover -s X -p "test_*.py"`.
2. `PY X\rollout.py costs R <this session's .jsonl>` (the newest file in
   `%USERPROFILE%\.claude\projects\C--Users-vijir-Documents-TGeo-Atlas\`). It separates input, cache write,
   cache read and output tokens for readers and coordinator. Run it as late as possible.
3. Write `R\REPORT.md` (under 80 lines): execution interface and whether `tgeo-reader` loaded, smoke result,
   gate table per batch, items and relationships, review findings, token categories per page with and without
   the coordinator (8,500 is a target, not a quality cutoff), blockers. Say that the reviewer is the same model
   family as the extractor. Proposals stay provisional; inferred relationships stay `provisional_inferred`.
4. Add one line to `CHANGELOG.md`, add `extractionRollout1` to `MANIFEST.json`, update the project memory
   `phase2-extraction.md`.
5. Publish to PR #28 (branch `claude/phase2-extraction-pilot`; `--parent` = the head given in your brief):
   `PY X\publish.py --branch claude/phase2-extraction-pilot --parent <sha> --message "<msg>" X\rollout1 X\registry X\quarantine CHANGELOG.md MANIFEST.json`
   (dry run first, then add `--push`). End the commit message with the session's usual co-author line. Then check
   that the CI gate passes and append a short section to the PR body, keeping its first two lines.
6. Post the handoff as a comment on issue #27 with `gh`, without adding a footer. No TGEO-MSG: this PC has only
   the user-authenticated CLI, which must not stand in for the Claude connector (routing work: issue #7). Do not
   add watchers or polling.

## Concern quarantine

`quarantine/quarantine.json` (rebuilt by every gate) lists assertions that are not established knowledge until
a targeted check clears them, worst educational harm first, with the relationships that rest on them.
`TECH-01-p0093-r01` is withheld; the other 13 reconciliations are editorial candidates only. The Fact Audit's 41
unresolved claims are separate and stay as they are. New untriaged entries may be ranked by adding them to
`quarantine/concern-triage.json` only if they are in the verification queue; otherwise list them in the report.
