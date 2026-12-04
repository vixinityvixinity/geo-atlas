## Fact Audit batch 2, scan-check group 3 (Claude, 2026-12-05)

**Result:** 16 of 20 claims have `corrected` verdict drafts, and the dry-run validates. By audit verdict: correct 10, correct_and_update 2, qualify 1, update 3.
**Skipped:** HUM-04-p0042-c01 (concept mapping is null; left unresolved); HUM-04-p0055-c01 (concept mapping is null; left unresolved); HUM-04-p0055-c02 (concept mapping is null; left unresolved); HUM-04-p0055-c03 (concept mapping is null; left unresolved).

**Hash check:** passed. Verifications copy claim_sha256 and revision from a fresh dry-run queue. With them added, every claim reaches `scientific_audit_required`, and the dry-run with verdicts leaves 0 claims in the queue.

**Where the scan differs from the audit's original Thai** (both versions are kept in the scan packet)
| Claim | Difference |
|---|---|
| HUM-03-p0041-c02 | The audit quote's ellipsis is filled in. The scan is skewed; lines were checked against OCR line boxes. |

**Files** (all new, in `08_Tools/`): `factual-audit-claude-batch2-g3.transcripts.json`, `factual-audit-claude-batch2-g3.scan-checked.json`, `factual-audit-claude-batch2-g3-queue.json`, `factual-audit-claude-batch2-g3.verifications.json`, `factual-audit-claude-batch2-g3.verdicts.json`, `factual-audit-claude-batch2-g3-dryrun.json`, `factual-audit-claude-checkpoint-batch2-g3.json`.

The transcripts are my own visual reading of the scans. Each verdict's finding and scientific_sources are copied from the audit record; I did no new research. No `--state` import, no snapshot, and no changes to Core or the website.
