# Diagram part links (contract `tgeo-diagram-links-0.1`)

One file per diagram, `VIS-*.json`, ties each labelled part to a Core concept. Candidate only: Core and `assets.json` are not changed. Owner decisions: tag our own SVGs; tapping a part opens a peek card first (2026-12-17). Third-party images (Commons) are labelled too, never edited: the image keeps its exact bytes (`source.file_sha1`, checked) and a separate overlay of tappable regions sits on top, with a credit line (2026-12-18).

```
{ "schema": "tgeo-diagram-links-0.1", "diagram": "VIS-P002", "file": ".../meander.svg",
  "source": {"origin": "original_drawing"}            // or commons: + license, author, source_url, attribution,
                                                      //   file_sha1 for a raster image (PNG/JPEG)
  "main_concept": "G001002",
  "parts": [{ "part": "cut-bank", "label_en": "Cut bank", "concept": "G001394",
              "region": {"svg_text": ["Cut bank"]},     // own SVG: exact <text> content(s)
                                                        // third party: {"norm_polygon": [[x,y],...]} in 0..1 of the image
                                                        //   (x right, y down; a box is 4 points), optional "draw_label": true
                                                        //   when the image has no printed label for the part
              "caption_en": "...",                      // fallback when the concept has no description
              "status": "proposed|accepted|rejected|gap", "method": "label_match|model|manual" }]}
```
- `gap` = part with `concept: null` (no Core concept yet); shown in the card with its caption, no Go button, listed in the gap report.
- Only `accepted` and `gap` parts go live. `proposed`/`rejected` are ignored by the build.
- Pilot VIS-P008: USGS water cycle (public domain, Commons), 16 linked regions + 1 gap, hotspots placed by eye.
- Pilot lists are agent-authored (`authored_by`), pending independent review.

Commands (no model calls): `python3 08_Tools/diagrams/links.py validate|build`.
Build writes `diagrams/linked/*.svg` (tagged copies of our SVGs; `VIS-*.overlay.svg` = original image + hotspot layer; sources untouched), `links/reverse_index.json` (concept -> diagrams) and `links/preview.html` (phone prototype: peek card, Go to concept, back chip, appears-in list).
Bulk annotation (label extraction, matching, Haiku for leftovers) is a later script run on the PC with the owner's API key.
