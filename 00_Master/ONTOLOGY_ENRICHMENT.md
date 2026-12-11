# Post-editorial ontology enrichment

Stage 4 of the knowledge chain. It turns editorially approved extraction output into reviewable ontology structure (intermediate classes, navigation placements, cross-passage relationships and node-type corrections) before anything is ingested into Core.

```
1 extract (readers) -> 2 gate (validators) -> 3 editorial review
  -> 4 ontology enrichment: 4a collect (Python) -> 4b discovery (AI-assisted) -> 4c build and validate (Python)
  -> 5 ontology review (ledger of decisions by CASE id) -> 5b integration dry run (Python) -> 6 ingestion (controller-allocated IDs) -> Core
```

## Three separated responsibilities

| Step | Who | Output | May decide |
|---|---|---|---|
| 4a `collect` | Python, deterministic | `scope-input.json` | Nothing: a portable slice of approved items, concepts and relationships |
| 4b discovery | AI-assisted (Claude), by hand | `candidates.json` | Only what to *propose*, each with tier, evidence, rationale and review status |
| 4c `build` | Python, deterministic | `validation.json`, `REPORT.md`, `review-batch.*`, `preview.html` | Whether a candidate is admissible for review; never whether it is true |
| 5 review | ChatGPT, the owner, or Claude as provisional self-review | `review-decisions.json` and updated `candidates.json` | Accept, change, reject or hold, per case |
| 5b `dry-run` | Python, deterministic | `integration-dry-run.json`, `INTEGRATION_DRY_RUN.md` | Nothing: projects reviewed candidates onto Core and the renderer data contract |

`hints` (lexical heuristics: shared head nouns, MEDC/LEDC label pairs) is an optional aid for 4b. Its output says so: a hint is never evidence. Shared words and shared category membership are not grounds for a semantic relationship, and the validator cannot be satisfied by them, because every candidate must cite items or sources.

## Boundary

- Input: only editorially approved items, relationships and classification decisions, plus current Core. Held, withdrawn and pending items never enter. Unreviewed pages may be cited only at the `textbook_unreviewed` tier, which is always blocked.
- Output: a proposal. Not Core data, no permanent IDs. Provisional ids are content hashes with the `ENR-` prefix (`relationship_id`, `class_id` in `enrich.py`), so the same proposal keeps its id across runs.
- Taxonomy (navigation), semantic relationships and layout stay independent. Class membership and navigation placements are reported separately from semantic relationships, and coverage is measured both with and without them.
- Existing permanent IDs (for example G000073 for von Thünen), aliases and editorial decisions are reused, never reopened. A class that duplicates a Core label or alias is an error.
- No relationship is proposed to raise connectivity. Concepts that remain unlinked are listed in the report.

## Ontology principles

Hierarchy and branching rules are in [TAXONOMY.md](TAXONOMY.md).

Durable decisions, partly from the 2026-12-09 handoff brief ([HANDOFF-2026-12-09-Sam-to-Claude.md](HANDOFF-2026-12-09-Sam-to-Claude.md)):

- Navigation (categories, placements, primary parents), semantic relationships and layout are independent. Category membership or class membership is not a semantic assertion, and navigation never counts toward semantic coverage.
- A primary navigation parent does not exclude other homes: use a `secondary` placement when a concept has a general meaning beyond one model (for example location rent, spatial inequality).
- A section heading is not automatically a concept. Headings that only list a cause or overlap existing concepts become index-only (`editorial_overlay.index_only`); their statements stay as evidence, and links through them are held or rejected rather than remapped to unstated endpoints.
- Two headings for one idea (for example residential pattern in MEDCs and in LEDCs) are consolidated into one provisional node; both source records stay, and the context moves to `qualifier`.
- Use the narrowest true predicate. `contrasts_with` is symmetric and not causal; `depends_on` means real dependence, not inspiration; `associated_with` is a textbook-only fallback. A dissenting theory is never a subtype of the theory it critiques.
- Causal and contextual links carry a `qualifier` stating their scope (for example "in LEDCs", "within the four-stage MEDC model"), so no edge reads as a universal law.
- Kinds of things are typed by what they are, as Core types landform kinds as `landform`: a kind of settlement or town is `entity`, a group in a country classification is `entity`, and the scheme itself is `classification`. The vocabulary has no node-type definitions yet; this reading is recorded as conditional.
- Historical or dated classifications keep their context (for example NICs are historically contingent). Outdated racial classifications belong only in historical context, never in current taxonomy.
- Settlement geography is a proposed navigation category under Human geography with Urban geography as a child. Settlement patterns and Village morphology are classes inside it, not the category itself. Village forms may overlap (`exclusive: false`). The textbook's linear village (a clustered form) stays distinct from general linear settlement.
- New relationship types are proposed in `schema_extension` with definition, direction, domain, range, inverse and Thai labels. Links that use a proposed type stay `blocked_on_schema` until the owner adopts it in the Core vocabulary. `explains`, `builds_on` and `counteracts` were adopted on 2026-12-09 as vocabulary 0.2.1 with `relationship_semantics` (see `03_Atlas_Core/README.md`); the enrichment validator now reads their domain and range from the vocabulary, and links that use them can be accepted like any other type.
- A concept may stay unlinked when no evidence supports a link.

