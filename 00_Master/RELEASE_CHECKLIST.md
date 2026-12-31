# Publishing on GitHub Pages (2026-12-31)

This replaces the ChatGPT Sites steps below, which stay as history.

- Address: https://vixinityvixinity.github.io/geo-atlas/ (public to anyone).
- Once: repository Settings > Pages > Build and deployment > Source = **GitHub Actions**.
- Publish, only when the owner asks: Actions > **publish site** > Run workflow on **main**. It requires a passed verify run for that commit, builds with `08_Tools/build_site.py`, deploys, and checks that the live build-manifest.json names the commit.
- Roll back: revert on main through a PR, wait for verify, run **publish site** again.
- Marks, labels and pen notes are stored per address. Move them with Outline view > ••• > Save a backup, then Load a backup on the new address.

# TGeo Atlas · English descriptions · publication on hold

Supersedes the f0cee895 handoff for release planning. The live v16 files remain the rollback target. No approval transfers from the earlier handoff.

## Read this first (2026-12-29)

The dated baseline and hashes below are history. These rules replace them.

- Take the live version and rollback target from the latest publication record on #57, currently v20.
- Publish the `sites-handoff-<sha>` package from Actions. Check every file against its build-manifest.json and record that manifest digest in the owner approval.
- GeoLab is archived, so there is no lab to test.
- In the Sites source use `core.autocrlf=false` and check the committed files against the manifest.
- On the live site, delivery injects a Cloudflare challenge script into index.html. Exclude only that script when comparing its hash.

## Owner review

