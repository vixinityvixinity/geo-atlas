# Wind and Coriolis Lab

Open outputs/wind-coriolis-lab.html. Standalone, no dependencies. Story steps on the left (top on phones), the map is the interface: drag the H and L pressure centres, the white probe, the latitude bar on the right edge (crossing the equator flips the hemisphere) and the friction bar along the bottom. The probe shows the pressure force, Coriolis force, friction and resulting wind.

Checks (from this folder):

    node work/sim-check.cjs                                  # physics only
    NODE_PATH=<playwright modules> node work/check.cjs       # desktop, phone, small window

Simplifications are in the lab's "Method and limits" panel, in outputs/simulation-assets.json and SCIENTIFIC-REFERENCES.md. Not yet linked to Core assets.json: that needs an owner-approved asset ID. Candidate concept links are proposed in simulation-assets.json only as search terms (no IDs invented) — see below.
