# Phase 2 reader protocol (knowledge extraction)

One reading pass per page. Read your packet, view each page image once, write ONE JSON file.
`extract.py build` copies the source wording from the line numbers you cite, issues IDs and
attaches Fact Audit records. So never retype Thai text that the OCR already has right, never
invent G-IDs, and do not re-research or re-audit any claim. No web searches, no other files.

## Output file

```json
{"pages": [
  {"page": "PHYS-01-p0026", "page_kind": "body", "printed_page": "10", "note": null,
   "items": [
     {"n": 1, "t": "process", "L": "4-7", "th": "การพาความร้อน", "en": "Convection", "g": "Heat transfer by moving fluid drives plate motion", "c": "new:convection"}
   ],
   "rels": [{"s": "new:convection", "type": "drives", "to": "new:plate-motion", "e": [1], "basis": "source"}]
  }],
 "concepts": [
   {"key": "new:convection", "en": "Convection", "th": "การพาความร้อน", "type": "process", "category": "cat-geo", "synonyms": [], "why": "mechanism reused across topics"}
 ]}
```

Relationship rows use `s` (source/from), `type`, `to`, `e` (item numbers) and `basis`.
`page_kind`: body, figures, exercises, front_matter, title, bibliography, blank, other.

## Items

Cover ALL meaningful geographical knowledge on the page, ordinary and correct content included:
concepts, definitions, terms, processes, mechanisms, causal statements, classifications, models,
theories, principles, methods, formulas, examples, case studies, distinctions, limitations,
prerequisites, facts, and every figure, map, table and photograph. Skip running headers, page
numbers, credits and exercise answer options (an exercise block gets at most one `example` item
if it applies knowledge).

- `t`: concept, term, definition, process, mechanism, model, theory, principle, method,
  classification, formula, diagram, map, table, illustration, example, case_study, fact, causal,
  distinction, limitation, prerequisite.
- `L`: paddle OCR line numbers supporting the item, e.g. "4-7" or "4-5,9". Cite tightly.
  Together the items should cite every informative line.
- `th`, `en`: normalized Thai term and English term. Required for concept, term, definition,
  process, mechanism, model, theory, principle, method, classification. Optional otherwise.
- `g`: required. Short English gloss of what the SOURCE says (max ~25 words). Do not silently
  correct the source in the gloss.
- `c`: concept mapping. An existing G-ID, or "new:<kebab-key>" declared in `concepts`, or null
  (index only). Definitions, examples and numbers attach to the concept they are about; they do
  not get their own concept.
- `fix`: ONLY when the cited OCR lines are materially wrong where it matters (a term, number,
  formula) or a visual label is missing from OCR: the corrected original wording exactly as
  printed on the scan, for those lines only.
- `loc`: optional short locator, e.g. "Figure 3.33 legend", "box: ชวนคิด", "section 3.1".
- `concern`: optional. A suspected scientific error NOT already listed in an AUDIT line. State it
  briefly; do not correct or research it.
- `audit`: optional list of claim IDs from AUDIT lines that this item restates. Quarantined
  (`quarantined_unresolved`) claims must stay unestablished: never restate them as fact.

## formula items

`"formula": {"notation": "N = (B - D) + (I - E)", "variables": [{"symbol": "B", "meaning": "births", "unit": null}], "assumptions": "... or null", "applicability": "..."}`
Notation exactly as printed (check the image; OCR mangles formulas). A worked calculation that is
not a general formula is an `example`.

## diagram / map / table / illustration items

`"visual": {"subject": "...", "purpose": "what a learner should get from it", "concepts": ["new:x", "G000015"]}`
Record the figure number in `loc`. Do not describe artwork for its own sake; do not draw replacements.

## relationships

Only ties the page supports. `type` from the packet's vocabulary (respect its direction).
`basis: source` when the text or figure states it; `inferred` when you derive it. If no vocabulary
type fits, use "proposed:<name>" (e.g. "proposed:precedes"). `e` lists item numbers on this page.

## concepts (proposals)

Only distinct ideas a learner would want as a node. Avoid fragments (single examples, numbers,
places mentioned once). Prefer an existing G-ID whenever it fits. Fields: `key`, `en`, `th`
(both required), `type` (a node type from the packet), `category` (a packet category ID; if none
fits use null and add `gap` explaining the missing category), `synonyms`, `why`.

Write compact JSON (no commentary outside the file). Make sure it parses.
