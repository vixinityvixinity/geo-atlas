# 08_Tools/verification: deterministic checks for TGeo Atlas

These tools answer structural questions with fixed rules, so no AI reasoning is needed to know whether Core data, copies, builds and ingestion runs are consistent. They make no scientific judgements, change no geographic content, do not touch the website design and do not develop GeoLab. They only read the workspace; builds and ingestion runs happen in temporary copies.

Requirements: Python 3.9 or later, standard library only. Node.js is optional and only re-runs the GeoLab `integrate.cjs` check.

## Quick start

From the workspace root (`Documents\TGeo Atlas`), with the bundled Python:

```powershell
& 02_OCR/work/python/python.exe -B -X utf8 08_Tools/verification/run_tests.py
& 02_OCR/work/python/python.exe -B -X utf8 08_Tools/verification/tgeo.py all --gate
```

The first runs the unit tests and the workspace gate. The second prints every finding and fails on any error or on a warning that is not in `tests/workspace-baseline.json`. Any Python 3.9+ works in place of the bundled one. Keep `-X utf8` on Windows so Thai text reads correctly.

Exit code 0 means pass, 1 means findings, 2 means bad usage. `--json` gives machine-readable output, `--strict` fails on any warning, and `-v` also prints informational findings such as reproducible builds.

## Commands

| Command | What it checks |
|---|---|
| `tgeo.py check` | Core data: schema, duplicates, references, traceability and coverage. Narrow with `--only schema,duplicates,references,traceability,coverage`. |
| `tgeo.py coverage` | Pages per source declared in Core coverage and cited by evidence. OCR page coverage stays in `atlas_ingest.py`'s `page_coverage` report. |
| `tgeo.py ingest-idempotence -- <atlas_ingest inputs>` | Runs `08_Tools/atlas_ingest.py` twice against a throwaway SQLite state and snapshot folder and fails if the second run changes the report, any database row or the snapshot. `--from-state 08_Tools/atlas-ingestion.sqlite` starts from a copy of the real state, which is never modified. |
| `tgeo.py rebuild` | Runs every `build.py` (loose and inside ZIPs, including `04_Website`, `05_Renderer` and the archives) and the GeoLab `work/integrate.cjs` in temporary copies. Every file the build rewrites must come out byte-identical. |
| `tgeo.py copies` | Compares the copies listed in `tgeo_tools/copies.json`: the Core data in `03_Atlas_Core`, `05_Renderer` and `04_Website`, the two Core validators, and the three Dune Wind Lab bundles. |
| `tgeo.py hashes` | Verifies SHA-256 values recorded in Markdown manifest tables and in JSON manifests with `path` and `sha256`. |
| `tgeo.py simulations` | Validates each `simulation-assets.json` against its `$schema`, checks entry files and resolves concept references through Core aliases. |
| `tgeo.py viewer` | Parses legacy viewer `const data=[...]` arrays and checks parents, links and Core alias coverage. |
| `tgeo.py all [--gate]` | Everything except `ingest-idempotence`, which needs your OCR inputs. |
| `tgeo.py baseline` | Accepts the current warnings into `tests/workspace-baseline.json`. Refused while errors remain. |

The workspace root is the nearest folder above the tool that holds `MANIFEST.json`. Core is read from `MANIFEST.json` `entries.core`, and the other loose Core copies are checked for errors too. `01_Textbooks`, `02_OCR`, `08_Tools/atlas-snapshots`, `.openai` and `node_modules` are never scanned. Override with `--workspace` and `--core <folder|manifest.json|zip>`.

Example idempotence run for the completed local batch and the supported factual-audit claims:

```powershell
& 02_OCR/work/python/python.exe -B -X utf8 08_Tools/verification/tgeo.py ingest-idempotence -- --claims 08_Tools/factual-audit-supported-2026-12-02.review.json
```

Pass any `atlas_ingest.py` inputs after `--` except `--state`, `--snapshot-dir`, `--dry-run`, `--activate` and `--select-version`, which the check sets itself.

## The rules

**Schema** (`tgeo_tools/schemas/core-0.2.schema.json`): required fields and types, ID patterns (`G000000`, `R000000`, `C000000`, `V000000`, `cat-`, `cluster-`), visibility values, page numbers of 1 or more. Relationship `strength` and concept `exam_relevance` are optional scores from 0 to 1, and null means unassessed, as in `03_Atlas_Core/INGESTION.md`.

**Duplicates**: repeated IDs, aliases, memberships, navigation edges, spatial placements, layout rows and coverage rows are errors. Different concepts sharing a label or alias after normalization are warnings (`possible-duplicate-concept`). Normalization is NFKC, case-folded, without spaces or punctuation, and keeps Thai vowel and tone marks. Repeated relationships (either direction for symmetric types) and repeated claim statements are warnings.

**References**: every referenced ID exists; vocabulary terms are declared; category, navigation and cluster hierarchies are acyclic (the cycle is printed); each concept has exactly one primary category and one spatial cluster; `verified` visibility needs `verified` scientific status; claims marked `exclude_until_review` never appear as verified edges; an `external_pending` asset carries no file, and any other asset file exists; legacy asset targets resolve to an attached node. Concepts nothing refers to are warnings.

**Traceability**: records with origin `source`, every claim, and anything marked verified carry evidence. Evidence names a known source, a page inside the PDF, and the printed page recorded in coverage. Evidence outside declared coverage is a warning.

**Coverage**: coverage pages lie inside the PDF and printed and PDF page lists have equal length.

**Copies**: files in a copy group must match, ignoring line endings. Allowed differences are listed per group under `expected_differences` with a reason.

## For other agents

- Before handing work over, run `run_tests.py`. A failure names the check, the code and the record.
- Codes are stable. Match on `check/code`, not message text, when scripting against `--json` output.
- If a warning is expected and accepted, run `tgeo.py baseline` and keep the updated baseline with your change, so the acceptance is visible.
- After changing ingestion inputs or `atlas_ingest.py`, run `ingest-idempotence` with those inputs.
- The tools write only `tests/workspace-baseline.json`, and only when you run `baseline`.

## Layout

```
08_Tools/verification/
  tgeo.py                 command line entry point
  run_tests.py            test runner (--unit skips the workspace gate)
  CHANGELOG.md            changes to these tools
  tgeo_tools/             core_checks, artifacts, ingest_idempotence, workspace, loader, report, jsonschema_lite
  tgeo_tools/schemas/     Core 0.2 record schema
  tgeo_tools/copies.json  copy groups to compare
  tests/                  unit tests, fixtures/core_min, workspace gate and baseline
```

## Role-addressed messages (`route`)

`tgeo.py route --role <role> --event comment.json [--history comments.json]` decides what a worker does with one GitHub comment: ignore, record a receipt, or handle (after a reaction claim with HTTP 201). No network and no writes. Roles and wake mechanisms are in `tgeo_tools/roles.json`; the format and rules are in `ROUTING.md`. Tests: `tests/test_routing.py`.
