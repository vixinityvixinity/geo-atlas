---
name: tgeo-adaptive-rendering
description: Change viewport indexing, zoom-driven detail, frame scheduling or elastic interaction in the continuous TGeo Atlas.
---

# TGeo Adaptive Rendering

Keep the viewport in CSS pixels and the spatial index in world coordinates. Use padded bounds to query nearby detail and world tile representatives at distant zoom. Preserve representative IDs, selected nodes and moving nodes. Keep layout, bounds and interaction state independent of which marks are rendered.

Use the Canvas renderer and the existing DOM search, browse and inspector. Budget visible marks and incident edges before drawing, and reuse cached geometry. Under reduced motion, keep direct manipulation and restore home positions without a settle animation. Reschedule frames only while motion or input requires them.

The site loads offline from embedded Core JSON. Treat viewport detail loading as local selection until an explicit data-delivery change introduces versioned tiles. Measure installation, drawing and frame cadence with the [benchmark protocol](../../../04_Website/RENDERER.md).

Read [Canvas2D Data Visualization](../upstream/openai-visualization/skills/canvas2d-data-visualization/SKILL.md) for renderer tradeoffs and [Web Motion](../upstream/web-motion/SKILL.md) for reduced-motion and interaction review.
