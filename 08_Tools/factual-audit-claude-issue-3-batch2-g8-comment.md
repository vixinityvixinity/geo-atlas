## Fact Audit batch 2, scan-check group 8 (Claude, 2026-12-05)

**Result:** 16 of 16 claims have `corrected` verdict drafts, and the dry-run validates. By audit verdict: correct 4, qualify 11, update 1.
**Skipped:** none.

**Hash check:** passed. Verifications copy claim_sha256 and revision from a fresh dry-run queue. With them added, every claim reaches `scientific_audit_required`, and the dry-run with verdicts leaves 0 claims in the queue.

**Where the scan differs from the audit's original Thai** (both versions are kept in the scan packet)
| Claim | Difference |
|---|---|
| TECH-02-p0077-c01 | The scan prints 'ค่าเฉลี่ยของความเร็วของการไหล' (read at 2x, and the OCR agrees); the audit quote omits the first 'ของ' ('ค่าเฉลี่ยความเร็วของการไหล'). |
| TECH-02-p0100-c02 | Table 7.5 cells. The table is printed skewed, so rows were matched using the slope of the table rule. Each part is checked exactly. |
| TECH-02-p0100-c03 | Table 7.5 cells. The table is printed skewed, so rows were matched using the slope of the table rule. Each part is checked exactly. |

**Files** (all new, in `08_Tools/`): `factual-audit-claude-batch2-g8.transcripts.json`, `factual-audit-claude-batch2-g8.scan-checked.json`, `factual-audit-claude-batch2-g8-queue.json`, `factual-audit-claude-batch2-g8.verifications.json`, `factual-audit-claude-batch2-g8.verdicts.json`, `factual-audit-claude-batch2-g8-dryrun.json`, `factual-audit-claude-checkpoint-batch2-g8.json`.

The transcripts are my own visual reading of the scans. Each verdict's finding and scientific_sources are copied from the audit record; I did no new research. No `--state` import, no snapshot, and no changes to Core or the website.
