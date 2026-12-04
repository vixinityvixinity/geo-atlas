## Fact Audit batch 2: 156 non-supported claims (Claude, 2026-12-05)

**Result:** I wrote no verdicts. None of the 156 claims have everything a verdict needs (checks (a)–(d) below), and I didn't guess any of the missing pieces.

Claims by audit verdict: correct 84, qualify 52, update 10, correct_and_update 10. I didn't modify any existing file.

**Inventory** (`08_Tools/factual-audit-claude-batch2-inventory.json`, made by `factual-audit-claude-batch2-inventory.py`; read-only and repeatable)
| Check | Missing |
|---|---|
| (a) Scan packet or scan-checked transcript under `factual-audit-cutover-2026-12-04/staged-outputs` | 156 |
| (b) Quote matches OCR (paddle or tesseract, 300dpi) or a transcript after normalization | 122 |
| (c) Proposed concept mapping | 156 |
| (d) Finding plus evidence URL with locator | 0 |

Gap patterns:
- 122 claims lack (a), (b) and (c).
- 34 claims lack (a) and (c). Their quotes already match the OCR.

On (a): staged-outputs mentions these claims only in `tgeo-correction-register.json` (the audit record itself) and `tgeo-audit-coverage.json` (the page tracker). Neither has a transcript or scan packet.

On (c): every claim's subject is still a `factual-audit-unmapped` placeholder, and none has a `concept_review`.

**Validation**
- Baseline `atlas_ingest.py --dry-run --claims factual-audit-2026-12-02.review.json` with no verdicts: exit 0, graph claims 0, and all 181 claim rows (including the 25 supported claims, which are also unmapped in this file) are `unresolved_alias`. Output: `08_Tools/factual-audit-claude-batch2-dryrun.json`.
- `test_atlas_ingest.py`: 15 tests, all OK.

**Visual scan check needed:** `08_Tools/factual-audit-claude-batch2-scan-check-groups.json` lists all 156 claims in 8 groups of up to 20. Each entry has its scan path, current claim_sha256, and whether the quote already appears in the OCR. All 156 scan files exist.

**Next steps before batch 2 verdicts can be drafted:**
1. Create scan packets or transcripts using the same schema as `factual-audit-supported-2026-12-02.scan-checked.json`.
2. Propose concept mappings, i.e. set `concept_review.status`.

After that, a deterministic builder can draft `corrected` verdicts, with the finding and scientific_sources copied from the audit record and the original textbook statement kept separate.

Checkpoint: `08_Tools/factual-audit-claude-checkpoint-batch2.json`.
