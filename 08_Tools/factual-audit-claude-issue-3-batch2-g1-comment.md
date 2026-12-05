## Fact Audit batch 2, scan-check group 1 (Claude, 2026-12-05)

**Result:** 19 of 20 claims have `corrected` verdict drafts, and the dry-run validates. By audit verdict: correct 10, qualify 8, update 1.

**Skipped:** HUM-02-p0046-c01, because its concept mapping is null. It stays unresolved.

**Steps**
1. Wrote ChatGPT's concept mapping verbatim to `08_Tools/factual-audit-claude-batch2-mapping.json` (156 entries, 12 null).
2. Read each claim's passage from its 300dpi scan, using crops at 1–3x. The readings are in `factual-audit-claude-batch2-g1.transcripts.json`.
3. `factual-audit-claude-batch2-g1.scan-checked.json` holds the 19 claims in the same layout as the supported scan-checked file. Each one gains a concept `subject`, a `concept_review` and an `audit_handoff.scan_packet`, and its `quote` is set to the scan-exact passage. The audit record, IDs and `original_thai` are unchanged; the packet also records the original quote and the original Thai.
4. Ran a fresh dry-run queue (`factual-audit-claude-batch2-g1-queue.json`): 19 claims were waiting on scan verification.
5. Built verifications (`...g1.verifications.json`) with claim_sha256 and revision copied from that queue. On re-run, all 19 reached `scientific_audit_required`. No hash mismatch occurred.
6. Drafted verdicts (`...g1.verdicts.json`):
   - status `corrected`, with `finding` and `scientific_sources` [{url, locator, title}] copied from the audit record. No new research.
   - The original textbook statement stays separate in the claim record.
7. Ran a dry-run with all inputs (`...g1-dryrun.json`): exit 0, 0 claim rows left, `validate_findings` passed. `test_atlas_ingest.py`: 15 tests, all OK.

**Where the scan differs from the audit's original Thai** (both versions are kept in the scan packet)
| Claim | Difference |
|---|---|
| HUM-01-p0052-c01 | The audit quote has an ellipsis; I filled in the printed words. The passage is in the §11.3 prose, not an attribution under Figure 1.29. |
| HUM-01-p0079-c02 | The scan prints `ภาษาเบอร์เบอร์`; the audit quote has `ภาษาคนเบอร์เบอร์`. Ellipsis filled in. |
| HUM-02-p0025-c01 | Ellipsis filled in. The scan has `เช่นศาสนา` (no space) and `ขงจื๊อ` (mai tri); the audit has `ขงจื้อ` (mai tho). I'm fairly but not fully sure of the tone mark. |
| HUM-02-p0025-c02 | Same as above: no space in `เช่นศาสนา`, and `ขงจื๊อ` against the audit's `ขงจื้อ`. |
| HUM-02-p0027-c01 | The scan has `ค.ศ.1840` (no space); the audit has `ค.ศ. 1840`. |
| HUM-02-p0027-c02 | The scan prints the doubled `เข้าเข้าสู่` (a textbook typo); the audit has `เข้าสู่`. |

**Caveats**
- The transcripts are my own visual reading, and I am also the one marking them verified. A second reviewer should confirm the two `ขงจื๊อ` readings.
- `reference_date` and `qualification` are null in these packets. The audit records don't supply them, and I didn't make them up.

**Not done:** no `--state` import, no snapshot, and no changes to Core or the website. Groups 2–8 (136 claims) are not started.

Checkpoint: `08_Tools/factual-audit-claude-checkpoint-batch2-g1.json`.
