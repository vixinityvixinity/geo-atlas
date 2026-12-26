# Longshore Drift Lab

Open outputs/longshore-drift-lab.html. Standalone, no dependencies. A one-line shoreline model: waves arrive at an angle, move sand along the coast, and groynes interrupt it. Drag the wave arrow, tap the shore to add a groyne, drag a groyne or its tip to move or lengthen it.

Checks (from this folder):

    node work/sim-check.cjs   # sediment budget, mirror symmetry, match to the diffusion solution
    node work/check.cjs       # phone, desktop, small window in Chromium via Playwright

Limits are in the lab's Method panel and SCIENTIFIC-REFERENCES.md. Not yet linked to Core assets.json; the concept references (Longshore drift G000836, Groyne G002409, Spit G000737, Sandy beach G000465, Beach G000860) are proposals and need an owner-approved asset ID.
