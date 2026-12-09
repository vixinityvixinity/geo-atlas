# Post-editorial ontology enrichment

Stage 4 of the knowledge chain. It turns editorially approved extraction output into reviewable ontology structure (intermediate classes, navigation placements, cross-passage relationships and node-type corrections) before anything is ingested into Core.

```
1 extract (readers) -> 2 gate (validators) -> 3 editorial review
  -> 4 ontology enrichment: 4a collect (Python) -> 4b discovery (AI-assisted) -> 4c build and validate (Python)
  -> 5 ontology review (ChatGPT or a person, by CASE id) -> 6 ingestion (controller-allocated IDs) -> Core
```

## Three separated responsibilities

| Step | Who | Output | May decide |
|---|---|---|---|
| 4a `collect` | Python, deterministic | `scope-input.json` | Nothing: a portable slice of approved items, concepts and relationships |
| 4b discovery | AI-assisted (Claude), by hand | `candidates.json` | Only what to *propose*, each with tier, evidence, rationale and review status |
| 4c `build` | Python, deterministic | `validation.json`, `REPORT.md`, `review-batch.*`, `preview.html` | Whether a candidate is admissible for review; never whether it is true |
| 5 review | ChatGPT or a person | answers by `CASE-` id | Accept, reject or change |

`hints` (lexical heuristics: shared head nouns, MEDC/LEDC label pairs) is an optional aid for 4b. Its output says so: a hint is never evidence. Shared words and shared category membership are not grounds for a semantic relationship, and the validator cannot be satisfied by them, because every candidate must cite items or sources.

## Boundary

- Input: only editorially approved items, relationships and classification decisions, plus current Core. Held, withdrawn and pending items never enter. Unreviewed pages may be cited only at the `textbook_unreviewed` tier, which is always blocked.
- Output: a proposal. Not Core data, no permanent IDs. Provisional ids are content hashes with the `ENR-` prefix (`relationship_id`, `class_id` in `enrich.py`), so the same proposal keeps its id across runs.
- Taxonomy (navigation), semantic relationships and layout stay independent. Class membership and navigation placements are reported separately from semantic relationships, and coverage is measured both with and without them.
- Existing permanent IDs (for example G000073 for von Thünen), aliases and editorial decisions are reused, never reopened. A class that duplicates a Core label or alias is an error.
- No relationship is proposed to raise connectivity. Concepts that remain unlinked are listed in the report.

## Provenance tiers

| Tier | Meaning | Required evidence | Review status |
|---|---|---|---|
| `textbook` | Stated or directly structured by approved passages | Approved item ids, including one mapped to each staged endpoint | `pending` |
| `external` | Supported by an outside reference, not stated in approved passages | At least one citation: https `url`, `title`, `source_class` (encyclopedia, textbook_cited, academic, agency), `locator`, verbatim `quote` (300 characters or fewer), `accessed` date; `revision` where the source has one | `pending`; encyclopedia-only support raises a warning so the reviewer confirms against an authoritative text |
| `inferred` | Follows from two or more approved passages that do not state it together | Two or more approved items | `pending` |
| `textbook_unreviewed` | Stated on a page that has not passed editorial review | `unreviewed_locators` (source, page, locator, note) | Must be `blocked_on_editorial` |

Other rules the validator enforces: relationship types come from the Core vocabulary; `associated_with` is allowed only at the textbook tier, so it cannot be used as a catch-all for external ideas; rationales are at least 40 characters; no self links, duplicates or repeats of approved relationships; no hierarchy cycles through relationships, classes and placements; any endpoint that is not staged must be blocked; every scoped staged concept has exactly one type-audit row with a type from the vocabulary; every rejected idea gives a reason; a class needs a Thai label, two or more members and a parent that exists.

## Commands

From the repository root, with the bundled Python on the Windows workspace:

```powershell
python -B -X utf8 08_Tools/extraction/enrich.py collect --editorial <editorial-decisions-dir> --core 03_Atlas_Core/data --proposals 08_Tools/extraction/registry/proposals.json --out 03_Atlas_Core/enrichment/<run>/scope-input.json
python -B -X utf8 08_Tools/extraction/enrich.py hints   --input 03_Atlas_Core/enrichment/<run>/scope-input.json --out 03_Atlas_Core/enrichment/<run>/hints.json
python -B -X utf8 08_Tools/extraction/enrich.py build   --input 03_Atlas_Core/enrichment/<run>/scope-input.json --candidates 03_Atlas_Core/enrichment/<run>/candidates.json --core 03_Atlas_Core/data --out-dir 03_Atlas_Core/enrichment/<run>
python -B -X utf8 -m unittest discover -s 08_Tools/extraction -p "test_enrich.py"
```

`collect` is the only step that needs the workspace-only editorial files; it records their SHA-256 and copies ids, labels, glosses and locators, not source text. `build` exits 1 on any error and is byte-stable. The tests rebuild the committed pilot and fail if any committed output differs, so CI catches a hand-edited report.

## Outputs per run (`03_Atlas_Core/enrichment/<run>/`)

| File | Use |
|---|---|
| `scope-input.json` | Portable slice of approved concepts, items and relationships |
| `hints.json` | Lexical hints for discovery; not evidence |
| `candidates.json` | Discovery output: classes, placements, relationships, type audit, rejected ideas, unresolved questions |
| `validation.json` | Errors, warnings and metrics |
| `REPORT.md` | Coverage before and after, classification depth, every candidate with its evidence, type-audit changes, rejected ideas, unresolved items |
| `review-batch.json` and `.md` | One `CASE-` per decision; the Markdown is the ontology-review issue body |
| `preview.html` | Local graph preview, no network, not part of the website |
| `CHANGE_PROPOSAL.md` | Short reader-facing summary of the run |

## Metrics

- Semantic coverage: share of scoped staged concepts with at least one typed semantic relationship, before (approved only) and after (pending candidates), then with class membership and with blocked candidates cleared. Navigation is never counted as a semantic relationship.
- Classification depth: navigation steps from a concept to the Human geography root, and how many concepts sit directly under a discipline anchor.

## Review protocol

1. Claude runs 4a to 4c, opens a branch and PR, and posts the review batch to a GitHub issue for ChatGPT.
2. The reviewer answers each case by id: `accept`, `reject` or `change: …`, and confirms external citations against an authoritative text where the validator warned.
3. A later run applies the decisions. Accepted items go into the ingestion inputs, where controller-allocated IDs and the existing checks apply. Rejected ideas move to `rejected` so they are not proposed again.
4. Core changes only through ingestion, never from this stage.

## Local graph preview

`preview.html` is self-contained. Core, staged, class and awaiting-review nodes are styled apart; the navigation, class, approved and candidate edge layers toggle independently; candidate edges are styled by tier (solid textbook, dotted external, dashed inferred, faint blocked). Hovering an edge shows its type, tier, status and rationale. It supports drag, spring pan and pinch, a Thai and English switch, reduced motion and both colour schemes. It is a review aid, separate from the renderer work on draft PR 34.

## Limits

- Discovery is AI-assisted, so its recall depends on what the reader noticed; the validator checks admissibility, not truth or completeness.
- External support in the pilot is encyclopedic only (Wikipedia, with revision ids). The reviewer should confirm it against an authoritative geography text.
- Concepts decided with zero approved items stay in `not_staged`; candidates touching them are blocked.
