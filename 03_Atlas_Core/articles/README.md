# Owner articles

The owner's own articles expanding each atlas item. One Markdown file per item, named by its stable ID: `03_Atlas_Core/articles/<ID>.md` (`G000123` for a concept, `NAV-xxxxxxxxxx` for a navigation heading). This is a separate, owner-authored layer. It never edits Core data, claims or findings. On the site the article appears in the concept panel above the provisional description, labelled **Owner article · draft** or **· reviewed**.

## Daily routine

```
python3 08_Tools/articles/articles.py next 10          # what to write next (add --branch "Human" to filter)
python3 08_Tools/articles/articles.py new G001154      # creates articles/G001154.md from the template
# write it (alone, or with Grok: see GROK.md), then
python3 08_Tools/articles/articles.py validate
python3 08_Tools/articles/articles.py progress         # written vs not, per branch
```

Open a PR on a `claude/*` or `owner/*` branch that touches only `03_Atlas_Core/articles/` (CI rejects anything else). Or hand the file to Claude.

The glossary of every item (ID, name, branch, heading path, current description, provisional flag, key links) is in `03_Atlas_Core/glossary/`: `branch-*.md` to read, `glossary.csv` / `glossary.json` to search. Regenerate after Core changes with `articles.py glossary`.

## File format

```
---
id: G001154                 # must equal the file name and exist in Core
title: Habitat
author: owner               # owner | grok-assisted
status: draft               # draft | reviewed (reviewed = you checked every claim against its source)
needs_diagram: true         # optional: you want a diagram; see below
diagram_note: Food web with trophic levels      # optional: what it should show
sources:                    # at least one: Title | https URL | optional page/locator
  - Odum, Fundamentals of Ecology | https://example.com/odum | ch. 2
---
Markdown body (at least 80 characters). ## headings, lists, **bold**, *italic*, [links](https://...).
```

Rules enforced by `validate` (and CI): valid front matter, ID exists, id matches file name, author/status allowed, at least one real source (https URLs only), no raw HTML, body not trivial. Invalid articles are never embedded in the site.

## Diagrams

You cannot draw diagrams? Set `needs_diagram: true` (and a `diagram_note`). Then:

```
python3 08_Tools/articles/articles.py diagrams --find
```

writes `03_Atlas_Core/visuals/audit/article-diagram-requests.json`: each flagged item with open-licence Wikimedia Commons candidates (licence, author, attribution, thumbnails at 320/640/960 px). Fetching is serial and slow (about 2 s per request). Candidates are not approved: a pick goes through the existing diagram pipeline (`08_Tools/diagrams/`: image kept unmodified, labels as a separate overlay in `03_Atlas_Core/visuals/links/VIS-*.json`, credited, labels `proposed` until reviewed).
