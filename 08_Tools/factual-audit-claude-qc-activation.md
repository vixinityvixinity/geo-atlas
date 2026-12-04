# Fact Audit snapshot activation (issue 3, 2026-12-05)

**Active version:** `v1-6925f129da36307707bf0e9e969f867e6b372f5486c416f4485549e69cb7eb64`
- Pointer: `08_Tools/atlas-snapshots/CURRENT.json` = `{"version": "v1-6925f129…"}` (sha256 `ecfc37c6be1638d35c12cccd52ee2d8815a6a82bfcb29f9937b813d4e13ccc38`).
- Command:
  `02_OCR/work/python/python.exe -B -X utf8 08_Tools/atlas_ingest.py --snapshot-dir 08_Tools/atlas-snapshots --select-version v1-6925f129da36307707bf0e9e969f867e6b372f5486c416f4485549e69cb7eb64`
- The command exited 0. After activation, `factual-audit-claude-qc-snapshot-check.py` confirmed:
  - the content digest matches the version;
  - all 166 claims are present and their claim_sha256 matches the hash chain;
  - none of the 15 quarantined claims is present.

**Previous version:** none was ever ingested.
- When the snapshot was built (18:22 UTC), `CURRENT.json` did not exist.
- By the time I ran `--select-version` (18:36 UTC), a `CURRENT.json` already existed, written by someone else in the meantime. I did not capture its content before it was overwritten.
- `v1-6925f129…` is the only snapshot in `08_Tools/atlas-snapshots`, and `select_version` only accepts an existing, validating snapshot. So that pointer can only have named this same version.

**Rollback**
- Remove the pointer: delete `08_Tools/atlas-snapshots/CURRENT.json`. No earlier audited version exists.
- After a later version is activated, return to this one with:
  `atlas_ingest.py --snapshot-dir 08_Tools/atlas-snapshots --select-version v1-6925f129da36307707bf0e9e969f867e6b372f5486c416f4485549e69cb7eb64`
- To remove the ingestion completely, also delete `08_Tools/atlas-snapshots/v1-6925f129…/` and `08_Tools/atlas-ingestion.sqlite`. This run created both.

**Baseline:** unchanged.
- I ran `tgeo.py baseline` with your permission. It found the same 9 accepted warnings and wrote a byte-identical file (sha256 `adcc097d…7a40`).
- The renderer line-ending warning, `rebuild/line-endings-only@05_Renderer`, had already gone. `05_Renderer/index.html` had been modified at 18:32:32 UTC by someone other than me, and the rebuild now matches.
- No warning was accepted, so nothing was added to the verification CHANGELOG.

**Validation after activation**
- `08_Tools/verification/tgeo.py all --gate`: exit 0, PASS, 0 errors, 11 warnings, no warnings beyond the baseline.
- `08_Tools/verification/run_tests.py`: 65 tests, OK.
- `08_Tools/test_atlas_ingest.py`: 15 tests, OK.
- Activation conditions: (a) runs and idempotence ✓, (b) tests and gate ✓, (c) provenance and hash chain ✓, (d) quarantine absent ✓, (e) no open scientific uncertainty ✓. HUM-03-p0012-c01 is quarantined.

**Other edits**
- `MANIFEST.json`: added the `entries` keys `auditSnapshots`, `auditActiveVersion`, `auditIngestionState`, `auditQcReport`, `auditQuarantine` and `auditActivation`.
- `CHANGELOG.md`: added a newest-first entry. Both files keep CRLF line endings.
- Backups of the previous versions are in this session's scratchpad.

I did not touch 03_Atlas_Core, 04_Website, 05_Renderer, 06_GeoLab or the live site.
