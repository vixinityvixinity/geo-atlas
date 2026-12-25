# River Meander Lab

Open outputs/river-meander-lab.html. Standalone, no dependencies. Shows a river centreline migrating by a Howard and Knutson (1984) style kinematic model: bends grow toward outer banks, skew downstream, and cut off as oxbow lakes.

Checks (from this folder):

    node work/sim-check.cjs      # model only, plain node
    node work/check.cjs          # phone and desktop in Chromium via Playwright

Model limits are in the lab's Methods panel and in SCIENTIFIC-REFERENCES.md. Simulation manifest: outputs/simulation-assets.json (same schema as Dune Wind Lab). Not yet linked to Core assets.json, which needs an owner-approved asset ID.
