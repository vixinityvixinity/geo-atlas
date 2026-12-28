# Better sources than Wikipedia

`find_sources.py` looks for a better source for each concept that cites only Wikipedia. It writes candidates to
`03_Atlas_Core/proposals/sources-01/` and never changes Core.

    python -B 08_Tools/sources/find_sources.py plan     # $0
    python -B 08_Tools/sources/test_find_sources.py     # $0, offline

Paid runs go through the **Paid script run** workflow on a `claude/*` branch: job `sources-test` (50 concepts in a
fixed random order), then `sources-all` (resumes; caps are per run, at most $10).

- One Haiku 5.5 call runs one web search ($10 per 1,000 searches). The script fetches the results itself.
- One Sonnet 5.6 call picks a supporting quote, which must appear verbatim in the fetched page.
- Wikipedia and its copies, EBSCO, OpenStax and Britannica are blocked. Unknown sites are skipped.
- Quotes are stored only for openly licensed or US government pages. Licence detection is a heuristic.
- PDFs are skipped in the workflow (no PDF reader installed there). robots.txt is respected.
