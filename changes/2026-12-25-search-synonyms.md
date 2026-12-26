## Search finds concepts by alternative names

Search already matched Core `aliases`, but only 114 concepts had any. New tools in 08_Tools/aliases: `mine_aliases.py` (names from "also called / known as" in the concept's own description, $0), `fetch_redirects.py` (Wikipedia redirect names, serial, resumable), `build_aliases.py` (filters: never a name that is another concept's label, ambiguous names dropped, section redirects dropped, max 8 per concept; `--apply` writes provisional aliases and 03_Atlas_Core/ingestion/aliases/alias-provenance.json). This change applies the 494 names mined from descriptions (316 concepts, provisional, unreviewed). Wikipedia redirects (which would add e.g. "rotational slide" for Slump) run through the manual workflow `alias-fetch.yml` because the shared sandbox address is rate limited by Wikipedia.

Search results now show "Also called <name>" when the typed text matched an alternative name and not the visible name.
