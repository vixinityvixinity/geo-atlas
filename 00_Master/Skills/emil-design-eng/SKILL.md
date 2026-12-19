---
name: emil-design-eng
description: Primary design-engineering guide for the Atlas UI (Emil Kowalski). Summary only; see source for full text.
---

# Emil design engineering (summary and pointer)

Source: https://aiforui.dev/skills/emil-design-eng (overview page, "Updated November 2, 2026"). Full skill: `npx skills@latest add emilkowalski/skills --skill emil-design-eng` (repo emilkowalski/skills). The overview page states no licence, so this file is a summary, not a copy. Replace with the full text once licensing is confirmed.

## What the source says
- Decide whether something should animate from how often users see it and in what context.
- Prefer custom curves such as `cubic-bezier(0.23, 1, 0.32, 1)` over built-in easings.
- Build responsive components: press states, origin-aware popovers, tooltips where only the first in a group is delayed.
- Review changes as a Before / After / Why table.

## Precedence in this project
Emil is the primary guide. `../apple-design/SKILL.md` stays for gesture physics and foundations.

| Situation | Wins |
|---|---|
| Whether to animate; frequent or keyboard actions get none | Emil |
| Discrete UI transitions: strong ease-out, under ~300 ms, popovers grow from the trigger | Emil |
| Drag, pan, sheet release, camera: 1:1 tracking, velocity-aware springs, interruptible | Apple |
| Typography, materials | Apple |
| Reduced motion: drop movement, keep opacity/colour | both |

Product preference: anticipatory, near-invisible UI; no control that is not needed right now.
Audit of the current site: see the published design audit page.
