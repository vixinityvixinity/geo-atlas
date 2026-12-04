## Fact Audit batch 2, scan-check group 7 (Claude, 2026-12-05)

**Result:** 20 of 20 claims have `corrected` verdict drafts, and the dry-run validates. By audit verdict: correct 8, correct_and_update 2, qualify 8, update 2.
**Skipped:** none.

**Hash check:** passed. Verifications copy claim_sha256 and revision from a fresh dry-run queue. With them added, every claim reaches `scientific_audit_required`, and the dry-run with verdicts leaves 0 claims in the queue.

**Where the scan differs from the audit's original Thai** (both versions are kept in the scan packet)
| Claim | Difference |
|---|---|
| TECH-01-p0095-c01 | Table 3.3 cells. The scan prints '100.40-12.05' with a hyphen (read at 2.5x); the audit quote has an en dash. The heading is printed with a trailing colon ('แบนด์:'). |
| TECH-01-p0097-c02 | Table 3.4, MODIS column. The scan prints '3-4' with a hyphen, as in the other band ranges of the table; the audit quote has an en dash. This is the middle line of the pixel-size cell (followed by '1 กม. (แบนด์ 8-36)'), not the last. |
| TECH-02-p0032-c01 | The scan prints 'เวบไซต์' without mai taikhu (read at 2.5x); the audit quote has 'เว็บไซต์'. |
| TECH-02-p0036-c03 | The scan does not print 'อยู่' at the start: the clause reads '... ภาคพื้นดินหลัก ภายใต้การควบคุมของ...'. The audit quote begins 'อยู่ภายใต้'. |

**Files** (all new, in `08_Tools/`): `factual-audit-claude-batch2-g7.transcripts.json`, `factual-audit-claude-batch2-g7.scan-checked.json`, `factual-audit-claude-batch2-g7-queue.json`, `factual-audit-claude-batch2-g7.verifications.json`, `factual-audit-claude-batch2-g7.verdicts.json`, `factual-audit-claude-batch2-g7-dryrun.json`, `factual-audit-claude-checkpoint-batch2-g7.json`.

The transcripts are my own visual reading of the scans. Each verdict's finding and scientific_sources are copied from the audit record; I did no new research. No `--state` import, no snapshot, and no changes to Core or the website.
