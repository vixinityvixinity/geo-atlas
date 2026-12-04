# Dune Wind Lab source

Open outputs/dune-wind-lab.html to use the standalone lab. Keep the two HTML files in outputs together to open the lab from the Dunes concept in the atlas viewer.

The original authoring layout is preserved. The base viewer required by the integration script is in viewer-base. From this folder, run the following only if you want to regenerate the integrated viewer.

    node work/integrate.cjs viewer-base/geography_concept_space.html

Run the recovered browser tests from this folder with:

    node work/check.cjs

The tests use Microsoft Edge and Playwright from the Codex bundled runtime. They check the phone and desktop layouts, atlas launch, touch and keyboard controls, challenge feedback, and analytical transport cases. Test screenshots are written to work.

The lab uses synthetic wind classes and a fixed 12-knot threshold at 10 m. Its drift metrics describe potential transport. The dune panels are static, idealized sketches and omit vegetation, terrain, sediment budgets, and time evolution. See SCIENTIFIC-REFERENCES.md and the lab's Methods panel.
