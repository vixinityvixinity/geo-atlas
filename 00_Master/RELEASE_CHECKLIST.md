# First Atlas release · owner decision pending

**Hold for owner review.** Main baseline 278a281e50d795580392de89631b1f620f52f63c predates the performance fix. Do not deploy that build as the revised release. After an owner-authorized merge, record the new full main SHA and manifest digest in #57 and obtain approval for that exact pair. Repeat if main moves. Neither the PR head nor an Actions merge ref is a production candidate.

## Owner decisions

- Approved for this release — keep the 45 English fallbacks and use written manual authorization. The wording proposals remain separate from Core.
- Requested change — restore Reset position. Review the updated screenshots below. The legend remains in View and there is no manual branches-only switch.
- Still pending — approval of the PR for merge, the post-merge main SHA and digest for handoff, then separate publication authorization. No PC sync is implied.

## Evidence

Historical baseline only. [Main CI](https://github.com/vixinityvixinity/geo-atlas/actions/runs/48982542486) passed. Its six dist files match the clean local build byte for byte. SHA-256 of build-manifest.json is `b7ca82e6bcab7a847340747ed2e2c7e0f180edabd78a19814192b8e9ca67a01c`. Core schema 0.2.0, data tree `08efe7f421f54d7f64c6c05fa349cddcf0b71fc5`. 571 concepts plus 23 headings, 665 relationships, 681 claims, 327 findings, 150 finding sources. Regions starts with inline geometry and loads hashed fine contours.

Gate passed with 0 errors and 8 warnings. Require both layout checks and release touch, References, GeoLab, bilingual search, label switching and byte-for-byte rebuild before approval.

### Startup and interaction budgets

Windows i5-12400, Node 22.23.5, Playwright 1.62.1 with bundled Chromium headless shell 151.0.7922.34. Baseline before the reset control at f9a62bd. Use the latest PR checks for current results. All times in ms. The unmodified dist has 571 concepts plus 23 headings. Synthetic sizes include headings and use seed 13.

| Dataset | View | Startup samples in order | Median | Hydration¹ | Draw p95 | Frame interval p95 |
|---|---|---|---:|---:|---:|---:|
| Real | Desktop | 181, 173, 174 | 174 | 3 | 0.8 | 33.3 |
| Real | Phone | 809, 784, 761 | 784 | 13 | 3.8 | 50 |
| 10,000 | Desktop | 928, 320, 312 | 320 | 23 | 1.9 | 33.4 |
| 10,000 | Phone | 1414, 1449, 1460 | 1449 | 97 | 1.5 | 16.8 |

¹ Geometry parse and graph hydration in the first sample. Draw measures JS during the two-second sweep. Frame intervals include browser scheduling and compositing. The real phone p95 interval of 50 ms means occasional uneven motion even though JS draw passed. No hardware phone measurement.

- Earlier installed Chrome measured 1,735 versus 1,274 on Linux CI. Instrumented same-host 10k phone runs before fixes gave 1,877 in installed Chrome and 1,629 in bundled Chromium. Browser choice mattered. CPU throttling is relative to the host. A trace also showed substantial HTML parsing and frame commit time. Exact historical host load and OS cache state are unknown.
- The old initial fade repeatedly redrew the full map. The first two measured draws took about 188 and 47 ms on one throttled trace. Show names fully on the first frame, preserve subsequent fades, build hit and neighbor indexes on demand and avoid redundant graph work. The revised 10k phone median has 51 ms headroom. Treat it as a regression check, not a device guarantee.
- Local and CI use the same [script](../04_Website/regions/check-perf.cjs), bundled shell, file navigation, one browser and three fresh contexts per case with browser cache disabled. OS file caches can warm. Desktop 1440×900 DPR 1 at 1×, mobile touch 390×844 DPR 2 at 4× CDP CPU slowdown. Measure from navigation through two animation frames after atlas-loaded. Require median below 800 desktop and 1500 phone, p95 draw at most 16.7. Retain the 1k and 5k synthetic checks too. No discarded first sample.

### Published comparison

Anonymous HTTP returned 401. Sites confirmed successful v15 deployment and the source checkout matched its commit `2379a1342644d88fcd6c8d9b9a30580bc4d7d747`. Compared that dist with the release, without a signed-in production interaction test.

- All 71 concepts and labels, 47 aliases, 37 relations, 25 claims, 144 findings and 144 finding source IDs survive. No lost navigation or membership rows. Thirteen concepts gain evidence and all nine coverage records retain prior excerpt pages. HUM-04-p0054-c01 now uses the 2025 Singapore sourcing statement and three scientific references instead of two. Keep Core wording separate from the source claim.
- All three GeoLab files match after newline normalization. V000006 remains external_pending in Core. The website launch map opens Dune Wind Lab at G000015. Both versions filter claims to audited entries. Dark mode, browse, hash navigation, search, zoom, fit and relationship visibility remain.
- Review the control differences below. The legend moved into View. No missing packaged data or lab was found.
- Approved fallback — 526/571 Thai concept labels and 23/23 Thai heading labels. G000027 through G000071 retain English fallback as on live. Review Thai wording and the held Taiga, Food security ID, 125 links and unclear claim separately under #57. Do not promote held material during publication. See [45 proposals](THAI_LABEL_PROPOSALS.md), including 10 owner flags. No proposed label ships.

### Control comparison

Before shows the verified v15 checkout. After shows the PR release build. Same Chromium, light mode, reduced motion and CSS pixel size in each pair. The interface follows the [Apple Design typography guidance](https://www.ui-skills.com/skills/emilkowalski/apple-design) with native system type, tighter headings and roomier captions. Geographic labels retain their cartographic serif. At 23em or narrower, reset shows an arrow with an accessible name. Phone uses touch emulation. Open images at full size to inspect the controls.

| Owner decision | Before | After |
|---|---|---|
| Reset position | Separate reset clears the URL fragment, restores default overview and closes the sheet | Reset position clears the fragment, selection, search and branch focus, closes the phone sheet and fits all branches. It preserves language and theme. Fit remains camera-only. |
| Lightweight overview | An on-screen choice to show main branches | No manual simplification. Automatic bitmap caching during motion at 1,000+ nodes changes rendering cost, not the chosen content. The current 594-node map stays vector. |
| Legend | Always visible in Explore, with parent and provisional line samples | Browse → View contains the parent and provisional line samples below the switches. Open View and scroll on phone. |

| Desktop · 1440 × 900 | Before | After |
|---|---|---|
| Map and reset | ![v15 reset](release-71/desktop-before-map.png) | ![Regions reset and fit](release-71/desktop-after-map.png) |
| Overview and legend | ![v15 controls](release-71/desktop-before-view.png) | ![Regions View](release-71/desktop-after-view.png) |
| Phone · 390 × 844 | Before | After |
| Map and reset | ![v15 phone reset](release-71/phone-before-map.png) | ![Regions phone reset and fit](release-71/phone-after-map.png) |
| Overview and legend | ![v15 phone switches](release-71/phone-before-view.png) | ![Regions phone View](release-71/phone-after-view.png) |

Compare the old branches-only mode on [desktop](release-71/desktop-before-light.png) and [phone](release-71/phone-before-light.png). The owner can accept these differences or request specific controls back before publication.

## PC drift · proposals only

Read-only [sync status](../08_Tools/sync/README.md) against the candidate found **17 changed, 3 missing**, no PC-only website paths. #69 recorded 29 changed before twelve replacements. The roadmap's 16 omits one from that arithmetic. #70 changed no website paths. RENDERER.md is a retained local variant, leaving 16 other differences. No pull or export. Hash prefixes below come from status.json, relative to 04_Website.

| Path | PC → main | Recommendation and reason |
|---|---|---|
| README.md | 324d1df1 → 4c4a3ec7 | Replace for canonical build instructions |
| RENDERER.md | 6435ab1e → 3f61068e | Keep PC links and local 664 preview notes |
| build.py | ade57f78 → aaf707f9 | Replace for legacy warning |
| build_regions.py | 1f5d9ea8 → effd6686 | Replace for Core-only mode |
| build_world.py | ff85704c → 7eacf08f | Replace for preview warning |
| regions/README.md | 3391b1aa → 1899a5a4 | Replace for release guidance |
| regions/check-perf.cjs | absent → f57caebb | Add startup and draw budgets |
| regions/check-touch.cjs | 4ce008a4 → 18280087 | Replace for release interaction tests |
| regions/grow-linked.cjs | absent → fc934ef0 | Add linked stress fixtures |
| regions/layout-check.cjs | b17642e0 → e3ac32fd | Replace for updated layout assertions |
| regions/precompute.cjs | absent → ca73dc93 | Add geometry generator |
| regions/src/atlas-app.js | 91dc775a → 4e22a8a0 | Replace for cached startup |
| regions/src/atlas-graph.js | 00c494c9 → e9b2a055 | Replace with matching graph model |
| regions/src/atlas-layout.js | ecf9dfab → f58ddb90 | Replace with matching layout |
| regions/src/atlas-shell.html | 47a9ddfa → 393e51fe | Replace for geometry slot |
| regions/src/atlas-world.js | 4036305e → 8f87b3d6 | Replace for overview rendering |
| regions/src/atlas.css | 80cc6fb9 → 345f460d | Replace for overview styling |
| src/data/relationships.json | 14fd9f01 → 743cd29c | Keep isolated until Core reconciliation, then regenerate protected mirror from matching Core |
| world/README.md | 3466f4a4 → b565db47 | Replace for preview guidance |
| world/check-world.cjs | 66e8a9f1 → ca7e8db1 | Replace for pinch targeting |

### Optional PC reconciliation · separate owner decision

No sync is needed for release. After merge, use a separate clean clone at the exact owner-approved main SHA. Close PC writers. Preview with `python -B 08_Tools/sync/website_71.py --pc "C:\Users\vijir\Documents\TGeo Atlas"`. Review the 15 replacements and 3 additions above against that SHA. Keep RENDERER.md and src/data/relationships.json. The table hashes describe the original comparison, so expect updated renderer and benchmark hashes after merge.

Only after approval, substitute the full approved main SHA for the placeholder in this single PowerShell command.

~~~powershell
python -B 08_Tools/sync/website_71.py --pc "C:\Users\vijir\Documents\TGeo Atlas" --apply APPROVED_MAIN_SHA
~~~

The script checks current main, HEAD and all 18 expected PC states, backs up originals and plan.json under the printed 09_Archives/sync/backups folder, then verifies replacements. It does not advance the global sync baseline. If interrupted, inspect plan.json. Restore changed paths from files/ and remove only new paths with a null PC hash that still match the plan's repo hash. Stop on intervening edits.

## Owner runbook

1. The owner configured **atlas-production** with only branch **main** and no tags. The API returned only branch_policy. This private repository has no required reviewer rule. Branch restriction alone cannot enforce owner approval. Check [environment settings](https://github.com/vixinityvixinity/geo-atlas/settings/environments) again before dispatch. If available require only @vixinityvixinity and disable bypass. The owner accepted a manual gate for this release. The exact artifact still requires written approval on #57. Record owner, exact main SHA, digest and decision there before dispatch. Keep Sites credentials outside Actions. See [GitHub plan limits](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments).
2. In a clean trusted clone with Python 3.12, Node 22 and Playwright 1.62.1 and its Chromium installed as in verify.yml, without browser overrides, run in PowerShell. Stop on any failure. Verify the printed SHA, counts and digest against the approved record. Inspect the exact main push gate including performance.

~~~powershell
git fetch origin main
git switch --detach origin/main
$sha = git rev-parse HEAD
$sha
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
5. **Separate owner publication approval required.** Before any write, record current live version, source SHA, deployment ID and audience in #57. Baseline v15 above, deployment `appgdep_6b14162449e08191aead8f368b349c4d`. If changed, stop and compare again. With authorization open this existing Sites source on main, preserve its config and replace only dist with the verified contents including removal of stale static files. Repeat drift against that dist. Save the matching Sites source and package, publish that version to the same project and audience and wait for success. Never upload the GitHub workspace or legacy dist.
6. Signed in, hard refresh the canonical URL. Check /build-manifest.json SHA, counts and file hashes, zoom for contours, search both languages, open References and G000015 lab on desktop and phone. Record new version and result on #57.
7. **Rollback** on wrong identity, content, access or failed smoke checks. Halt further changes. With owner authorization redeploy the recorded previous saved version to the same project and audience. If its archive is unavailable, package the recorded Sites source commit unchanged and restore that version. Verify deployment status, prior index and lab against saved bytes and repeat the smoke checks. v15 predates the release manifest. Record restored version and incident in #57.
