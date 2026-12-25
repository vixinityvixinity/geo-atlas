# Demographic Transition Lab

Open outputs/demographic-transition-lab.html (single file, no dependencies, uses the GeoLab shell). Drag the four round handles on the timeline to set when fertility and life expectancy start and stop changing and where they end up; the population pyramid, birth and death rates, growth and population momentum follow from a cohort (Leslie matrix) projection. Drag elsewhere on the timeline, or use the numbered stage buttons, to move through time.

Checks (from this folder):

    node work/sim-check.cjs                                   # model only, plain node
    NODE_PATH=<global node_modules> node work/check.cjs       # phone, desktop, small window in Chromium (Playwright)

Verified results of sim-check: replacement TFR 2.11 at life expectancy 80; a stable population at its own replacement TFR has momentum 1.000; births minus deaths match the growth rate each step; Keyfitz/Frauenthal approximation b*e0/sqrt(NRR) is within 1% of the exact momentum for a stable population (TFR 4, e0 60); the lab's challenge is achievable.

Shell: the CSS and JS between the GL markers were inlined from 06_GeoLab/Shell (draft PR 150). This lab is not yet in `labs` in Shell/inline.py; add it there once PR 150 merges (path: 06_GeoLab/Demographic Transition Lab/outputs/demographic-transition-lab.html).

Model limits are in the lab's Methods panel and SCIENTIFIC-REFERENCES.md. Manifest entry: outputs/simulation-assets.json. Concept links are proposed, not allocated; the asset ID needs owner approval.
