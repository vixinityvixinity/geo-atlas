## Fact Audit batch 2, scan-check group 5 (Claude, 2026-12-05)

**Result:** 19 of 20 claims have `corrected` verdict drafts, and the dry-run validates. By audit verdict: correct 12, correct_and_update 1, qualify 6.
**Skipped:** PHYS-03-p0039-c01 (concept mapping is null; left unresolved).

**Hash check:** passed. Verifications copy claim_sha256 and revision from a fresh dry-run queue. With them added, every claim reaches `scientific_audit_required`, and the dry-run with verdicts leaves 0 claims in the queue.

**Where the scan differs from the audit's original Thai** (both versions are kept in the scan packet)
| Claim | Difference |
|---|---|
| PHYS-02-p0047-c01 | The scan prints hyphens in '30-50' and '10-20'; the audit quote has en dashes (read at 2.5x, compared with the en dash on PHYS-02-p0035). |
| PHYS-03-p0039-c02 | scan excerpt differs from original_thai |

**Files** (all new, in `08_Tools/`): `factual-audit-claude-batch2-g5.transcripts.json`, `factual-audit-claude-batch2-g5.scan-checked.json`, `factual-audit-claude-batch2-g5-queue.json`, `factual-audit-claude-batch2-g5.verifications.json`, `factual-audit-claude-batch2-g5.verdicts.json`, `factual-audit-claude-batch2-g5-dryrun.json`, `factual-audit-claude-checkpoint-batch2-g5.json`.

The transcripts are my own visual reading of the scans. Each verdict's finding and scientific_sources are copied from the audit record; I did no new research. No `--state` import, no snapshot, and no changes to Core or the website.
