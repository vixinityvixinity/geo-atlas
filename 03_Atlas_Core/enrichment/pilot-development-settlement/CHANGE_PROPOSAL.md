# Ontology change proposal: Development and Settlement geography (V2 pilot)

Status: proposal for ontology review. Nothing here changes Core, and no permanent IDs are allocated. The full evidence for every item is in [REPORT.md](REPORT.md); the review questions are in [review-batch.md](review-batch.md).

## Process

Candidates in `candidates.json` were found by AI-assisted reading of the approved passages for both scopes, the current Core and cited reference pages. `enrich.py build` then checked each one deterministically (tier, evidence, citation fields, vocabulary, ids, cycles) and produced the report. Lexical hints were consulted but are not evidence. Ideas that rested only on shared words or shared categories were rejected and recorded.

## Headline changes

1. **Development theories** (classification, under Development G000044). The textbook's own section 2.2 lists five theories classified by era: classical, modernization, imperialism, dependency, basic needs. Textbook tier.
2. **Settlement patterns** (classification, under Human geography G000038). Dispersed settlement now; clustered settlement once HUM-01 pdf p.90 clears editorial review. External tier until then.
3. **Village morphology** (classification, under Settlement patterns). Irregular cluster, round, walled and grid villages. The textbook places these under clustered settlement, so the reviewer can reparent the class when that concept is admitted.
4. **Dependency theory contrasts_with Modernization theory.** Textbook tier from HUM-02 pp.159 to 162 (internal factors against external domination, and Hirschman's two Latin American explanations), with Wikipedia corroboration.
5. Cross-passage links: four stages of MEDC urban development, four causes of LEDC urbanization, building blocks of central place theory, bid-rent theory depends on von Thünen (G000073), the primate city and slum link, and others: 28 candidates in all.
6. A type audit of all 55 staged concepts, with 30 corrections (for example village forms to `entity`, threshold and range to `variable`, measuring development to `technique`).

## Effect

| | Before | After (pending candidates) |
|---|---|---|
| Staged concepts with a semantic relationship | 21 of 55 (38%) | 42 of 55 (76%) |
| Concepts attached directly to a discipline anchor | 55 | 22 |
| Mean and maximum classification depth | 1.91 and 2 | 2.67 and 5 |

Twelve staged concepts stay unlinked because no approved passage supports a typed relationship for them.

## Decisions needed

See the Unresolved section of REPORT.md: the HUM-01 p.90 extraction dependency, linear settlement placement, vocabulary gaps ("explains", lineage, counteraction), a possible cat-settlement category, Thai class labels, and confirming the encyclopedic citations against authoritative texts.
