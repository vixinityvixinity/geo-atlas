# Diagram part links (contract `tgeo-diagram-links-0.1`)

One file per diagram, `VIS-*.json`, ties each labelled part to a Core concept. Candidate only: Core and `assets.json` are not changed. Owner decisions (2026-12-17): tag our own SVGs, third-party images get a credit line only, tapping a part opens a peek card first.

```
{ "schema": "tgeo-diagram-links-0.1", "diagram": "VIS-P002", "file": ".../meander.svg",
  "source": {"origin": "original_drawing"}            // or commons: + license, author, source_url, attribution
  "main_concept": "G001002",
  "parts": [{ "part": "cut-bank", "label_en": "Cut bank", "concept": "G001394",
              "region": {"svg_text": ["Cut bank"]},     // own SVG: exact <text> content(s)
                                                        // third party: {"norm_polygon": [[x,y],...]} in 0..1
              "caption_en": "...",                      // fallback when the concept has no description
              "status": "proposed|accepted|rejected|gap", "method": "label_match|model|manual" }]}
```
- `gap` = part with `concept: null` (no Core concept yet); shown in the card with its caption, no Go button, listed in the gap report.
- Only `accepted` and `gap` parts go live. `proposed`/`rejected` are ignored by the build.
- Pilot lists are agent-authored (`authored_by`), pending independent review.

Commands (no model calls): `python3 08_Tools/diagrams/links.py validate|build`.
Build writes `diagrams/linked/*.svg` (tagged copies; sources untouched), `links/reverse_index.json` (concept -> diagrams) and `links/preview.html` (phone prototype: peek card, Go to concept, back chip, appears-in list).
Bulk annotation (label extraction, matching, Haiku for leftovers) is a later script run on the PC with the owner's API key.
