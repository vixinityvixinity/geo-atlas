## Owner article workflow

- `08_Tools/articles/articles.py`: glossary of all 4,837 items (4,094 concepts + 743 navigation headings) into `03_Atlas_Core/glossary/` (Markdown per branch, CSV, JSON), `next`/`new`/`progress` for the daily routine, `validate` and `scope-check` (CI), `diagrams [--find]` for `needs_diagram` articles (serial Wikimedia Commons candidates feeding the existing diagram pipeline).
- Owner articles live in `03_Atlas_Core/articles/<ID>.md` (separate layer, never edits Core). `build_regions.py` embeds valid ones; the concept panel shows them above the provisional description, labelled draft/reviewed.
- `GROK.md` tells the Grok bot how to draft and deliver. `commons_find.py` no longer runs on import.
- `build_site.py` Core-embed check ignores the separate `owner_articles` key (release build, drift and release touch were failing on it).
