# Ontology change proposal: Development geography and Settlement geography

Status: proposal for ChatGPT ontology review. Nothing here changes Core. Reproduce with the commands in [ONTOLOGY_ENRICHMENT.md](../../../00_Master/ONTOLOGY_ENRICHMENT.md); the machine-readable form is `proposal.json`, the open questions are `review-batch.md`.

## Scope and inputs

Base: GitHub main `1ed8d7f` (Core 72 concepts, 29 categories). Inputs: editorial decisions for Human Geography batches 0003 to 0021, the proposal registry, and Core.

| | Development | Settlement |
|---|---|---|
| Categories read | `cat-development` | `cat-urban`, plus village and settlement concepts filed in `cat-human` |
| Staged concepts with approved items | 12 | 43 |
| Concepts decided with no approved item (excluded) | 1 | 2 |

55 staged concepts rest on 96 approved items; 17 approved relationships touch them (7 contributes_to, 4 associated_with, 2 part_of, 2 exemplifies, 1 contrasts_with, 1 depends_on). No staged label duplicates a Core label or alias. 0 error findings.

## Findings that drive the proposal

1. **Settlement has no home.** Rural settlement patterns (round, walled, grid and irregular cluster villages, dispersed settlement) sit directly under Human geography, while urban settlement concepts sit under Urban geography. Core has no category covering both.
2. **Development already has structure.** The two models in the data (core-periphery, North-South) are already `part_of` Dependency theory by approved relationships, so no umbrella is proposed for them. The five theories are siblings with no common parent.
3. **29 of 43 settlement concepts and 5 of 12 development concepts have no approved relationship.** This is a gap in what the readers extracted, not evidence they are unrelated.
4. **Variants of a base concept are loose.** Urbanization in LEDC and Re-urbanization are not linked to Urbanization.

## Proposed changes

### A. New category: Settlement geography (medium confidence)

- Add `cat-settlement`, label "Settlement geography" (th "ภูมิศาสตร์การตั้งถิ่นฐาน", Thai wording to be confirmed), parent `cat-human`.
- Make `cat-urban` a child of `cat-settlement` as well as of `cat-human`; categories already allow several parents, so Urban geography stays where it is.
- Move five concepts from `cat-human` to `cat-settlement`: round village, grid village, irregular cluster village, walled village, dispersed settlement.
- The category anchor concept needs a permanent ID from the controller. Until then those five placements wait on it.
- Alternative for the reviewer: leave rural patterns under Human geography and only add the grouping in C.

### B. Placements (high confidence)

55 staged concepts get a navigation parent: the decided parent, else the category anchor (`G000042` Urban geography, `G000044` Development). 50 use `category-anchor`, 5 wait on the new anchor.

### C. Grouping concepts (low confidence, four candidates)

| Scope | Head | Members | Reviewer question |
|---|---|---|---|
| Development | theory | Dependency, Modernization, Classical, Theory of imperialism, Theory of satisfaction of basic needs | Umbrella such as "Development theory", or leave as siblings? |
| Settlement | village | round, grid, irregular cluster, walled | Umbrella such as "Village form", or leave as siblings? |
| Settlement | model | hierarchical settlement model, core and frame model | Same question; hierarchical settlement model already has an open editorial case |
| Settlement | theory | Central place theory, bid-rent curve theory | Same question; the pair may belong to different parents |

Each member would be `is_type_of` its group. Working labels are bare head nouns; the real names are the reviewer's.

### D. Relationship candidates (low confidence, three)

- Re-urbanization and Urbanization in LEDC to Urbanization, as `associated_with` pending a specific type. Urbanization in LEDC may instead be a variant of one concept.
- Residential pattern in MEDCs and in LEDCs as `contrasts_with`. This duplicates an open editorial case that recommends merging them into "Residential pattern"; the merge, if accepted, supersedes this candidate.

### E. Secondary memberships (four, weakest signal)

Suburbanization and central-city decline to Population, Urbanization and residential segregation to Economic geography, each inferred only from a source `contributes_to` link that crosses categories. A causal link does not by itself establish subject membership, so the recommended default is **reject** unless the reviewer sees an independent subject-domain reason. Hierarchical links would rate medium; none occur in the pilot.

## Open cases for ChatGPT

Ten, listed by id in `review-batch.md`: the five editorial ontology questions already open in scope (residential pattern pair, Sustainable development alias clash with `G000053`, Improved communications, hierarchical settlement model), four grouping questions and the category question.

## Not proposed

New relationship types, strengths, scientific claims, Wikipedia-style gap concepts, and any change to existing permanent IDs, claims or layout.

## Effect if accepted

Accepted items flow into ingestion inputs with controller-allocated IDs. Core, the website and the renderer data are unchanged by this PR.
