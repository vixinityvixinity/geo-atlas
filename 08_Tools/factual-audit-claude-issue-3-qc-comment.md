## Fact Audit QC and validated ingestion (Claude, 2026-12-05)

> **Update: activated.** `v1-6925f129da36307707bf0e9e969f867e6b372f5486c416f4485549e69cb7eb64` is now the active audited version (`08_Tools/atlas-snapshots/CURRENT.json`).
> - The renderer line-ending warning was cleared by a change to `05_Renderer/index.html` that someone else made at 18:32 UTC. Running `tgeo.py baseline` with your permission left the baseline byte-identical.
> - After activation the gate passes (0 errors, 11 warnings, none new), and `run_tests.py` (65 tests) and `test_atlas_ingest.py` (15 tests) pass.
> - Previous version: none. Rollback: delete `CURRENT.json`.
> - MANIFEST.json and CHANGELOG.md are updated.
> - Details are in `08_Tools/factual-audit-claude-qc-activation.md`. The original report follows.

**Result:** 166 of the 167 claims with drafts were ingested into snapshot `v1-6925f129da36307707bf0e9e969f867e6b372f5486c416f4485549e69cb7eb64`: 22 supported claims and 144 corrected findings. 15 claims are quarantined. **The snapshot is not activated**, because the verification gate fails on a warning that was there before ingestion (see Activation below).

**1. Deterministic comparison of all 167 scan transcripts against the audit quotes** (`factual-audit-claude-qc-compare.py`)
- 138 match exactly.
- 22 differ in formatting only. The script proves each one equivalent by these rules: whitespace or spacing before ๆ, hyphen vs en dash, case, quotation marks, and ellipsis segments occurring in order in the scan.
- 7 needed semantic review.

**2. Independent re-read** by a fresh subagent that saw only the scan, the locator and a region hint (no earlier transcripts). It covered the 7 claims above plus HUM-02-p0025-c01.
- 7 confirm my transcripts character for character. In these, the audit quote misquotes the printed text:

| Claim | Printed in the scan | Audit quote has |
|---|---|---|
| TECH-02-p0036-c03 | no 'อยู่' | 'อยู่' |
| TECH-02-p0077-c01 | 'ค่าเฉลี่ยของความเร็ว' | 'ค่าเฉลี่ยความเร็ว' |
| TECH-02-p0032-c01 | 'เวบไซต์' | 'เว็บไซต์' |
| HUM-02-p0025-c01/c02 | 'ขงจื๊อ', 'เช่นศาสนา' (no space) | 'ขงจื้อ' |
| HUM-02-p0027-c02 | 'เข้าเข้าสู่' (duplicated word) | 'เข้าสู่' |
| HUM-01-p0079-c02 | 'ภาษาเบอร์เบอร์' | 'ภาษาคนเบอร์เบอร์' |

- **Disputed:** HUM-03-p0012-c01 (from batch 1). Its transcript and claim quote read 'ยังคงครอง … กรุงเดลี', but the scan prints 'ยังครอง … กรุงเดลลี'. I checked this myself as well. It is quarantined until the transcript is corrected and its hash and verdict are rebuilt.

**3. QC sample:** 10 undisputed claims, picked with seed 20261205 from 159 (`random.Random(seed).sample`).
- Sampled: HUM-01-p0037-c01, PHYS-03-p0098-c01, HUM-01-p0043-c01, HUM-01-p0039-c01, PHYS-03-p0081-c01, PHYS-03-p0114-c01, TECH-02-p0048-c02, HUM-04-p0040-c01, HUM-03-p0004-c02, TECH-01-p0097-c03.
- 9 match exactly.
- In TECH-01-p0097-c03 the reader read the sign in '2,330×2,330' as the letter x. The glyph is ambiguous at scan resolution; the meaning is unchanged, and this was already noted.
- No meaningful errors, so I did not expand the sample.

**4. Quarantine** (`factual-audit-claude-qc-quarantine.json`, 15 claims). None of them is in the snapshot.
- 12 have a null mapping.
- 2 are registry gaps: HUM-04-p0041-c01 and PHYS-03-p0013-c01.
- 1 is disputed: HUM-03-p0012-c01.

**5. Ingestion**
- I ran `atlas_ingest.py` with the eligible files and with `--state 08_Tools/atlas-ingestion.sqlite --snapshot-dir 08_Tools/atlas-snapshots`, without `--activate`. Neither the state file nor the snapshot folder existed before, so there was nothing to back up.
- The dry run, run 1 and run 2 all exit 0. Runs 1 and 2 produced byte-identical reports and the same version, so the import is idempotent. No claim rows are left in the queue.
- Snapshot check (`factual-audit-claude-qc-snapshot-check.py`):
  - The version equals the content digest.
  - All 166 claims are present exactly once, and each claim_sha256 matches the claim, verification and verdict.
  - Each audit record's hash equals the one in the original handoff.
  - No quarantined ID appears in the snapshot.
  - `validate_release` passes.

**Validation**
- `test_atlas_ingest.py`: 15 tests OK.
- `verification/run_tests.py`: 64 of 65 pass. The failing test, `test_no_new_warnings`, also failed before ingestion.
- `verification/tgeo.py all --gate`: 0 errors and 12 warnings, but exit 1 because `rebuild/line-endings-only@05_Renderer` is not in the accepted baseline. The output is identical before and after ingestion.

**Activation:** not done. Condition (b) requires the gate to pass, and it fails because `05_Renderer/index.html` differs from its rebuild only in line endings. This predates and is unrelated to the ingestion. Fixing the renderer, or accepting the warning with `tgeo.py baseline`, is outside this task.
- Previous version: none (there is no `CURRENT.json`).
- To activate once the warning is resolved or accepted:
  `02_OCR/work/python/python.exe -B -X utf8 08_Tools/atlas_ingest.py --snapshot-dir 08_Tools/atlas-snapshots --select-version v1-6925f129da36307707bf0e9e969f867e6b372f5486c416f4485549e69cb7eb64`
- Rollback after activation: there is no earlier version, so delete `08_Tools/atlas-snapshots/CURRENT.json`. Later versions can be selected with `--select-version <version>`.

**Files** (all new, in `08_Tools/`; SHA-256 hashes are in `factual-audit-claude-qc-report.json`):
- Scripts: `factual-audit-claude-qc-compare.py`, `factual-audit-claude-qc-reread-compare.py`, `factual-audit-claude-qc-eligible.py`, `factual-audit-claude-qc-snapshot-check.py`
- Comparison and re-read results: `factual-audit-claude-qc-discrepancies.json`, `factual-audit-claude-qc-reread.json`
- Quarantine and eligible inputs: `factual-audit-claude-qc-quarantine.json`, `factual-audit-claude-qc-eligible-claims.json`, `factual-audit-claude-qc-eligible-verifications.json`, `factual-audit-claude-qc-eligible-verdicts.json`, `factual-audit-claude-qc-hash-chain.json`
- Ingestion run outputs: `factual-audit-claude-qc-ingest-dryrun.json`, `factual-audit-claude-qc-ingest-run1.json`, `factual-audit-claude-qc-ingest-run2.json`
- Report: `factual-audit-claude-qc-report.json`
- Ingestion state and snapshot: `atlas-ingestion.sqlite`, `atlas-snapshots/v1-6925f129…/`

I did not change 03_Atlas_Core, 04_Website, 05_Renderer, 06_GeoLab or the live site, and I modified no existing file.
