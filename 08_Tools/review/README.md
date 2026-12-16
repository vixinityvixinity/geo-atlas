# Atlas PR review

## Full candidate review for PR 83

Run these offline from the repository root with Python 3.12 and Node.js for the preview.

~~~sh
python -B -X utf8 08_Tools/review/claim_full_review.py
python -B -X utf8 08_Tools/review/test_claim_full_review.py
python -B -X utf8 08_Tools/extraction/test_fill_preview.py
python -B -X utf8 08_Tools/extraction/fill_preview.py
~~~

Only `claim_full_review.py --run` enables paid requests. It resumes serially with
`ANTHROPIC_API_KEY` and uses one $12 ledger for the original seven batches,
additional scope checks, correction verification and the 200-claim retest.
Keep the whole `full83/` directory together across restarts. A pending reservation
counts against the cap even if a process dies without a response. Each completed
request saves its answers under provisional IDs. Input and prompt changes invalidate
checkpoints. The first pass can be run separately with `--run --first-only`.

[The report](full83/REPORT.md) distinguishes the model screen from the independent
substantive review. The independent decisions are editorial input pinned to that
sample. The script does not generate them. The preview requires the complete
verdict file for full-concepts-01. It checks statement, subject, batch, excerpt,
URL and replacement text against stored hashes and projects the changes in memory.

## Reviewing pull requests

From a trusted Git clone of vixinityvixinity/geo-atlas with origin pointing there, use Python 3.12 and Git. PR numbers also require authenticated gh and enough history for a merge base. The PC mirror without .git cannot resolve revisions.

~~~sh
python -B -X utf8 08_Tools/review/test_review_pr.py
python -B -X utf8 08_Tools/review/review_pr.py 68
python -B -X utf8 08_Tools/review/review_pr.py origin/main..HEAD
python -B -X utf8 08_Tools/review/review_pr.py 68 --diff-only
~~~

The default is free. PR numbers compare the merge base with the PR head. Ranges compare endpoints directly. Local changes are ignored. Checks run the head's code in a temporary local clone. This isolates files only. **Use a disposable runner without credentials for untrusted PRs**, or inspect just the diff with --diff-only. For Core, website, renderer, GeoLab, Atlas World and site build changes install Node 22, run `npm install --no-save --no-package-lock playwright@1.62.1` and `npx playwright install chromium`. ATLAS_PLAYWRIGHT can point to an existing Playwright package.

The reviewer runs verification/run_tests.py, tgeo.py all --gate, build_site.py, then build_site.py --check-drift against the first .site-build/<head>/dist. This checks repeatability, not the live site. Relevant changes also run both layout checks, build regions and exercise source and release touch interactions. A failed check or possible secret gives **needs fixes** (exit 1). Other rule hits, empty comparisons and diff-only runs give **needs owner** (exit 0). Clean checked changes give **merge-ready** (exit 0). Owner approval and all remaining CI gates still apply. Reproduce a failed command at the printed head for detailed logs. The report omits raw subprocess logs.

Rules flag Core, science-related data and documents by path, changed G/R/V/C IDs (including references), deletions, workflow or publication files, binary changes, suspected secrets and more than 40 paths or 1,000 added plus deleted lines. Renames count as delete/add. Locations use +new and -old line numbers. Evidence is sampled. ID references alone cannot prove allocation. Pattern checks can miss secrets or flag examples. Review sensitive diffs locally before sharing.

Append --post to a numeric invocation to publish the report via gh with your own comment permission. CI writes only a job summary. On pull_request the existing verify job reviews the proposed merge against its base in place, reuses its build and retains the separate domain suites and browser regressions. Push and manual release verification retain full coverage.

## Optional API review

Only after owner approval on #57, the owner can supply ANTHROPIC_API_KEY in the local process environment or add it under repository Settings → Secrets and variables → Actions. Never put the value in arguments, files or logs. Keep main and workflow changes protected. No secret is required for verification.

- For trusted code append --model --cap 0.30. Zero cap, no key, no flagged text or any suspected secret skips API access.
- After deterministic CI, run **Optional Atlas diff review** manually on main with the PR number. Compare the printed head to the PR before relying on it. This separate workflow reads Git objects and runs trusted main code only. Its diff-only supplement cannot declare readiness. No automatic calls, comments, merges or deployments.
- Flagged fragments only, up to 16 files, five changed lines per file, 200 characters each, 12,000 serialized characters total. Both token counting and review send those fragments to Anthropic. Treat responses as untrusted advice. No independent scientific approval.
- Rates mirror local_model/api_review.py in USD per million input/output tokens. claude-haiku-5-5 costs $0.10/$0.50 and claude-sonnet-5-5 costs $2/$10 for Core or science paths. Confirm rates before enabling. The local cap assumes those rates. It reserves UTF-8 bytes plus 1,024 framing tokens and 512 output tokens, then checks the API token count with the same margin before one bounded generation. No retries, tools or cache. Actual cost uses returned usage at those rates. A lost response may still be billed and is reported as unknown.

## Historical dry runs, 2026-12-12

Windows Python 3.12, Node 24 and Playwright Chromium. All nine checks passed on both heads. No API requests or PR comments.

| Range | Files | Changed lines | Verdict and examples |
| --- | ---: | ---: | --- |
| #66 91bbcb7..8414038 | 48 | 68,875 | needs owner · large Core relationship additions including R000205 at +575 |
| #68 81e5b46..1b5eb57 | 16 | 680 | needs owner · verify.yml +74 and build_site.py +97 |

Run the range commands above with these endpoints to reproduce. Fixture tests use temporary Git repositories and mocked API responses.
