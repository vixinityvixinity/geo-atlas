# Descriptions for the provisional fill concepts

Each description is 1 to 3 of the concept's own findings, shown verbatim. Core stores only their ids (`description_findings`), which keeps the site fast. A model only chose and ordered them. They are as reliable as those findings: single-model checked and provisional. English only.

- Targets: 3,330 concepts from the fill ingestion
- Written: 3322 (2956 open with a definition, 366 describe without defining)
- Left without a description: 8
- No source: 0 (every target has at least one finding; nothing was fetched)
- Haiku refused 39; Sonnet rechecked those 39
- API spend: $0.168 of $3.00 (claude-haiku-5-5 $0.149, claude-sonnet-5-5 $0.019), estimated from 525460 input and 194824 output tokens
- Local models and GPU: not used

Selection quality was not independently sampled. Reproduce with `python 08_Tools/descriptions/compose.py apply --check`.

## Without a description

- G000992 Tidal power: only explains tides, not tidal power generation
- G001380 Mixed-use development: statements lack definition; only megaprojects, criticism, research gaps
- G001453 Earth observation satellite: only about data costs, not what satellites are
- G001520 Food system: statements about trends and pressures, not the system itself
- G002417 Clear-air turbulence: only vague airline cost remark, not about turbulence itself
- G002595 Street: about Happy Street events, not streets generally
- G002726 Lessepsian migration: about canal water flow, not the migration
- G003712 Föhn cloud: only a spelling variant
