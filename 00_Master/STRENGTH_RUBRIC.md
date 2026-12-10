# Relationship strength rubric (version 1)

How a semantic relationship gets the one number the renderer uses for layout attraction. Four things are judged separately and recorded separately. Only the first two decide the number, and each does a different job.

| Dimension | Question it answers | Scale | Changes the layout number? |
|---|---|---|---|
| Conceptual relevance | How tightly are the two concepts coupled in understanding? | 4 definitional, 3 explanatory, 2 stated in context, 1 cross-passage | Yes, it sets the number |
| Evidence confidence | How well is the link supported, and has someone independent confirmed it? | high, medium, low | Only as a gate: low confidence caps the number at 0.35. It never scales it |
| Relationship type | What kind of link is it? | The Core vocabulary type, grouped as structural, causal, explanatory or associative | No. It only cross-checks the relevance judgments |
| Exam importance | How likely is the link to be tested? | 0 to 3, or unassessed | No. It needs cited syllabus or past-paper evidence and has none in the repository yet |

Keeping them apart matters because they fail differently. A `part_of` link can be weakly relevant (one of twelve minor members) and a `contrasts_with` link can be definitional. A well-supported link can be unimportant for the exam, and an exam favourite can rest on one inference. Averaging them would hide all of that.

## Relevance

Two yes/no judgments per edge, answered from the approved passages and the review ledger, with a one-line reason. The relationship type, the evidence and the exam are not consulted for the answer.

1. **Definitional.** Without the other endpoint, the concept is not the same thing: the other is a constituent, a subtype or a defining contrast.
2. **Explanatory.** The textbook's explanation of one endpoint uses the other (a cause, a mechanism, a model or an account), but it is not part of the definition.

A third fact is computed, not judged: both endpoints have an approved item on a page that the link's own evidence cites ("stated in context").

| Level | Rule | Score |
|---|---|---|
| 4 definitional | judged definitional | 0.80 |
| 3 explanatory | not 4, judged explanatory | 0.65 |
| 2 stated in context | neither judgment, and the page fact holds | 0.50 |
| 1 cross-passage | neither judgment, no shared page | 0.35 |

The scores sit inside Core's existing 0.5 to 0.8 band, so edges from different sources stay comparable. They are layout hints, as the vocabulary already says, not scientific claims.

## Evidence confidence

`confidence = min(support, review cap)`.

- **Support.** Strong: stated by the textbook with two or more approved items, or an editorially approved relationship. Moderate: stated with one item, an inference from two or more items, or external support with an academic, agency or cited-textbook source. Weak: an inference from one item, or encyclopedia-only support.
- **Review cap.** Independent review or owner approval: high. A provisional self-review: medium. Flagged for the independent review: low.

An edge below medium confidence may only pull weakly (cap 0.35) until it is confirmed. Because confidence is a gate and not a multiplier, confirming a provisional acceptance later does not move any node.

## Type and consistency checks

Type groups are structural (`includes`, `is_type_of`, `part_of`, `composes`, `exemplifies`), causal (`drives`, `contributes_to`, `modulates`, `counteracts`, `depends_on`), explanatory (`explains`, `builds_on`, `measures`, `maps`, `observed_using`) and associative (`associated_with`, `contrasts_with`, `overlaps`, `occurs_in`, `studied_by`). The assessor lists, without failing, edges whose judgments sit oddly with their group: a structural type not judged definitional, a causal type without an explanatory judgment, an associative type judged definitional. Those are prompts for the reviewer, not corrections.

## Exam importance

Recorded only with evidence: an entry in `exam-importance.json` needs a level from 0 to 3 and at least one evidence row of kind `syllabus`, `past_paper` or `official_guidance` with a locator. Without that the value is `unassessed`. It is intended for study-path ordering and emphasis, never for layout distance. No syllabus or past-paper material is in the repository, so all 45 pilot edges are unassessed.

## Reproducibility

```
python -B -X utf8 08_Tools/extraction/strength.py assess --input <scope-input> --candidates <candidates> --decisions <review-decisions> --core 03_Atlas_Core/data --judgments <strength-judgments.json> [--exam <exam-importance.json>] --out-dir <run>
python -B -X utf8 08_Tools/extraction/enrich.py dry-run ... --strengths <run>/strength-assessment.json
node 08_Tools/extraction/layout_compare.cjs --world 04_Website/world --core 04_Website/src/data --dry-run <run>/integration-dry-run.json --out <run>/layout-comparison.json
```

`strength-judgments.json` is the only hand-written input. The assessor refuses a missing judgment, a judgment for an edge that no longer exists (a changed candidate gets a new id, so its old judgment goes stale) and a reason under 20 characters. Output is byte-stable, and the tests rebuild the committed pilot assessment.

## Pilot result (45 live edges, provisional)

Relevance: 20 definitional, 19 explanatory, 4 stated in context, 2 cross-passage. Confidence: 16 high, 21 medium, 8 low (eight edges capped: the seven flagged for the independent review plus one single-item inference). Strength values: 0.80 (18), 0.65 (16), 0.50 (3), 0.35 (8). The judgments are Claude's self-review and need independent confirmation like every other provisional decision. See `STRENGTH_ASSESSMENT.md` for every edge.

### Layout against the unweighted baseline

Measured with PR 34's layout code on Core plus the staged proposals plus the pilot (272 nodes, 45 pilot edges), seeded from the Core-only layout as production would be. `layout-comparison.json` has the numbers.

- No near-overlaps. The nearest pair of nodes is 23.5 to 23.9 units apart in every variant (the layout's own spacing floor), with no pair under 20 and none under the 12-unit dot-overlap threshold. Every parent with three or more children keeps at least 23.5 units of clearance from foreign nodes, so expanding a cluster has room. The 4-unit pair seen earlier came from the v0.3 site layout, which needs seeds written at ingestion; PR 34 computes positions itself.
- Assessed strengths pull linked pairs together: mean distance across the pilot edges is 124 units against 141 unweighted. Core nodes move a median of 8 units, about the same as without the pilot.
- **The gradation barely reaches the layout.** Shuffling the same strength values among the same edges (12 seeded runs) gives a mean distance of 122 ± 6 and a strength-to-distance correlation of -0.14 ± 0.16, indistinguishable from the real assignment (124, +0.03). The gain over the unweighted layout comes from edges attracting at all (null strength gets a weak default of 0.15), not from which edge is stronger. With a spring rest length of 94 to 148 units against typical linked distances near 120, and tree placement dominating, a 0.80 edge and a 0.35 edge behave much alike. Changing the spring constants is a renderer design decision in PR 34, so it is recommended, not done, and the strengths stay useful for the Connections panel and for study-path ordering.