## Bounded page extractions

When a link rests on a page that was never extracted, the owner may authorize that page alone. The result is a `scan_extractions` entry in the candidates' `editorial_overlay`: the cited authorization, a verification record (who read the scan, how, and whether it is independent), items with the id pattern `<page id>-xNNN` and an English gloss (never source text), and the concepts the page promotes from `not_staged` or proposes as new. The validator applies it on top of `scope-input.json`, requires a type-audit row for each promoted concept, and rejects an unverified or mis-numbered entry. It does not replace the extraction controller's gates for a rollout; the controller stays paused. Items stay `pending_editorial` for the independent review. The first use was HUM-01 pdf page 90 on 2026-12-09.

## Provenance tiers

| Tier | Meaning | Required evidence | Review status |
|---|---|---|---|
| `textbook` | Stated or directly structured by approved passages | Approved item ids, including one mapped to each staged endpoint | `pending` |
| `external` | Supported by an outside reference, not stated in approved passages | At least one citation: https `url`, `title`, `source_class` (encyclopedia, textbook_cited, academic, agency), `locator`, verbatim `quote` (300 characters or fewer), `accessed` date; `revision` where the source has one | `pending`; encyclopedia-only support raises a warning so the reviewer confirms against an authoritative text |
| `inferred` | Follows from two or more approved passages that do not state it together | Two or more approved items | `pending` |
| `textbook_unreviewed` | Stated on a page that has not passed editorial review | `unreviewed_locators` (source, page, locator, note) | Must be `blocked_on_editorial` |

Review status: `pending` (not reviewed), `accepted_provisional` (accepted by a reviewer who is not independent of the proposal, such as Claude reviewing its own candidates), `accepted` (independent reviewer or owner), `blocked_on_editorial`, `blocked_on_schema`, `held` (not asserted now, kept for later) and `rejected`. Live coverage counts `pending`, `accepted_provisional` and `accepted`; blocked items count only in the "if blocked items clear" figures; held and rejected never count. Source classes: `encyclopedia` (warning when it is the only support), `open_textbook`, `textbook_cited`, `academic`, `agency`.

Other rules the validator enforces: relationship types come from the Core vocabulary; `associated_with` is allowed only at the textbook tier, so it cannot be used as a catch-all for external ideas; rationales are at least 40 characters; no self links, duplicates or repeats of approved relationships; no hierarchy cycles through relationships, classes and placements; any endpoint that is not staged must be blocked; every scoped staged concept has exactly one type-audit row with a type from the vocabulary; every rejected idea gives a reason; a class needs a Thai label, two or more members and a parent that exists.

## Commands

From the repository root, with the bundled Python on the Windows workspace:

```powershell
python -B -X utf8 08_Tools/extraction/enrich.py collect --editorial <editorial-decisions-dir> --core 03_Atlas_Core/data --proposals 08_Tools/extraction/registry/proposals.json --out 03_Atlas_Core/enrichment/<run>/scope-input.json
python -B -X utf8 08_Tools/extraction/enrich.py hints   --input 03_Atlas_Core/enrichment/<run>/scope-input.json --out 03_Atlas_Core/enrichment/<run>/hints.json
python -B -X utf8 08_Tools/extraction/enrich.py build   --input 03_Atlas_Core/enrichment/<run>/scope-input.json --candidates 03_Atlas_Core/enrichment/<run>/candidates.json --core 03_Atlas_Core/data --out-dir 03_Atlas_Core/enrichment/<run> [--decisions 03_Atlas_Core/enrichment/<run>/review-decisions.json]
python -B -X utf8 08_Tools/extraction/enrich.py dry-run --input <scope-input> --candidates <candidates> --decisions <review-decisions> --core 03_Atlas_Core/data --website-data 04_Website/src/data --out-dir 03_Atlas_Core/enrichment/<run>
python -B -X utf8 -m unittest discover -s 08_Tools/extraction -p "test_enrich.py"
```

