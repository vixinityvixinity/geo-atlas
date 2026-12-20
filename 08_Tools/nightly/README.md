# Nightly atlas growth

Grows the atlas by a few provisional concepts per run, all in ONE category so the new nodes cluster where you study.
Never merges, never writes Core, never allocates permanent IDs. Output is a draft PR; closing it discards everything.

## Run (manual; the schedule is disabled)

```
gh workflow run nightly-grow.yml --ref main -f cap=1 -f category=cat-physical
gh workflow run nightly-grow.yml --ref main -f cap=1 -f category=cat-physical -f seed_categories="Volcanology,Glaciology"
```

`category` is one of `cat-physical, cat-human, cat-integrated, cat-technical, cat-regional, cat-core`
(empty = rotate by date). `seed_categories` narrows a night to named Wikipedia categories (depth 2).
Cap is at most $2 (default $1), enforced by the workflow wrapper `08_Tools/actions/paid_run.py` and again by the script.
One run per day (branch `claude/nightly-YYYYMMDD`). Requires repo setting *Allow GitHub Actions to create pull requests*
(otherwise the branch is still pushed; open the PR by hand).

## What a run does
1. Reads Core (read only). 2. Serial Wikipedia fetch (descriptive User-Agent, 1.2 s apart) of that category's seed pages;
removes everything already in Core, headings, or any earlier candidate. 3. Cheap model keeps standard geography concepts (max 10).
4. For each: fetch the article text and revision, cheap model drafts 2-4 claims each with an exact quote and picks parent/related
from a deterministic shortlist of Core ids. 5. Script checks every quote verbatim in the article and every id exists.
6. Strong model checks each claim against its quote. 7. Writes `03_Atlas_Core/proposals/nightly/<date>/{candidate.json,REPORT.md,usage.jsonl}`.

Gates (any failure stops the run and is written in the report): API error, cap would be exceeded, no new titles, judge kept nothing,
verbatim-quote pass rate under 50% (once 8+ claims drafted). Concepts get `temp_id` `NIGHTLY-<date>-NN`, `status: provisional`,
`review_level: single-model`. Wikipedia text is CC BY-SA 4.0; the revision URL is stored.

## Use another bot (e.g. Grok)
Two routes, both keep the same dedupe/quote/support gates:

1. **Bot drafts, pipeline checks (works today).** The bot opens a `claude/*` branch with `03_Atlas_Core/proposals/nightly/inbox/<name>.json`:
```json
{"schema": "tgeo-nightly-drafts-0.1", "bot": "grok", "category": "cat-physical",
 "drafts": [{"title": "Wikipedia article title", "definition": "one sentence", "parent_id": "G000001", "related_ids": ["G000002"],
             "claims": [{"text": "self-contained statement", "quote": "EXACT contiguous quote from that Wikipedia article"}]}]}
```
then `gh workflow run paid-run.yml --ref main -f branch=claude/<branch> -f job=nightly-intake -f cap=0.5 -f arg=03_Atlas_Core/proposals/nightly/inbox/<name>.json`.
Titles already known are dropped, quotes not found verbatim are dropped, ids must exist in Core; the strong model then checks support.
Max 50 drafts per file.
2. **Swap the model provider.** Locally, `NIGHTLY_PROVIDER=openai-compatible NIGHTLY_BASE_URL=https://api.x.ai/v1 NIGHTLY_API_KEY=... NIGHTLY_MODEL_CHEAP=... NIGHTLY_MODEL_STRONG=... NIGHTLY_PRICE_IN=... NIGHTLY_PRICE_OUT=...`
(prices in $/M tokens so the cap holds). The hardened wrapper still requires `ANTHROPIC_API_KEY`; running a non-Anthropic provider inside Actions needs a reviewed wrapper change.

## Enabling the schedule
Uncomment the `schedule:` lines in `.github/workflows/nightly-grow.yml` in a reviewed PR (owner decision). Scheduled runs use the default input values, so rotation applies unless a category default is set in that PR.

## Tests
`python 08_Tools/nightly/nightly.py test` (offline; the workflow runs it first).
