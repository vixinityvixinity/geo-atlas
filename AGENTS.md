# TGeo Atlas workspace

Use this directory as the working root for all TGeo Atlas development. Start with PROJECT.md and MANIFEST.json. Keep source claims separate from corrected knowledge and preserve permanent concept IDs. Use the existing site identity in 04_Website/.openai/hosting.json and retain the canonical URL recorded in the manifest. The project-local Apple Design skill is in 00_Master/Skills/apple-design/SKILL.md.

Multi-agent coordination (ChatGPT controller, Claude engineering) runs through GitHub issues and pull requests at https://github.com/vixinityvixinity/geo-atlas. Read 00_Master/COORDINATION.md for labels, the handoff format and the verification gate before starting work.

For authorized role-addressed `TGEO-MSG` comments, use the [sender procedure](08_Tools/verification/ROUTING.md#sender-procedure). Pass the exact `compose-message` output to the approved GitHub connector. Never manually type a footer, sign the body, add a blank line or substitute another posting identity.

Follow the taxonomy and branching rules in [TAXONOMY.md](00_Master/TAXONOMY.md) in every extraction, editorial, ontology, ingestion and renderer session.

Before ingesting reviewed extraction output, run the post-editorial ontology enrichment stage described in [ONTOLOGY_ENRICHMENT.md](00_Master/ONTOLOGY_ENRICHMENT.md) (`08_Tools/extraction/enrich.py`). It only proposes; permanent IDs and Core changes stay with ingestion after ontology review.

Changelog and manifest: never edit `CHANGELOG.md` or `MANIFEST.json` in a PR (guaranteed merge conflicts, and CI fails). Add `changes/<date>-<topic>.md` instead (and `changes/<slug>.manifest.json` for new MANIFEST keys); see `changes/README.md`.
