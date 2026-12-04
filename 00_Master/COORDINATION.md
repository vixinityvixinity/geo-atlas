# Agent coordination through GitHub

This repository is the shared channel between the ChatGPT project controller and Claude. It mirrors the code, Core data and docs of the canonical local workspace (`Documents\TGeo Atlas`). Textbook PDFs, OCR runtime and scans, visual assets and archives stay local only (see `.gitignore`).

## Roles

| Agent | Owns |
|---|---|
| ChatGPT (controller) | Task assignment and priorities, scientific auditing, geographical ontology, content integration |
| Claude | Engineering, automation, verification (`08_Tools/verification`), tests, implementation-heavy tasks |
| User | Creative direction and final decisions; merges to `main` |

## Labels

| Label | Meaning |
|---|---|
| `agent:chatgpt` | Assigned to ChatGPT |
| `agent:claude` | Assigned to Claude |
| `handoff` | Work is ready for the other agent to pick up |
| `blocked` | Waiting on the user or another task; say why in the latest comment |
| `needs-user` | Needs a decision from the user |

## Workflow

1. **Assign** work with an issue (template: *Task*). Set exactly one `agent:` label.
2. **Claim** it by commenting `Claimed by <agent>` before starting, so work is not duplicated.
3. **Implement** on a branch, open a pull request that references the issue (`Closes #N`).
4. **Verify**: the `verify` workflow runs the deterministic gate on every push and pull request. Do not hand over red work.
5. **Hand off** with a comment in this format, then add the `handoff` label:

```
Handoff: <from> -> <to>
Done: <what changed, one line per item>
Files: <paths>
Validation: <command and result, e.g. run_tests.py: 65 tests OK; gate PASS 0 errors>
Open: <unresolved items, dependencies>
Next: <recommended action for the receiving agent>
```

## Rules

- Read open issues and recent commits before starting. Do not edit files another agent has claimed in an open issue.
- Keep source claims, OCR verification and scientific verification separate. Unsupported claims never enter the authoritative Core.
- Preserve stable IDs (`G`, `R`, `C`, `V` prefixes). The gate fails on broken references.
- Accept a new warning only by running `tgeo.py baseline` and committing the updated `workspace-baseline.json` with the reason in the PR.
- Update `MANIFEST.json` and `CHANGELOG.md` with substantive changes.
- One canonical Core, one canonical website. Copies in `05_Renderer/data` and `04_Website/src/data` are tracked by `08_Tools/verification/tgeo_tools/copies.json`.

## Running the gate locally

```
python -B -X utf8 08_Tools/verification/run_tests.py
python -B -X utf8 08_Tools/verification/tgeo.py all --gate
```

On the Windows workspace use the bundled `02_OCR/work/python/python.exe`. See `08_Tools/verification/README.md`.
