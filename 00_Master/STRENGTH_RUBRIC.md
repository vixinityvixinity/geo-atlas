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

### Layout against the unweighted, uniform and shuffled baselines

Measured with PR 34's layout code (`layout_compare.cjs`) on Core plus the staged proposals plus the pilot (444 nodes after the night-01 ingestion, 45 pilot edges; 272 before), seeded from the Core-only layout as production would be. `layout-comparison.json` has the numbers. PR 34's relationship springs were retuned on 2026-12-10 because the first measurement, on the original constants, showed the layout reacting to the existence of a link and not to its strength: with every pilot edge at 0.35 and then at 0.80 the mean linked distance went from 118 to 113 units (ratio 0.96).

| Condition (identical layout settings) | Mean linked distance | Strength to distance correlation |
|---|---|---|
| Unweighted (null strength, weak default) | 139 | -0.22 |
| Uniform (every edge at the mean assessed value, 0.62) | 95 | -0.12 (the structural baseline: strong edges are mostly siblings) |
| **Assessed** | **89** | **-0.55** |
| Shuffled (assessed values reassigned, 12 seeded runs) | 89 ± 4 | -0.40 ± 0.10 (the layout's response to whatever it is given) |
| All 0.35, then all 0.80 (dose response) | 122, then 71 | ratio 0.58 |

- **The layout now responds to strength.** Raising every link from 0.35 to 0.80 shortens linked distances by 42 percent (ratio 0.58, previously 0.96); on Core plus staged the same test gives 0.64 (previously 0.85) and `layout-check.cjs` fails above 0.8. Mean linked distance by assessed strength: 0.80 edges 62 units (18 edges), 0.65 edges 106 (16), 0.50 edges 131 (3), 0.35 edges 102 (8). The two middle tiers are small and mixed, and the 0.35 tier is mostly the five village forms that share one parent, so tree placement pulls them together regardless; read the 0.80 against the rest, not the tiers one by one.
- **The shuffled control is not a failure.** A shuffled assignment correlates about as strongly with distance as the assessed one, because the layout follows whatever strengths it is handed. That is the intended property. What the assessed values add is that the pull follows relevance judged from the textbook, and the strongest ties are the definitional ones.
- **Spacing and clusters.** Nearest pair 23.6 units (threshold for dot overlap 12), no pair under 20, every parent with three or more children keeps at least 23.6 units of clearance, so expanding a cluster has room. The 4-unit pair seen earlier came from the v0.3 site layout, which needs seeds at ingestion; PR 34 computes positions itself.
- **Stability.** Core nodes keep their positions when the pilot arrives: seeded median shift 9.5 units (max 25.3), against 8.2 (max 22.2) before the retuning. Layout is deterministic.
- **Interdisciplinary links.** Edges between different top-level branches are pulled closer (mean about 93 units, previously about 130) and the pilot does not move them (base 93.2, assessed 92.9). Branch coherence stays between 0.81 and 0.97 on every dataset.
- **Mobile.** Only layout constants changed, so drawing cost is unchanged. Layout time is the same or slightly faster (262 nodes 63 ms, 666 nodes 195 ms, 5,000 nodes about 1,030 ms in Node on desktop CPU; no physical-phone measurement exists).
