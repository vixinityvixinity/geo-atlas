# TGeo Atlas Core 0.2.0

A portable data foundation for the private atlas. This is a data-layer release, not a new graphical viewer or a scientific audit. The original viewer and original pilot ZIP have not been modified. The latest Dune Wind Lab bundle was not available here; its reported legacy `dunes` link has been registered, but its entrypoint is deliberately null until that bundle is supplied.

## Data contracts

All files are UTF-8 JSON, local/offline, with `data/manifest.json` serving as entrypoint. Permanent IDs must not depend on labels or classification. Existing G000001–G000026 IDs are preserved. Viewer-only concepts received G000027–G000071. A concept has one primary category for navigation and may have additional memberships. Category parent lists support multiple parents and must remain acyclic. Navigation links are editorial containment, not scientific subtype assertions. A spatial cluster has a local anchor and optional parent cluster. Cluster membership and coordinates may change independently of the taxonomy. The 47 original positions are only layout seeds; unpositioned pilot nodes require a future layout engine. No distance or weight is a scientifically measured quantity.

| File | Meaning |
|---|---|
| concepts.json | Permanent IDs, labels/aliases, type, provenance, review state, source evidence and optional summary |
| id_aliases.json | Namespaced old ID to canonical ID mapping |
| categories.json / memberships.json | Subject ontology and primary/secondary navigation membership |
| navigation.json | Editorial parent-child navigation links (separate from science) |
| relationships.json | Typed concept connections, evidence, scientific status, display eligibility and provisional layout strength |
| clusters.json / spatial_memberships.json / layout.json | Independent nested spatial arrangement and position seeds |
| sources.json / coverage.json | Nine source-volume identities and actual sampled coverage |
| claims.json | Original claims and flags, including excluded/questionable assertions |
| assets.json | Optional visual assets and launch metadata, attached to permanent concepts |
| vocabulary.json | Accepted concept, relation and asset types |

Relationship visibility `verified` requires scientific_status `verified`. `provisional` is suitable for an explicitly marked exploration mode. Neither the original viewer demonstration nor the source pilot has undergone full scientific review. Default scientific display should exclude provisional edges. Subject navigation can still operate independently. The policy does not constitute scientific validation. Some legacy viewer edge phrases are retained verbatim alongside normalized types; normalization remains provisional.

## Classification notes (contested classifications)

A concept record may carry an optional `classification_note` when scholarship is divided about where it belongs (rule in [TAXONOMY.md](../00_Master/TAXONOMY.md)). No production record has one yet; the taxonomy proposal adds them to its preview, and ingestion must copy them when those families are admitted.

```json
"classification_note": {
  "status": "contested",
  "summary": {"en": "...", "th": "..."},
  "views": [{"parent": "<concept id>", "position": {"en": "...", "th": "..."}, "source": {"title": "...", "url": "https://..."}}],
  "discussion": null
}
```

There are two or more views with different parents, the primary navigation parent is one of them, and every other view parent is a secondary membership. `source` and `discussion` are `null` when no source was retrieved.

## Headings

`headings.json` holds editorial containers that regroup some direct children of one navigation parent: `{id: "NAV-...", label: {en, th}, parent, members[], origin, status, label_th_status}`. They are not concepts and carry no claims or relationships. `navigation.json` stays concept-to-concept; consumers that want the grouped tree apply headings on top (the regions renderer and the taxonomy audit do, the world renderer does not). `validate.py` requires two or more children and that each member is already a child of the heading's parent. Deleting the entries restores the ungrouped tree.

## Relationship vocabulary and semantics

`vocabulary.json` lists each relationship type with a one-line description. A type may also declare `relationship_semantics`, a machine-checked contract that the Core checks (`08_Tools/verification`, `check_references`) enforce: `domain` and `range` (the node types allowed at the source and target; a symmetric type may run either way), `requires_evidence` (at least one evidence record), `acyclic` (no cycle among links of that type), `label_th`, `inverse_label` and `inverse_label_th` for rendering, and a `renderer` hint. Types without semantics, which is every type before 0.2.1, are checked by name only, so older data stays valid.

