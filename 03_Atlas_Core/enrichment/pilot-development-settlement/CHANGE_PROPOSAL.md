# Ontology change proposal: Development and Settlement geography (V2, reviewed)

Status: reviewed proposal. Claude is acting lead and recorded the review as a provisional self-review, not an independent one. Nothing here changes Core, and no permanent IDs are allocated. Evidence for every item: [REPORT.md](REPORT.md). Decisions: [review-decisions.json](review-decisions.json). Open cases: [review-batch.md](review-batch.md). Integration check: [INTEGRATION_DRY_RUN.md](INTEGRATION_DRY_RUN.md).

## What the review decided (53 cases: 30 accept, 22 change, 1 hold)

1. **Development theories** under Development: the five theories of textbook section 2.2, accepted.
2. **Settlement geography** as a navigation category under Human geography, with Urban geography as a child. **Settlement patterns** sits inside it, with dispersed settlement admitted and clustered settlement blocked on HUM-01 p.90. **Village morphology** sits under Settlement patterns with four non-exclusive village forms.
3. **Dependency theory contrasts with Modernization theory**, accepted with the qualifier that they are opposed explanations, not a subtype.
4. Precise predicates: central place theory *explains* the settlement hierarchy, the theory of imperialism *explains* imperialism, and bid-rent theory *builds on* von Thünen (G000073). All three wait for the proposed schema extension (`explains`, `builds_on`, `counteracts`).
5. Every causal or contextual link now carries a qualifier (for example "in LEDCs", "within the four-stage MEDC model").
6. Editorial overlay: one consolidated Residential pattern; Improved communications and Hierarchical settlement model become index-only, with their statements kept as evidence; the "sustainability" alias is removed from Sustainable development.
7. Rejected: Urban problems includes slum (slums are settlement areas, not a problem in themselves), the urbanization subtype claim, and the link through the index-only heading. Held: GDP (needs a property endpoint), the hierarchical model contrast, and the LEDC versus MEDC contrast.
8. Type audit: all rows decided individually. 28 changes accepted, peak land value intersection stays `concept`.

## Effect

| | Before | After review (live) | If blocked items clear |
|---|---|---|---|
| Staged concepts with a semantic relationship | 21 of 52 (40%) | 37 of 52 (71%) | 44 of 52 (85%) |
| Concepts attached directly to a discipline anchor | 52 | 23 | 23 |
| Mean and maximum classification depth | 1.9 and 2 | 2.69 and 4 | 2.69 and 4 |

## Owner decisions needed

- Authorize, or not, a bounded extraction of HUM-01 pdf p.90 only. It unblocks clustered settlement and the linear village.
- Adopt, or not, the three proposed relationship types in the Core vocabulary.
- Confirm the provisional acceptances (or leave them for ChatGPT) before any ingestion with permanent IDs.
