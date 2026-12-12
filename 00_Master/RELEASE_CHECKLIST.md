# First Atlas release · owner decision pending

Candidate on main at inspection, 2026-12-12 — **278a281e50d795580392de89631b1f620f52f63c**. Nothing published. Approve only this revision while it is the main tip. This PR adds evidence and tests. Merging it changes the SHA. If main moves, repeat the checks on the new tip, record its full SHA and new manifest digest in #57 and obtain fresh approval before dispatch. Never substitute the PR head or an Actions merge ref.

## Evidence

[Main CI](https://github.com/vixinityvixinity/geo-atlas/actions/runs/48982542486) passed. Its six dist files match the clean local build byte for byte. SHA-256 of build-manifest.json is `b7ca82e6bcab7a847340747ed2e2c7e0f180edabd78a19814192b8e9ca67a01c`. Core schema 0.2.0, data tree `08efe7f421f54d7f64c6c05fa349cddcf0b71fc5`. 571 concepts plus 23 headings, 665 relationships, 681 claims, 327 findings, 150 finding sources. Regions starts with inline geometry and loads hashed fine contours.

Gate passed with 0 errors and 8 warnings. Both layout suites passed on source fixtures. Release touch passed with 594 nodes on desktop and emulated phone, as did audited claim and finding References, GeoLab canvas, English/Thai/ID search and language switching. Rebuild reported no drift. Local Node 24 and Chrome missed one synthetic startup budget at 10,000 nodes on a 4× slowed phone (1,735 ms median, limit below 1,500 ms). Main CI measured 1,274 ms. All local draw budgets passed. Review this variance before approval. No physical handset measurement.

### Published comparison

Anonymous HTTP returned 401. Sites confirmed successful v15 deployment and the source checkout matched its commit `2379a1342644d88fcd6c8d9b9a30580bc4d7d747`. Compared that dist with the release, without a signed-in production interaction test.

- All 71 concepts and labels, 47 aliases, 37 relations, 25 claims, 144 findings and 144 finding source IDs survive. No lost navigation or membership rows. Thirteen concepts gain evidence and all nine coverage records retain prior excerpt pages. HUM-04-p0054-c01 now uses the 2025 Singapore sourcing statement and three scientific references instead of two. Keep Core wording separate from the source claim.
- All three GeoLab files match after newline normalization. V000006 remains external_pending in Core. The website launch map opens Dune Wind Lab at G000015. Both versions filter claims to audited entries. Dark mode, browse, hash navigation, search, zoom, fit and relationship visibility remain.
- Owner UX decision — live has a separate Reset position action clearing the hash, manual Lightweight overview and a parent/provisional legend. Regions has fit and browse, adaptive overview and Relationship lines. These controls are not exact replacements. No missing packaged data or lab was found.
- Owner content decision — 526/571 Thai concept labels and 23/23 Thai heading labels. G000027 through G000071 retain English fallback as on live. Review Thai wording and the held Taiga, Food security ID, 125 links and unclear claim separately under #57. Do not promote held material during publication.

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

## Owner runbook

1. In [repository environments](https://github.com/vixinityvixinity/geo-atlas/settings/environments) create **atlas-production** (absent at inspection). Enable Required reviewers with only the owner @vixinityvixinity and save. Under Deployment branches and tags choose Selected branches and tags, add branch **main** only, no tags. Disable administrator bypass where available. If self-review is blocked, have another authorized maintainer dispatch so the owner can approve. Verify saved rules before dispatch. If reviewer protection is unavailable, stop. See [GitHub environment settings](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments). No Sites secrets in Actions.
2. In a clean trusted clone with Python 3.12, Node 22 and workflow Playwright/Chromium installed, run in PowerShell. Stop on any failure. Verify the printed SHA, counts and digest against the approved record. Inspect the exact main push gate including performance.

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

3. In Actions → verify → Run workflow select **main** and paste the full approved SHA into **approved_commit**. Confirm the run SHA matches. After gate succeeds the owner reviews pending **atlas-production** and approves **prepare-sites** only. This produces an artifact without publishing.
4. Extract **sites-handoff-<sha>** into an empty sibling folder named handoff. Run `python -B -X utf8 08_Tools/build_site.py --check-drift ../handoff/dist` and `git diff --no-index --exit-code 04_Website/.openai/hosting.json ../handoff/.openai/hosting.json`. Require no differences. Check hidden config, project `appgprj_6b0f00112b748191927c716d344d77cb`, custom audience, static dist and [canonical URL](https://geography-concept-space.cladant8.chatgpt.site/).
5. **Separate owner publication approval required.** Before any write, record current live version, source SHA, deployment ID and audience in #57. Baseline v15 above, deployment `appgdep_6b14162449e08191aead8f368b349c4d`. If changed, stop and compare again. With authorization open this existing Sites source on main, preserve its config and replace only dist with the verified contents including removal of stale static files. Repeat drift against that dist. Save the matching Sites source and package, publish that version to the same project and audience and wait for success. Never upload the GitHub workspace or legacy dist.
6. Signed in, hard refresh the canonical URL. Check /build-manifest.json SHA, counts and file hashes, zoom for contours, search both languages, open References and G000015 lab on desktop and phone. Record new version and result on #57.
7. **Rollback** on wrong identity, content, access or failed smoke checks. Halt further changes. With owner authorization redeploy the recorded previous saved version to the same project and audience. If its archive is unavailable, package the recorded Sites source commit unchanged and restore that version. Verify deployment status, prior index and lab against saved bytes and repeat the smoke checks. v15 predates the release manifest. Record restored version and incident in #57.