`collect` is the only step that needs the workspace-only editorial files; it records their SHA-256 and copies ids, labels, glosses and locators, not source text. `build` exits 1 on any error and is byte-stable. The tests rebuild the committed pilot and fail if any committed output differs, so CI catches a hand-edited report.

Stage 6 preparation (gates, reserved IDs, candidate Core, website preview) is `08_Tools/extraction/ingest_plan.py`; see `03_Atlas_Core/ingestion/README.md`.

## Outputs per run (`03_Atlas_Core/enrichment/<run>/`)

| File | Use |
|---|---|
| `scope-input.json` | Portable slice of approved concepts, items and relationships |
| `hints.json` | Lexical hints for discovery; not evidence |
| `candidates.json` | Discovery output: classes, placements, relationships, type audit, rejected ideas, unresolved questions |
| `review-decisions.json` | Review ledger: reviewer and independence, the reviewed batch's case ids, and one decision per case (accept, change, reject or hold; verified or conditional; rationale; what it produced) |
| `validation.json` | Errors, warnings and metrics |
| `REPORT.md` | Coverage before and after, classification depth, every candidate with its evidence, type-audit changes, rejected ideas, unresolved items |
| `review-batch.json` and `.md` | Every `CASE-`; the Markdown lists only cases still open after review |
| `integration-dry-run.json`, `INTEGRATION_DRY_RUN.md` | Projection onto Core and the renderer data: contract checks, renderer measures, and what ingestion still needs |
| `strength-judgments.json`, `strength-assessment.json`, `STRENGTH_ASSESSMENT.md` | Relationship strength rubric 1 ([STRENGTH_RUBRIC.md](STRENGTH_RUBRIC.md)): hand-written relevance judgments, the four recorded dimensions per edge, and the layout strength the dry run uses |
| `layout-comparison.json` | Layout of the reviewed graph with and without assessed strengths, run on PR 34's layout code (`layout_compare.cjs`) |
| `node-type-definitions.json` | Record of the one-line definitions for the 20 Core node types, adopted into the Core vocabulary (0.2.2) on 2026-12-10 |
| `strength-judgments.json`, `strength-assessment.json`, `STRENGTH_ASSESSMENT.md` | Relationship strength rubric 1 ([STRENGTH_RUBRIC.md](STRENGTH_RUBRIC.md)): hand-written relevance judgments, the four recorded dimensions per edge, and the layout strength the dry run uses |
| `layout-comparison.json` | Layout of the reviewed graph with and without assessed strengths, run on PR 34's layout code (`layout_compare.cjs`) |
| `node-type-definitions.json` | Record of the one-line definitions for the 20 Core node types, adopted into the Core vocabulary (0.2.2) on 2026-12-10 |
| `preview.html` | Local graph preview, no network, not part of the website |
| `CHANGE_PROPOSAL.md` | Short reader-facing summary of the run |

## Metrics

- Semantic coverage: share of scoped staged concepts with at least one typed semantic relationship, before (approved only) and after (pending candidates), then with class membership and with blocked candidates cleared. Navigation is never counted as a semantic relationship.
- Classification depth: navigation steps from a concept to the Human geography root, and how many concepts sit directly under a discipline anchor.

## Review protocol

1. Claude runs 4a to 4c, opens a branch and PR, and posts the review batch to a GitHub issue.
2. The reviewer answers each case by id. Decisions are recorded in `review-decisions.json` and applied to `candidates.json`; `build --decisions` fails unless every case of the reviewed batch has exactly one decision, every result exists, and no relationship is left `pending`. A changed candidate gets a new id; the superseded one stays as `rejected` for traceability unless its endpoint left the graph.
3. `dry-run` projects the reviewed graph onto Core and the website data and fails on any blocking contract problem.
4. Accepted items go into the ingestion inputs only after independent or owner confirmation of provisional acceptances, with controller-allocated IDs and the existing checks. Core changes only through ingestion.

## Local graph preview

`preview.html` is self-contained. Core, staged, class and awaiting-review nodes are styled apart; the navigation, class, approved and candidate edge layers toggle independently; candidate edges are styled by tier (solid textbook, dotted external, dashed inferred, faint blocked). Hovering an edge shows its type, tier, status and rationale. It supports drag, spring pan and pinch, a Thai and English switch, reduced motion and both colour schemes. It is a review aid, separate from the renderer work on draft PR 34.

## Limits

- Discovery is AI-assisted, so its recall depends on what the reader noticed; the validator checks admissibility, not truth or completeness.
- External support in the pilot is encyclopedic only (Wikipedia, with revision ids). The reviewer should confirm it against an authoritative geography text.
- Concepts decided with zero approved items stay in `not_staged`; candidates touching them are blocked.
