# Diagram part links (contract `tgeo-diagram-links-0.1`)

One file per diagram, `VIS-*.json`, ties each labelled part to a Core concept. Candidate only: Core and `assets.json` are not changed. Owner decisions: tag our own SVGs; tapping a part opens a peek card first (2026-12-17). Third-party images (Commons) are labelled too, never edited: the image keeps its exact bytes (`source.file_sha1`, checked) and a separate overlay of tappable regions sits on top, with a credit line (2026-12-18).

```
{ "schema": "tgeo-diagram-links-0.1", "diagram": "VIS-P002", "file": ".../meander.svg",
  "source": {"origin": "original_drawing"}            // or commons / textbook: + license, author, source_url,
                                                      //   attribution, file_sha1 (any third-party file: PNG, JPEG,
                                                      //   GIF or someone else's SVG, all shown under an overlay)
  "main_concept": "G001002",
  "parts": [{ "part": "cut-bank", "label_en": "Cut bank", "concept": "G001394",
              "region": {"svg_text": ["Cut bank"]},     // own SVG: exact <text> content(s)
                                                        // third party: {"norm_polygon": [[x,y],...]} in 0..1 of the image
                                                        //   (x right, y down; a box is 4 points), optional "draw_label": true
                                                        //   when the image has no printed label for the part
              "caption_en": "...",                      // fallback when the concept has no description
              "status": "proposed|accepted|rejected|gap", "method": "label_match|model|manual" }]}
```
- Every accepted part with a concept carries `role`: `subject` (the diagram is about this concept, or directly illustrates it) or `mention` (the label only appears in it: an axis, a reference line, one example among many). A diagram is listed in a concept's panel only through a `subject` part; every part stays tappable. `validate` fails an accepted part without a role, so a new diagram cannot attach itself to a concept silently. `validate` also fails a `subject` that the Atlas itself does not connect to the diagram's other subjects (taxonomy/semantic links, `08_Tools/diagrams/subjects.py`) unless the part carries `"reviewed": true` (a human checked it, e.g. Volcano on an atoll figure). A diagram whose subjects are all unconnected is listed nowhere (warned). Role is per diagram and concept, so a concept keeps any other diagram that suits it.
- `gap` = part with `concept: null` (no Core concept yet); shown in the card with its caption, no Go button, listed in the gap report.
- Only `accepted` and `gap` parts go live. `proposed`/`rejected` are ignored by the build.
- Pilot VIS-P008: USGS water cycle (public domain, Commons), 16 linked regions + 1 gap, hotspots placed by eye.
- Pilot lists are agent-authored (`authored_by`), pending independent review.

- No figure twice: `validate` also runs `08_Tools/diagrams/duplicates.py` (identical files, colour/grayscale or re-saved images, SVG copies, titles or file names that differ only by a colour or language suffix). Resolve a pair with `"retired": {"duplicate_of": "VIS-…", "reason": "…"}` (hidden from the site, ID and file kept, its subject links must exist on the kept diagram) or `"distinct_from": {"VIS-…": "why"}`.

- English only: `validate` fails a title or label in a non-Latin script. A third-party image with such text keeps its bytes; add `"translation": {"status": "proposed", "from": "gu", "labels": [{"box": [x0,y0,x1,y1], "en": ["Blades"], "original": "…", "fill": "#ffffff"}]}` and the overlay covers each original label with the English one.

Commands (no model calls): `python3 08_Tools/diagrams/links.py validate|build`.
Build writes `diagrams/linked/*.svg` (tagged copies of our SVGs; `VIS-*.overlay.svg` = original image + hotspot layer; sources untouched), `links/reverse_index.json` (concept -> diagrams) and `links/preview.html` (phone prototype: peek card, Go to concept, back chip, appears-in list).

Bulk labelling: `08_Tools/diagrams/annotate.py` (run on the PC with the owner's API key, $2 cap, resumable).
`fetch` downloads the open-licence Commons candidates (`audit/commons-candidates.json`, best 2 per concept) and lists the
Physical Geology crops (`pg-figures/`, from `pg_crop.py`); `read` has Haiku list each printed label with its pixel box
(images are sent at a size no model resizes, then boxes become 0..1); `match` links labels by exact name or alias, and
legend keys ("A: central vent") through the caption, then asks Haiku to pick among shortlisted concepts for the rest;
`review` writes `visuals/annotate/review.html` (outlines over each image; untick, retype a concept ID, download
decisions.json); `accept decisions.json` writes `VIS-A###.json` + specs entries and runs validate and build.
Nothing goes live before `accept`.
