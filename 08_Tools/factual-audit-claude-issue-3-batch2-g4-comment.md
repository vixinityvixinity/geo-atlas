## Fact Audit batch 2, scan-check group 4 (Claude, 2026-12-05)

**Result:** 19 of 20 claims have `corrected` verdict drafts, and the dry-run validates. By audit verdict: correct 11, correct_and_update 1, qualify 6, update 1.
**Skipped:** PHYS-01-p0018-c01 (concept mapping is null; left unresolved).

**Hash check:** passed. Verifications copy claim_sha256 and revision from a fresh dry-run queue. With them added, every claim reaches `scientific_audit_required`, and the dry-run with verdicts leaves 0 claims in the queue.

**Where the scan differs from the audit's original Thai** (both versions are kept in the scan packet)
| Claim | Difference |
|---|---|
| PHYS-01-p0031-c01 | The scan prints 'ต่ำๆ' with no space before mai yamok (read at 2.5x); the audit quote has 'ต่ำ ๆ'. The scan is skewed. |
| PHYS-01-p0044-c01 | From the Figure 1.22 caption. The scan prints 'เรื่อยๆ' with no space; the audit quote has 'เรื่อย ๆ'. |
| PHYS-02-p0005-c01 | The audit quote's ellipsis is filled in. |
| PHYS-02-p0009-c01 | Figure 1.40 panel heading, on two lines. |
| PHYS-02-p0017-c01 | The scan prints 'เรื่อยๆ' with no space; the audit quote has 'เรื่อย ๆ'. |

**Files** (all new, in `08_Tools/`): `factual-audit-claude-batch2-g4.transcripts.json`, `factual-audit-claude-batch2-g4.scan-checked.json`, `factual-audit-claude-batch2-g4-queue.json`, `factual-audit-claude-batch2-g4.verifications.json`, `factual-audit-claude-batch2-g4.verdicts.json`, `factual-audit-claude-batch2-g4-dryrun.json`, `factual-audit-claude-checkpoint-batch2-g4.json`.

The transcripts are my own visual reading of the scans. Each verdict's finding and scientific_sources are copied from the audit record; I did no new research. No `--state` import, no snapshot, and no changes to Core or the website.
