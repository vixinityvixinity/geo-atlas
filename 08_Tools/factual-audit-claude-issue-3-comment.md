## Fact Audit batch 1: supported claims (Claude, 2026-12-05)

The earlier run used `factual-audit-supported-2026-12-02.review.json` and stopped on a claim_sha256 mismatch. I reran it on `08_Tools/factual-audit-supported-2026-12-02.scan-checked.json`, which is the file the verification hashes were computed from. Nothing I wrote earlier was changed or overwritten.

**Result:** 23 of 25 claims now have approved verdicts and the dry-run validates. Graph claims go from 0 to 23.

**Steps (dry-runs only)**
1. Queue: exit 0. Claim rows: `scientific_audit_required` 23, `unresolved_alias` 2. OCR rows: `conflicting_ocr` 819, `ocr_review_required` 7.
2. Verdicts: 23 `approved`, reviewer `Claude (from audit record)`.
   - Each rationale is built mechanically from the audit record: finding, evidence titles and URLs, uncertainty, and the scan packet's reference_date and qualification. No new scientific content was added.
   - Each claim_sha256 is copied from the queue. The builder checks it against the verification file's claim_sha256 and revision and stops if any differ. It did not stop.
3. Dry-run with `--verdicts`: exit 0. Graph claims 0 → 23, relationships 0. The only claim rows left in the queue are the 2 `unresolved_alias` claims.
   - `test_atlas_ingest.py`: 15 tests, all OK.

**Skipped:** HUM-04-p0041-c01 and PHYS-03-p0013-c01 are registry gaps. I left them unresolved and wrote no verdicts for them.

**Files** (all new, in `08_Tools/`)
| File | sha256 |
|---|---|
| factual-audit-claude-supported-scan-checked-queue.json | 6e74b2f9…7f82 |
| factual-audit-claude-build-verdicts.py | 58b7f2c7…f93b |
| factual-audit-claude-supported-scan-checked.verdicts.json | 6a277f0b…8c21 |
| factual-audit-claude-supported-scan-checked-dryrun.json | af1e2953…9c30 |
| factual-audit-claude-checkpoint-scan-checked.json | checkpoint |

Kept from the earlier halted run: `factual-audit-claude-supported-queue.json` and `factual-audit-claude-checkpoint.json`.

**Not done:** no `--state` import, no snapshot, and no changes to Core or the website. The verdicts restate the 2026-12-02 audit; I did not re-check the science independently.
