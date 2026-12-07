---
name: tgeo-spatial-layout
description: Design or change stable concept geometry and weighted layout for the continuous TGeo Atlas.
---

# TGeo Spatial Layout

Use permanent Core concept IDs as position keys. Use one world across zoom, viewport size, cluster navigation and lightweight overview. Cluster navigation may fit a camera and change the browse list. It must preserve neighboring and cross-branch concepts in the spatial index.

Read `04_Website/src/atlas-semantic.js` for scores and equilibrium and `04_Website/src/atlas-branch-contours.js` for layout seeds. Keep world anchors separate from transient displacement. Preserve seeded positions as the layout reference and verify stable home coordinates when panning, zooming, browsing, toggling links and rotating.

Read Core relationship strength as a bounded 0–1 assessment. Null is unassessed, zero is assessed and supplies no layout force. Preserve visibility and verification state, and keep editorial navigation and exam relevance distinct from relationship strength. Nearby concepts and visual branch contours express layout, with claims and findings presented in the inspector.

For algorithm tradeoffs, read [Node-Link and Diagram Layout](../upstream/openai-visualization/skills/node-link-and-diagram-layout/SKILL.md).
