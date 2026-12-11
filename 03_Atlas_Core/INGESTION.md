# OCR ingestion and review contract

From the canonical workspace root, use the bundled Python to preview the completed local batch.

```powershell
& 02_OCR/work/python/python.exe -B -X utf8 08_Tools/atlas_ingest.py --dry-run
```

Use repeatable `--batch` arguments for pilot, selection, or other DPI directories. The adapter reads the extractor's `results-both.json`, `results-tesseract.json`, and `results-paddle.json` checkpoints and their page metadata, scan, text, Tesseract TSV, and Paddle JSON. It maps extractor volume IDs to Core source IDs by the registered PDF filename and page count, then checks each page against the extractor registry and PDF hash. OCR coordinates and confidences stay in the native artifacts. A missing or inconsistent artifact stops the import, and completed page transactions remain available for retry.

For a persistent run, replace `--dry-run` with `--state 08_Tools/atlas-ingestion.sqlite`. Reuse that path on retry. The database retains distinct OCR readings by permanent Core source ID and 1-based PDF page. Re-importing identical artifacts leaves the database logically unchanged. Differences between OCR texts are reported after NFC normalization and whitespace removal. Changes to the set of readings invalidate prior scan verification. Dry runs can read existing state using `--state` and apply the import in memory.

The command prints a JSON review queue. Text matching uses Thai and English concept labels and existing aliases. Candidate scores guide manual reconciliation. Reviewers record the selected permanent concept ID or a registered namespaced alias. A candidate score never resolves an ID automatically.

Supply three independent UTF-8 JSON arrays using the following options. They are curated inputs for this ingestion tool, with their own paths outside the source OCR and factual audit files.

| Option | Row fields |
| --- | --- |
| `--verifications` | `source_id`, `pdf_page`, `revision` copied from the queue, `reviewer`, `status` (`verified` or `rejected`), and `transcript` for a verified page or excerpt. For an excerpt also include `claim_id` and `claim_sha256` from the claim's review queue entry. |
| `--claims` | Stable `id`, `source_id`, `pdf_page`, `locator`, optional `printed_page`, `quote` from the checked transcript, `statement` describing what the source says, `subject`, and optional `related`. Concept references contain `id`, optional `namespace` (defaults to `viewer-v01`), and optional `label` for candidate matching. |
| `--verdicts` | `claim_id`, `claim_sha256` copied from the queue for the reviewed claim, `reviewer`, `rationale`, and `status` (`approved`, `rejected` or `corrected`). An approval or correction may include `relationship` with a stable `id`, Core vocabulary `type`, and `strength` from 0 to 1. Its direction is subject to related. |

Choose IDs from the editorial allocation for new records and retain them on subsequent runs. Existing Core IDs are reserved. A changed claim requires a new verdict. The snapshot includes approved source claims with matching quotes and current scan verification. The scientific verdict controls any graph relationship independently of the source statement. Rejected and pending material stays in the inputs and review state. Existing Core graph constraints, permanent IDs, navigation, and asset references carry over. The snapshot starts from the Core concept registry and keeps only scientifically verified relationships. Legacy Core claims remain in the Core input.

Use an excerpt verification when the reviewer checked the claim's exact passage at its recorded locator. Its transcript must match the quote after Unicode, whitespace and case normalization. The verification applies to that claim alone, even when several claims share the page. It expires when the claim or the page's OCR revision changes. A current, claim-specific rejection takes precedence over a page transcript. Excerpt review leaves the full page in the OCR queue and still requires a separate scientific decision. If an audit quote joins separate passages or paraphrases the scan, first revise the claim to use an exact passage and retain the original audit wording in its provenance.

## Fact Audit and page coverage

Pass the schema-1 correction register directly with `--audit-register` and its page tracker with `--audit-coverage`. The adapter joins by stable claim and page IDs and checks the registered PDF and source scan metadata. A reviewed `--claims` row can refine a register entry if it refers to the same source page and the original audit record hash matches. Preserve the audit provenance, original Thai, and any historical date or scope qualification. With a partial OCR import, corrections for other pages stay pending.

A `corrected` verdict must provide a reviewed `finding` and `scientific_sources`, each with a `url` and evidence `locator`. After scan verification and concept mapping, the finding is exported to `scientific_findings.json` with its originating claim ID and fingerprint. The original statement remains in the review input. An ordinary approval of the original statement is rejected when its Fact Audit verdict calls for a correction, qualification, or update.

Optional `--screening` reads the Fact Audit local model checkpoint. Its page records retain candidate wording, quantities, units, locators, engine names, and notes. Screening candidates stay in the report outside the admission inputs. Use both OCR engines and the original scan to check operators, values, units, captions and context. Save the command's JSON report to retain page coverage for all registered pages. It distinguishes imported readings, checked full transcripts, checked excerpts, screening results, inventory items and independent Fact Audit coverage. A verified excerpt only covers one claim.

## Extraction and ontology

