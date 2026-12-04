# Factual audit handoff

`factual-audit-2026-12-02.review.json` contains the 181 records from the December 2 schema-1 correction register. Each row keeps its original claim ID and extractor page ID, resolves the page to the Core source ID, and includes the original audit record under `audit_handoff.record`. The original record retains the scan and region references, source wording, verdict, finding, suggested Thai, evidence links and uncertainty. For English-only material, the claim quote is taken from the register’s `original_source_text`.

The register’s subject field identifies a discipline. Suggested matches for that field are included as context. Select the specific permanent concept ID or registered alias for each claim before requesting admission. Verify the relevant quote against a scan transcript bound to the current OCR revision. Keep the existing OCR readings as separate evidence.

The 25 `supported` claims can proceed to approval once the mapping and scan transcript are verified. The remaining 156 records involve corrections, qualifications or updates. Record the disposition of the original source statement separately from the corrected knowledge. A correction report supplies evidence for that decision. The ingestion approval must refer to the hash of the mapped claim after review.

From the canonical workspace root, regenerate an identical handoff or give a changed register a new output filename.

```powershell
& 02_OCR/work/python/python.exe -B -X utf8 08_Tools/stage_factual_audit.py <register-path> <review-output-path>
& 02_OCR/work/python/python.exe -B -X utf8 08_Tools/atlas_ingest.py --claims 08_Tools/factual-audit-2026-12-02.review.json --dry-run
```

The first command validates each page against the Core and OCR registries. The second reports the pending claims alongside the OCR queue. The staged handoff has no page verification or ingestion verdict files.

## Supported claims batch

`factual-audit-supported-2026-12-02.review.json` contains the 25 supported claims from the full handoff. It proposes existing Core topic IDs for 23 claims and records two registry gaps, fisheries and aquaculture, and air pollution and particulate matter. The original audit record stays attached to each claim. Review the proposed topic IDs and retain the scope and date of historical figures and projections.

Pass this batch on its own as `--claims` because its stable claim IDs also occur in the full handoff. The queue gives the page revision and claim hash needed for each verification. If a reviewer checks the exact quoted passage, they can supply a claim-specific excerpt verification and leave the rest of the page pending, as described in the Core ingestion contract.
