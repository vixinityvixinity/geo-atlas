## Source finder reads more pages

The first 50-concept test ($0.62) fully supported 6 concepts. Page text outside `<p>`/`<li>`/`<td>` was being missed;
`find_sources.py` now splits at any block tag, blocks wikipedia.com mirrors, accepts a few more reference sites, records
why pages were dropped and rechecks rows from the older version. Test results are in `proposals/sources-01/`.