- Main input `7632cdfcc3b20ee45372d63ad349eb8df446392e` includes #74 and #73. Candidate `4d8eb842b7f4cb9bd388e353e578c12bb2840707` adds the panel and build changes. The evidence commit follows the build so its own hash does not enter the manifest.
- Core 0.2.0 · tree `0e4bbb1171437dd6bafeebea267c1993f3833a80` · 571 concepts, 440 English descriptions, 10 summary fallbacks, 121 without either field. Core and permanent IDs are unchanged.
- Candidate build-manifest.json SHA-256 `cb8de799ebc886b24822af2b56d55b05901cc94d82984e4d351ef64dbea5330a`.
- Local folder `09_Archives/handoff-4d8eb842/` includes the two unpacked sites, both archives, SHA256SUMS and Verify Atlas.html. Keep instructions and verifier outside dist. Each archive has six static files plus the hosting configuration. Both were unpacked and checked against source bytes.
- Release archive `release.tar.gz` SHA-256 `45dfd8d0ad423248ff70fd660e28aea02f9b3ad871ebbf1085e7278a4efe50d7`.
- Rollback archive `rollback-v16.tar.gz` SHA-256 `e1433e7c52d2e1ef33a4f8a760014aa283ad65c0b99391e3b755d220d50284be`. Live manifest SHA-256 `03a0d2fd1a6db6d2524b0201f436a6b319fd935e9ecb3a80773f210d4464b16d`.
- [Canonical Atlas](https://geography-concept-space.cladant8.chatgpt.site/) · custom audience · project `appgprj_6b0f00112b748191927c716d344d77cb`. Sites reports successful publication of v16, saved version `appgprj_6b0f00112b748191927c716d344d77cb~appgver_05d4470a872c819185cba8c4d063f03c`, source `9c639382a5d35a86a5331884dfb3572b2d0f7b57`, deployment `appgdep_6b1d72d63ea48191b9cde6084002646f`.

## Verification

Clean review command `python -B -X utf8 08_Tools/review/review_pr.py 7632cdf..4d8eb84 --in-place` passed all nine checks. The reviewer requests owner review for the large deletion of duplicate data and workflow changes. The release smoke test passed on desktop and emulated phone, including Wikipedia revisions, expandable Core claims, the summary and empty cases, References, Reset and Dune Wind Lab. The build rejects tracked website src/data or dist, compares the embedded payload with Core and checks a second build for drift.

On Windows i5-12400, Node 22.23.5, Playwright 1.62.1 and Chromium 151.0.7922.34, median release startup was 196 ms on desktop (1440 × 900) and 850 ms on an emulated phone (390 × 844, 4× CPU slowdown). Draw p95 was 2.8 and 9.9 ms. Standalone performance checks passed through 10,000 nodes. The largest synthetic phone case is marginal at 1,485 ms against 1,500 ms. Earlier runs measured 1,515 and 1,501 ms. Keep the existing budget. No physical phone was used.

Generated world and regions preview folders produced duplicate GeoLab warnings during the initial in-place review. Use a fresh checkout for the gate. No warning baseline changes. The local verifier recognized both six-file sets and rejected altered manifest and lab fixtures.

## Publication and rollback

1. Hold this candidate for review. After an owner-authorized merge, rebuild on exact main using the runbook below. Record the new SHA and manifest digest on #57 and verify all static payload hashes against this candidate. If they differ, review the changes and refresh the evidence. The manifest itself changes with the commit. Obtain explicit owner authorization for the exact publication pair.
2. Before publication recheck project, audience, URL, current version and rollback bytes. Stop if any changed. Publish only the verified main package to the existing project after separate approval. Record version and deployment ID, verify all six files and smoke test G000001, G000016 and G000052, search, pan, zoom, References, Reset and the lab on desktop and phone.
3. On mismatch or failed smoke tests, halt and obtain rollback authorization. Restore the saved v16 version on the same project and audience. If unavailable use the checked rollback archive. Confirm deployment success, the v16 digest, all file hashes and interactions. Record the outcome on #57.

## Concept panels

Before uses unmodified main. After uses the candidate HTML, verified byte-identical to the screenshot build. Chromium at 1440 × 900 and 390 × 844 with touch emulation. The phone panel scrolls to show the full text and [sources](release-57/G000001-phone-sources.png).

| Concept | Before | After |
|---|---|---|
| Geomorphology · description · desktop | ![Before](release-57/G000001-desktop-before.png) | ![After](release-57/G000001-desktop-after.png) |
| Geomorphology · description · phone | ![Before](release-57/G000001-phone-before.png) | ![After](release-57/G000001-phone-after.png) |
| Climate change · summary · desktop | ![Before](release-57/G000052-desktop-before.png) | ![After](release-57/G000052-desktop-after.png) |
| Climate change · summary · phone | ![Before](release-57/G000052-phone-before.png) | ![After](release-57/G000052-phone-after.png) |

## Owner runbook

1. The owner configured **atlas-production** with only branch **main** and no tags. The API returned only branch_policy. This private repository has no required reviewer rule. Branch restriction alone cannot enforce owner approval. Check [environment settings](https://github.com/vixinityvixinity/geo-atlas/settings/environments) again before dispatch. If available require only @vixinityvixinity and disable bypass. The owner accepted a manual gate for this release. The exact artifact still requires written approval on #57. Record owner, exact main SHA, digest and decision there before dispatch. Keep Sites credentials outside Actions. See [GitHub plan limits](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments).
2. In a clean trusted clone with Python 3.12, Node 22 and Playwright 1.62.1 and its Chromium installed as in verify.yml, without browser overrides, run in PowerShell. Stop on any failure. Verify the printed SHA, counts and digest against the approved record. Inspect the exact main push gate including performance.

~~~powershell
git fetch origin main
git switch --detach origin/main
$sha = git rev-parse HEAD
$sha
python -B -X utf8 08_Tools/review/review_pr.py 7632cdf..HEAD
python -B -X utf8 08_Tools/build_site.py
$env:ATLAS_RELEASE_DIST = "$PWD/.site-build/$sha/dist"
Get-Content "$env:ATLAS_RELEASE_DIST/build-manifest.json"
Get-FileHash "$env:ATLAS_RELEASE_DIST/build-manifest.json"
node 04_Website/world/layout-check.cjs
node 04_Website/regions/layout-check.cjs
node 04_Website/regions/check-touch.cjs
node 08_Tools/sync/check-release.cjs
node 04_Website/regions/check-perf.cjs
python -B -X utf8 08_Tools/build_site.py --check-drift "$env:ATLAS_RELEASE_DIST"
~~~

3. In Actions → verify → Run workflow select **main** and paste the full approved SHA into **approved_commit**. Confirm the run SHA matches. With required reviewers enabled, the owner reviews the pending job and approves **prepare-sites** only. With branch protection alone this job runs automatically after the gate, so obtain the written decision first. This produces an artifact without publishing.
4. Extract **sites-handoff-<sha>** into an empty sibling folder named handoff. Run `python -B -X utf8 08_Tools/build_site.py --check-drift ../handoff/dist` and `git diff --no-index --exit-code 04_Website/.openai/hosting.json ../handoff/.openai/hosting.json`. Require no differences. Check hidden config, project `appgprj_6b0f00112b748191927c716d344d77cb`, custom audience, static dist and [canonical URL](https://geography-concept-space.cladant8.chatgpt.site/).
5. **Separate owner publication approval required.** Before any write, record current live version, source SHA, deployment ID and audience in #57. Baseline v16 above, deployment `appgdep_6b1d72d63ea48191b9cde6084002646f`. If changed, stop and compare again. With authorization open this existing Sites source on main, preserve its config and replace only dist with the verified contents including removal of stale static files. Repeat drift against that dist. Save the matching Sites source and package, publish that version to the same project and audience and wait for success. Never upload the GitHub workspace or legacy dist.
6. Signed in, hard refresh the canonical URL. Check /build-manifest.json SHA, counts and file hashes, zoom for contours, search both languages, open References and G000015 lab on desktop and phone. Record new version and result on #57.
7. **Rollback** on wrong identity, content, access or failed smoke checks. Halt further changes. With owner authorization redeploy the recorded previous saved version to the same project and audience. If its archive is unavailable, package the recorded Sites source commit unchanged and restore that version. Verify deployment status, prior index and lab against saved bytes and repeat the smoke checks. Check the v16 manifest digest above. Record restored version and incident in #57.

## Earlier evidence

[Archived first release comparison and PC proposals](https://github.com/vixinityvixinity/geo-atlas/blob/7632cdfcc3b20ee45372d63ad349eb8df446392e/00_Master/RELEASE_CHECKLIST.md). The historical mirror instructions and v15 rollback target are superseded.
