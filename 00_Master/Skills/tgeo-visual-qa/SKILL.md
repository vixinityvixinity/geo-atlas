---
name: tgeo-visual-qa
description: Verify TGeo Atlas interaction, screenshots, accessibility and renderer performance across viewport sizes and graph scales.
---

# TGeo Visual Qa

Build the offline website from `04_Website` and run `check-atlas.cjs` and `check-references.cjs`. Test initial view, selected detail, cluster browsing, drag return, pan and pinch, reduced motion, bilingual search, and the Dune Wind Lab. Inspect actual desktop and touch-emulated mobile screenshots for clipping, crowding and lost labels.

Use the [benchmark protocol](../../../04_Website/RENDERER.md) for 71, 200, 500, 1,000, 1,900 and 5,000 concepts. Keep synthetic records in memory. Report install and draw times with frame cadence, viewport, hardware, browser and emulation limits. Run the workspace gate before handoff.

Use [Testing Data Visualizations](../upstream/openai-visualization/skills/testing-data-visualizations/SKILL.md) for test design. Use the project Playwright harness for Windows screenshots and [Browser Screenshot](../upstream/browser-screenshot/SKILL.md) when its shell and browser prerequisites are available.
