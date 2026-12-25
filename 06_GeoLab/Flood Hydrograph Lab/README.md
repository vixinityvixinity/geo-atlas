# Flood Hydrograph Lab

Open outputs/flood-hydrograph-lab.html. Standalone, no dependencies. A uniform storm falls on a 50 km2 basin; SCS curve number loss plus a triangular unit hydrograph give the flood hydrograph. Drag the basin tip (shape), the land-cover knob (forest to urban), and the rain box edges (intensity, duration). "Hold this curve" pins a comparison.

Checks (from this folder):

    node work/sim-check.cjs      # model: volume conservation, CN hand value, 484 formula, monotonic effects
    NODE_PATH=<global node_modules> node work/check.cjs   # phone/small/desktop in Chromium via Playwright

Simulation manifest: outputs/simulation-assets.json. conceptRefs are proposed Core links (hydrograph g000919, drainage basin g000811, surface runoff g000567, impervious surface g000834, runoff curve number g002902); the permanent asset ID needs owner approval. Not yet adapted to the shared GeoLab layout shell, which was not pushed when this was built.