Use `--inventory` for the structured extraction worksheet from reviewed pages. Retain one row per meaningful textbook item using `id`, `source_id`, `pdf_page`, `locator`, `source_text`, optional search `label`, and `kind` (`concept`, `terminology`, `formula`, `classification`, `figure`, or `example`). Include figure or table identifiers, formula symbols and units, printed page, bilingual variants and qualifiers in the row as applicable. Retain the worksheet as the review archive for these details. The inventory lets a page accumulate many source items without implying that extraction is complete.

Pass `--inventory-decisions` as a separate array. Each row has `inventory_id`, `inventory_sha256` from the queue, `reviewer`, and `status`. Use `index_only` to retain a source item in the worksheet or `rejected` to close a candidate. Use `duplicate` with the existing permanent `concept_id` for repeated or synonymous mentions. The queue proposes Thai and English matches. Exact matches across labels or aliases require a deduplication decision or explicit `homonym_rationale`.

A `new_concept` decision for a concept, term or classification requires an unused permanent `concept_id`, bilingual `label.en` and `label.th`, Core `type`, an existing `category_id`, and `evidence_claim_id` for an admitted claim or correction at the same locator. Optional `aliases` and `relationships` provide normalized names and reviewed edges. A relationship has a stable `id`, existing `target`, vocabulary `type`, assessed `strength` from 0 to 1, and review `rationale`. Choose the narrowest supported subject category. Spatial membership independently follows the strongest combined ties to an existing cluster, with the category anchor as fallback. Placement appends a nearby seed and retains existing Core seed coordinates.

## Post-editorial ontology enrichment

Between editorial review and these ingestion inputs sits the enrichment stage ([ONTOLOGY_ENRICHMENT.md](../00_Master/ONTOLOGY_ENRICHMENT.md)). AI-assisted discovery proposes intermediate classes, navigation placements, cross-passage relationships and node-type corrections; a deterministic validator admits only candidates with a provenance tier, evidence (approved items, or full citations for the external tier), a rationale and a review status, and batches them as `CASE-` questions for ontology review, with provisional `ENR-` ids. Its output is never an ingestion input by itself: only proposals the reviewer accepts are copied into the `--inventory-decisions` and relationship inputs above, where controller-allocated permanent IDs and every existing check apply. Held, withdrawn and unapproved items stay out.

## Ingestion preparation

Reviewed enrichment runs are turned into gated ingestion plans, reserved identifiers, a validated candidate Core and a website preview by `08_Tools/extraction/ingest_plan.py`; see [ingestion/README.md](ingestion/README.md). Only records with no gate reach the rows passed to this tool.

## Versions and local publication

Add `--snapshot-dir 08_Tools/atlas-snapshots` to a persistent run to create a local version. The tool validates the Core graph and writes a content-addressed directory in the Core manifest and dataset file layout. It stages all files beside the destination and renames the complete directory into place. Repeating the same export returns the same version.

Add `--activate` to switch the local `CURRENT.json` pointer after validation. To roll back or select any prior version, use `--snapshot-dir 08_Tools/atlas-snapshots --select-version <version>`. The tool verifies the snapshot's content and graph before moving the pointer. For incremental releases, pass the previously validated snapshot to `--core` to carry forward its admitted claims and concepts. For a correction to an already published decision, rebuild against the appropriate earlier base and review the resulting version before selection. Dry runs leave the pointer and snapshot files untouched.

For website builds, use the integrated Core data as the initial `--core` input so the snapshot preserves its active GeoLab asset paths. The local pointer identifies the snapshot to validate and build with the existing website workflow. Hosted publication remains a separate step using the site's existing release process.

Run the ingestion regression tests from the workspace root.

```powershell
& 02_OCR/work/python/python.exe -B -X utf8 -m unittest discover -s 08_Tools -p test_atlas_ingest.py
```

## Pinned content integration

Run `08_Tools/verification/check_pinned_inputs.py` on the pre-integration checkout recorded in PR #22. Use that checkout as `--inputs` when repeating candidate staging from the integrated branch. The original checker also checks the historical selection pointer. The content adapter takes an explicit version and independently checks the immutable files and provenance.

```powershell
python -B -X utf8 08_Tools/stage_content_integration.py --version v1-6925f129da36307707bf0e9e969f867e6b372f5486c416f4485549e69cb7eb64 --output ../atlas-candidate --pilot
```

The adapter builds Core and the website together in a new directory, publishes the directory after validation, and keeps conflicting record versions in a sibling conflict report. Omit `--pilot` for the full batch. The result records quarantined IDs and deferred relationship pairs for editorial review. The pre-integration commit `fe00bfafe4485debb388cf3dd3b5d96d06634fcf` is the rollback point for the integration branch.

## Graph display metadata

Core relationship strength accepts a number from 0 to 1, null or omission.
A missing weight represents an unassessed tie for display. New relationships
entered in an approved verdict still require an explicit numeric strength.
The renderer derives provisional importance without promoting any scientific
review status. The optional number `exam_relevance` on an existing concept is
separate from general importance. Null or omission is unassessed. OCR output
does not assign this value or estimate relationship strength.
