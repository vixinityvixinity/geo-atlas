# Renderer skills

Start Codex or Claude Code in the repository checkout to discover the project entry points under `.agents/skills` and `.claude/skills`. Both point to one set of source skills and supporting references here. This works with ordinary Windows Git checkouts and does not require symlinks or global installation.

| Upstream | Installed entry point | Review |
| --- | --- | --- |
| OpenAI Build Web Data Visualization | `data-visualization` | Vendored plugin bundle, including all 18 skills, references, and templates. Reviewed the routing, node-link, Canvas, accessibility and testing guidance and inspected the Playwright templates. Plugin manifest declares MIT. |
| Anthropic Frontend Design | `frontend-design` | Preserved the skill and its Apache-2.0 license. |
| Ivar Abrahamsen Browser Screenshot | `browser-screenshot` | Preserved the MIT license and reviewed the Bash/Playwright helper. The project Windows QA path uses the existing Node.js Playwright harness. |
| SvaraNova Web Motion | `web-motion` | Preserved all three supporting references and the upstream MIT license. |

[The lockfile](renderer-skills.lock.json) records the full reviewed commits, source paths, license metadata, and file SHA-256 hashes. Upstream source bytes are unchanged. The two clients' entry points supply project-relative discovery and use the current client's permissions.

Shared project guidance is available as `tgeo-spatial-layout`, `tgeo-adaptive-rendering`, `tgeo-label-placement` and `tgeo-visual-qa`. The existing Apple Design skill remains at [apple-design](apple-design/SKILL.md).
