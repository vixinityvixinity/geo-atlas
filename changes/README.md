# Change fragments

Do not edit `CHANGELOG.md` or `MANIFEST.json` in a PR: every PR touches the same lines and every merge conflicts. Add fragments here instead; a fold PR merges them into the two files.

- `changes/<slug>.md`: a changelog section starting with `## Title`. Slug is lowercase `[a-z0-9._-]`, e.g. `2026-12-20-changelog-fragments.md` (date prefix keeps ordering; newest folds on top).
- `changes/<slug>.manifest.json` (optional): a JSON object of **new** top-level MANIFEST.json keys. Changing an existing key goes in a fold PR.

Run `python -B -X utf8 08_Tools/changelog/fold.py check` before pushing. Fold (maintainer, any time, ideally after merges): run the **Fold change fragments** workflow (opens a PR), or `python -B -X utf8 08_Tools/changelog/fold.py fold` and commit. A fold PR edits CHANGELOG.md/MANIFEST.json and deletes the fragments; history is kept (fragments are only deleted once folded).
