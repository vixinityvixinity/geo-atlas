## Synonyms: accept a name only when an independent source confirms it

`fetch_sources.py` fetches the bold alternative names from each concept's Wikipedia opening paragraph and the English Wikidata "also known as" aliases. `verify_sources.py` keeps a name only when one of those sources gives it for the same concept (and it is not another concept's name), so the model's suggestions are confirmed or left out, and names nobody suggested are added. Run via alias-fetch.yml with mode=sources. Provisional.
