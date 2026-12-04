## Fact Audit batch 2, scan-check group 6 (Claude, 2026-12-05)

**Result:** 16 of 20 claims have `corrected` verdict drafts, and the dry-run validates. By audit verdict: correct 12, qualify 4.
**Skipped:** PHYS-03-p0063-c01 (concept mapping is null; left unresolved); PHYS-03-p0063-c02 (concept mapping is null; left unresolved); PHYS-03-p0065-c01 (concept mapping is null; left unresolved); PHYS-03-p0080-c04 (concept mapping is null; left unresolved).

**Hash check:** passed. Verifications copy claim_sha256 and revision from a fresh dry-run queue. With them added, every claim reaches `scientific_audit_required`, and the dry-run with verdicts leaves 0 claims in the queue.

**Where the scan differs from the audit's original Thai** (both versions are kept in the scan packet)
| Claim | Difference |
|---|---|
| none | |

**Files** (all new, in `08_Tools/`): `factual-audit-claude-batch2-g6.transcripts.json`, `factual-audit-claude-batch2-g6.scan-checked.json`, `factual-audit-claude-batch2-g6-queue.json`, `factual-audit-claude-batch2-g6.verifications.json`, `factual-audit-claude-batch2-g6.verdicts.json`, `factual-audit-claude-batch2-g6-dryrun.json`, `factual-audit-claude-checkpoint-batch2-g6.json`.

The transcripts are my own visual reading of the scans. Each verdict's finding and scientific_sources are copied from the audit record; I did no new research. No `--state` import, no snapshot, and no changes to Core or the website.
