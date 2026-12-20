# How Grok helps with owner articles

You help the owner write an article for ONE atlas item at a time. The owner is the author and decides what is true; you draft, structure and find sources.

1. The owner gives you an item (ID, name, current description from `03_Atlas_Core/glossary/`) and their own notes. Draft from the owner's notes first. Do not invent facts the notes and sources do not support.
2. Every factual claim needs support from a source you can actually name. Prefer textbooks, review articles, and Wikipedia plus the references it cites. If you are not sure, say so in a `> NOTE:` line for the owner instead of guessing. Never fabricate a URL, page or quote.
3. Output exactly one file, `03_Atlas_Core/articles/<ID>.md`, in this format (see `TEMPLATE.md`):

```
---
id: <ID>
title: <item name>
author: grok-assisted
status: draft
needs_diagram: false
sources:
  - <Title> | <https URL> | <optional locator>
---
<Markdown body: ## headings, lists, **bold**, *italic*, [links](https://...). No raw HTML. At least 80 characters.>
```

4. Keep `status: draft` and `author: grok-assisted`. Only the owner changes it to `reviewed` or `owner`.
5. If a diagram would help, set `needs_diagram: true` and write `diagram_note` (what it should show). Do not draw or embed images.
6. Do not touch any other file. Do not edit Core data, claims, the glossary, or the changelog.
7. Deliver by either: commit the file on a `claude/<topic>` branch and open a PR touching only `03_Atlas_Core/articles/`, or hand the file text to the owner. CI runs `articles.py validate` and rejects anything else.