Version 0.2.1 (adopted 2026-12-09 on the owner's instruction) adds three directed types, all with `requires_evidence`:

| Type | Direction and meaning | Domain, range | Not to be used for |
|---|---|---|---|
| `explains` | A theory or model gives an account of why or how a phenomenon, process or classification arises. Inverse: explained by. | theory or model, to phenomenon, process, classification or concept | Causes: use `drives` or `contributes_to`. It asserts no mechanism. |
| `builds_on` | A later theory or model develops from an earlier one (intellectual lineage). Inverse: basis for. Acyclic. | theory or model, to theory or model | Prerequisites: use `depends_on`. |
| `counteracts` | A process or mechanism works against another process or its outcome through a stated mechanism. Inverse: counteracted by. | process or mechanism, to process or phenomenon | Contrast: use `contrasts_with`. A negative correlation alone is not enough. |

Renderer behavior (the renderer itself is owned by PR 34 and needs no change to stay compatible): the three types draw as directed connections and list under Connections with their type name; the inspector may show `inverse_label` when the viewed concept is the target. They carry no prerequisite weight, so none of them raises a concept's foundation score, and they exert layout force only through an assessed `strength` (null or 0 means none), exactly as every other type.

## Node type definitions

Version 0.2.2 (adopted 2026-12-10 on the owner's instruction) adds `node_type_definitions` to `vocabulary.json`: one sentence for each of the 20 node types. The Core check `node-type-undefined` fails when a declared type has no definition, and `node-type-definition-unknown` and `node-type-definition-short` guard the rest. Eight types have no Core concept yet (entity, mechanism, classification, theory, event and others); their reading comes from the enrichment pilot, recorded in `03_Atlas_Core/enrichment/pilot-development-settlement/node-type-definitions.json`. The definitions describe how types are used, so a concept is typed by what it is: a kind of settlement or a group in a country classification is an `entity`, the scheme itself a `classification`.

## OCR ingestion contract

The ingestion tool in `08_Tools/atlas_ingest.py` reads the native OCR checkpoints and Fact Audit exports. Page identity uses `source_id` and `pdf_page`, with printed pagination retained as metadata. Scan verification, source claims, scientific findings and ontology assignments have separate review inputs. See [INGESTION.md](INGESTION.md) for the worksheet, approval, snapshot and rollback contracts.

## Visual assets

Assets have their own IDs, one or more attached concept IDs, kind, placement/display preference, review/status, and optional file reference. The five pilot figures are references to original scans, not image files. Simulation V000006 targets G000015 (Dune), and the compatibility mapping resolves `viewer-v01:dunes` to that concept. To integrate the actual lab, inspect its manifest and use a verified relative entrypoint. A future simulator manifest should record model class (illustrative, quantitative, dynamical), variables, units, assumptions, limitations, references, and optional challenge definitions. Never represent a static sketch as dynamic terrain evolution.

## Commands

Python 3, no additional libraries required.

```sh
python validate.py
python -m unittest -v test_core
python lookup.py dunes
python lookup.py G000006
```

Optional reproducible migration (requires the two original artifacts):

```sh
python build_core.py /path/to/atlas_data_v01.zip /path/to/geography_concept_space.html output_directory
python validate.py output_directory
```

The migration is for the exact original v0.1 inputs, not arbitrary JavaScript or future releases. Do not use it on new atlas records; future migration/import tools must preserve issued IDs.

## Scope and limits

71 canonical concepts (26 original pilot records and 45 additional viewer-only records), 47 legacy ID aliases, 29 subject categories, 29 provisional spatial clusters, 56 navigation links, 37 provisional semantic relationships, 3 source claims, and 6 visual asset records. The source pilot is selective visual extraction of section 3.5, printed pp. 49–52 of Physical Geography, not complete textbook coverage. The other records are demonstrations; no OCR content has been imported. Ten automated structural tests passed. There is no live viewer migration, mobile testing, OCR ingestion or simulation execution in this release.
