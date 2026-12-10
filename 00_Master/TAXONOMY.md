# Taxonomy and branching principles

Permanent rules for every extraction, editorial, ontology, ingestion and renderer session (owner brief, 2026-12-10).

## Knowledge decides classification

Owner principle (2026-12-10): follow the knowledge, not the book. Use the textbook for classification only up to a point. Where its grouping conflicts with established academic knowledge, the textbook is wrong and the taxonomy follows the knowledge. Textbook claims and their relationships stay as source records with provenance; only the classification changes. Record the basis of such a move (a credible reference, or "Claude knowledge" where none was retrieved) and keep it provisional.

## Contested classifications are kept, not forced

Owner principle (2026-12-10): where scholarship is genuinely divided, keep both. Give the concept every defensible membership, choose one as the primary parent (its map position), and record a `classification_note` that names the disagreement, with a source for each view where one was retrieved. Say so when none was. The renderer shows the note as a footnote and lists the concept under each parent. This applies to real academic disagreement only: a textbook error is corrected (above), and ordinary overlap is a plain secondary membership. The field is defined in `03_Atlas_Core/README.md`; notes live in `classification_notes` in the taxonomy overlay.

## Structure

1. Keep the six primary branches. Organize progressively: discipline, subdiscipline, thematic category, concept family, concept, specialization. Use only the levels the content needs.
2. Attach every concept to its most specific academically appropriate parent. Use Wikipedia-style academic classification, not the textbook's table of contents or groupings.
3. Aim for about 4 to 8 direct children. Audit any parent with more than 10. These are guidelines, never quotas.
4. When many related concepts share a broad parent, add a meaningful intermediate family. Do not add single-child categories, redundant umbrellas or levels that only balance a count.
5. A concept has one primary parent and may have any number of secondary memberships. Never duplicate a concept to place it twice. Never change a permanent ID.

## Categories are not concepts

6. A navigation category (`NAV-` id, type `navigation category`) is an editorial container. It has no claims, evidence or semantic relationships, and no permanent G ID. Never invent a textbook statement to justify one. If a family is a real academic concept (nature-based tourism), use the concept itself as the parent.

## Keep layers separate

7. Parent and child express classification only. Contrast, dependency, similarity, influence and cause stay in `relationships`.
8. `includes`, `composes` and `part_of` are not automatically taxonomy. A hybrid that includes nature-based tourism is not its parent.
9. Node type comes from the Core vocabulary definitions, never from depth or position.
10. Relationship strength follows [STRENGTH_RUBRIC.md](STRENGTH_RUBRIC.md): relevance drives proximity; confidence, importance and type stay separate properties.

## Renderer

11. Families become nested neighbourhoods in one continuous world. The world grows with its population; never squeeze a growing branch into a fixed area or replace the graph with disconnected bubbles.

## Working rule for new knowledge

12. Before ingestion, give each new concept a family in `03_Atlas_Core/taxonomy/overlay.json` (or its successor), then run the audit. A parent over 10, a single-child category, a cycle or an unplaced concept needs a fix or a written reason.
13. Put real ambiguities in `03_Atlas_Core/taxonomy/REVIEW_QUEUE.md` with a working default. Mark a self-review as provisional.

```
python -B -X utf8 08_Tools/taxonomy/taxonomy.py audit
python -B -X utf8 -m unittest discover -s 08_Tools/taxonomy -p "test_*.py"
python -B -X utf8 08_Tools/taxonomy/taxonomy.py preview --renderer <04_Website with regions/> --out <dir>
node 08_Tools/taxonomy/layout_metrics.cjs <dir>
node 08_Tools/taxonomy/check_preview.cjs <dir>
```
