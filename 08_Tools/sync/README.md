# PC workspace sync

Run with Python 3.12 and Git from a **separate trusted clone** of vixinityvixinity/geo-atlas with origin set to that repository. Keep the clone outside the PC tree or under its excluded 09_Archives. Keep using the same clone for pull history. The canonical workspace remains a normal folder. The Windows default uses the shell Documents folder, including redirection, plus TGeo Atlas. Override with `--pc PATH`. Close other writers before syncing.

## Review before changing files

From the clone root in PowerShell, use Python 3.12 on PATH or substitute the workspace's 02_OCR/work/python/python.exe.

```powershell
git fetch origin main
python -B 08_Tools/sync/sync.py status --out ../pc-report
python -B 08_Tools/sync/sync.py status --commit 7f178c7 --out ../historical-report
```

Status reads local Git objects only. It defaults to origin/main. Without --out it prints paths. With --out it writes status.json and a short status.md in a dedicated directory outside both trees or in the PC's 09_Archives outside the clone. Reusing that directory replaces those reports. Keep them private. Each JSON row is PC-relative with full normalized SHA-256 hashes. New means PC-only, deleted means absent on PC, and changed means both exist. Null means no file. UTF-8 text treats CRLF and LF alike. NUL-containing and invalid UTF-8 files compare byte for byte. Permissions and empty directories are outside the comparison.

Git applies the repository and PC root .gitignore separately. Either can exclude a path, including PDFs, OCR runtime and scans, private controller runs, visual assets and archives. The repository uses one root policy. Links, junctions in selected paths, submodules and ambiguous case collisions stop the comparison. See the [website evidence](website-review.md).

## Export a reviewed selection

```powershell
python -B 08_Tools/sync/sync.py export --branch pc/preview-docs --path 04_Website/RENDERER.md
git diff --cached
```

Export fetches main and creates a fresh local pc/ branch there in the clean clone. Repeat --path for each new or changed file. Review the whole staged file for stale sections, private material and conflicts. Commit and submit the reviewed selection through a PR. No command commits, pushes, merges, deletes PC files or deploys. Export refuses deletions. Never use this process to reverse-copy PC data over reviewed content.

## Pull after review

```powershell
python -B 08_Tools/sync/sync.py pull
```

Pull fetches origin/main. The first run requires matching files or explicit `pull --force` after reviewing every difference. Later pulls compare the PC with the last pull baseline in the clone's Git directory. Incoming updates alone can advance a clean PC. Local differences block writes unless forced or already matched by main. Force can overwrite **all** differing eligible files. Export local improvements first and wait for their acceptance. Ask on #57 before any removal or content judgment.

Before replacement, the tool saves the plan and original bytes under `09_Archives/sync/backups/<run>/files/` (plan.json sits beside files). To recover, compare the plan and copy individual originals back to the same relative paths. A failure may leave a partially applied run. Inspect status and the backup before retrying. New files have no backup.

Even with force, PC-only paths including upstream removals remain in place. Core, website data mirrors, legacy dist, website GeoLab, world data, renderer data and 06_GeoLab are report-only. Pending differences return exit 1 and block further automatic pulls until reconciled. This tool does not resolve content conflicts. Avoid running the older sync_main.py --apply alongside this workflow.

## Tests

```powershell
python -B -X utf8 -m unittest discover -s 08_Tools/sync
python -B -X utf8 08_Tools/build_site.py
$env:ATLAS_RELEASE_DIST = ".site-build/$(git rev-parse HEAD)/dist"
node 08_Tools/sync/check-release.cjs
```

The release test uses Playwright Chromium as installed by verify. ATLAS_PLAYWRIGHT and ATLAS_CHROME can point to an existing module and browser. The release build requires a clean tracked checkout. Fixtures use disposable local Git repositories.
