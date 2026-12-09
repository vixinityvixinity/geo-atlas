# Post-editorial ontology enrichment

Stage 4 of the knowledge chain. It turns editorially approved extraction output into reviewable ontology structure before anything is ingested into Core. It is deterministic and calls no model; the model-heavy work stays with the readers and with ChatGPT's ontology review.

```
1 extract (readers)  ->  2 gate (validators)  ->  3 editorial review (items, relationships, classification)
   ->  4 ontology enrichment (this stage)  ->  5 ontology review (ChatGPT)  ->  6 ingestion (controller-allocated IDs)  ->  Core
```

## Boundary

- Input: only editorially approved items, approved relationships and classification decisions, plus current Core. Held, withdrawn and pending items never enter.
- Output: a *proposal*. It is not Core data, adds no source claims and allocates no permanent IDs. Provisional identifiers use the `ENR-` prefix; permanent `G` IDs come from the controller at ingestion.
- Taxonomy (categories and navigation), semantic relationships and spatial layout stay independent. This stage proposes taxonomy and relationships only; layout is untouched.
- Existing permanent IDs, aliases and the approved ontology decisions on PR 31 are reused, never reopened. A staged concept whose normalised label matches a Core label or alias is an error finding.
- Ambiguity is batched, not decided: each case gets a stable `CASE-` id and goes to ChatGPT ontology review through one GitHub issue.

## What it does

| Rule | Output | Confidence |
|---|---|---|
| `category-anchor` | Navigation parent for every staged concept: the decided parent, else its category anchor | high |
| `scope-category` | Add a category when a scope's concepts live in a broader category than their own subject (a proposed `cat-…`, its parents and children, which concepts move) | medium |
| `proposed-category-anchor` | Placement of moved concepts under the proposed category's anchor, whose permanent ID is still to be issued | medium |
| `shared-head-noun` | Intermediate grouping concept when siblings under one parent share a head noun (three or more; two for theory and model heads). Skipped when the head noun is itself a member | low |
| `head-concept-link` | Variants such as *Re-urbanization* linked to the base concept *Urbanization*; the reviewer picks the specific type or rejects | low |
| `variant-pair` | MEDC and LEDC label pairs: contrast candidate, flagged when the editorial case already asks whether they are one concept | low |
| `cross-category-relationship` | Secondary category membership when a source-basis relationship crosses categories. Hierarchical types are medium; other types are low and weakest. Inferred relationships never produce one | medium or low |

Findings (problems with the staged graph, not proposals): unknown relationship type or endpoint, self links, duplicate links, hierarchical cycles, redundant transitive links, node type outside the Core vocabulary, unknown category, missing Thai label, Core label duplicates, near-duplicate labels, label-head versus type mismatch, isolated concepts.

Not done, on purpose: no relationship strengths, no scientific claims, no Wikipedia-style gap filling. Gap filling needs a reliable source check and belongs to ontology review; the grouping and category cases are the data-driven prompts for it.

## Commands

From the repository root, with the bundled Python on the Windows workspace:

```powershell
python -B -X utf8 08_Tools/extraction/enrich.py collect  --editorial <editorial-decisions-dir> --core 03_Atlas_Core/data --proposals 08_Tools/extraction/registry/proposals.json --out 03_Atlas_Core/enrichment/<run>/scope-input.json
python -B -X utf8 08_Tools/extraction/enrich.py enrich   --input 03_Atlas_Core/enrichment/<run>/scope-input.json --core 03_Atlas_Core/data --out-dir 03_Atlas_Core/enrichment/<run>
python -B -X utf8 08_Tools/extraction/enrich.py validate --input <scope-input> --proposal <proposal> --core 03_Atlas_Core/data
python -B -X utf8 08_Tools/extraction/enrich.py preview  --input <scope-input> --proposal <proposal> --core 03_Atlas_Core/data --out <preview.html>
python -B -X utf8 -m unittest discover -s 08_Tools/extraction -p "test_enrich.py"
```

`collect` is the only step that needs the workspace-only editorial decision files. Its output carries ids, labels and locators, no source text, and records the SHA-256 of each input. Everything after it runs from committed files, so CI and ChatGPT can reproduce a run. Output is byte-stable: same input, same bytes.

Scopes are data (`SCOPES` in `enrich.py`): a set of categories plus optional keyword pulls from a broader category. Adding a scope is a data change; add a regression test for any new rule.

## Outputs per run (`03_Atlas_Core/enrichment/<run>/`)

| File | Use |
|---|---|
| `scope-input.json` | Portable slice of approved concepts, items and relationships for the run |
| `proposal.json` | Findings and proposals (placements, categories, groupings, memberships, relationship candidates) |
| `review-batch.json` and `.md` | Open cases by `CASE-` id; the Markdown is the body for the ontology-review issue |
| `preview.html` | Local graph preview, no network, not part of the website |
| `CHANGE_PROPOSAL.md` | Reader-facing ontology change proposal for the run |

## Review protocol

1. Claude runs the stage, validates, opens a branch and PR, and posts the review batch to a GitHub issue assigned to ChatGPT.
2. ChatGPT answers each case by id: `accept`, `reject` or `change: …`. Naming an umbrella concept or approving a category settles its Thai and English labels.
3. A later run applies the decisions. Accepted proposals are copied into the ingestion inputs, where controller-allocated IDs, the claim and item decisions, and the existing ingestion checks apply. Rejected proposals are recorded so they are not proposed again.
4. Core changes only through ingestion, never from this stage.

## Local graph preview

`preview.html` is a self-contained page (data inline, no network). It shows Core concepts, staged concepts, proposed groupings and proposed categories as distinct node styles, with the three edge layers (taxonomy, approved relationships, candidates) toggled independently. Dashed lines are never Core. Nodes drag with continued relaxation, the camera pans and pinches with spring easing, labels thin out at low zoom, and Thai and English labels switch in place. It respects reduced motion and the light and dark schemes. It is a review aid, deliberately separate from the renderer work on draft PR 34, and does not replace it.

## Limits

- Head-noun grouping reads only English labels. Thai wording is not analysed.
- A group's working label is the bare head noun; the real name is the reviewer's call.
- Proposals reflect the label and classification quality of the editorial files. Source wording flagged as unverified OCR is not repaired here.
- Concepts decided with zero approved items are listed under `not_staged` and excluded.
