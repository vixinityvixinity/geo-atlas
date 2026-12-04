## Fact Audit batch 2, scan-check group 2 (Claude, 2026-12-05)

**Result:** 19 of 20 claims have `corrected` verdict drafts, and the dry-run validates. By audit verdict: correct 9, correct_and_update 3, qualify 6, update 1.
**Skipped:** HUM-02-p0046-c02 (concept mapping is null; left unresolved).

**Hash check:** passed. Verifications copy claim_sha256 and revision from a fresh dry-run queue. With them added, every claim reaches `scientific_audit_required`, and the dry-run with verdicts leaves 0 claims in the queue.

**Where the scan differs from the audit's original Thai** (both versions are kept in the scan packet)
| Claim | Difference |
|---|---|
| HUM-02-p0067-c01 | Printed in capitals inside the infographic; the audit quote uses sentence case. |
| HUM-02-p0101-c02 | The scan prints a hyphen in '2016-2018'; the audit quote has an en dash (read at 3x). |
| HUM-03-p0004-c04 | The audit quote's ellipsis is filled with the printed English gloss. |
| HUM-03-p0005-c02 | The audit quote's ellipsis spans the rest of the conurbation bullet; filled in with the full printed text across the two bullets. Printed '1 ล้านคนเช่นเดียวกับ' has no space. |
| HUM-03-p0008-c02 | The audit quote's ellipsis is filled in (third bullet, not the pie-chart panel). |
| HUM-03-p0037-c01 | The scan prints curly quotation marks around the Thai term; the audit quote omits them. |

**Files** (all new, in `08_Tools/`): `factual-audit-claude-batch2-g2.transcripts.json`, `factual-audit-claude-batch2-g2.scan-checked.json`, `factual-audit-claude-batch2-g2-queue.json`, `factual-audit-claude-batch2-g2.verifications.json`, `factual-audit-claude-batch2-g2.verdicts.json`, `factual-audit-claude-batch2-g2-dryrun.json`, `factual-audit-claude-checkpoint-batch2-g2.json`.

The transcripts are my own visual reading of the scans. Each verdict's finding and scientific_sources are copied from the audit record; I did no new research. No `--state` import, no snapshot, and no changes to Core or the website.
