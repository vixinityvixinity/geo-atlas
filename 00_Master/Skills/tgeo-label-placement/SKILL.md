---
name: tgeo-label-placement
description: Fit readable, collision-aware map labels for Thai and English concepts across TGeo Atlas zoom levels and screen sizes.
---

# TGeo Label Placement

Place labels in CSS pixels after projecting nodes, using the actual font and measured text width. Give selection priority, then branch landmarks, then concept importance with a permanent-ID tie break. Try nearby alternate anchors before suppressing a label, and keep placed labels inside the usable map area.

Use one placement result for painting and hit testing. Verify collision-free boxes and label access near viewport edges, in dense cells and after resize. Suppression affects only the map layer. Keep full names in search, browse and the inspector, and keep keyboard navigation available. Test Thai grapheme boundaries whenever truncation changes.

Read [Accessibility and Inclusive Visualization](../upstream/openai-visualization/skills/accessibility-and-inclusive-visualization/SKILL.md) for non-visual access and redundant encodings.
