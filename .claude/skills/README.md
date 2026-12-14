# Design skills for this repo

Claude Code loads these skills, and the 21st MCP server in `/.mcp.json`, when it works in this repository. Each folder is copied unchanged from its source (tests and fixtures left out) and keeps its own LICENSE.

| Skill folder | Source | Commit | Licence |
|---|---|---|---|
| hallmark | https://github.com/Nutlope/hallmark | 04977e1 | MIT |
| unslop | https://github.com/heydamir/unslop (by Damir Sokolovsky) | 896748a | CC BY 4.0 |
| hairline-create, hairline-adopt | https://github.com/lucasmarkes/hairline | 034f4bf | MIT |
| astryx | https://github.com/meta/astryx (plugins/astryx) | 1cd9f6f | MIT |
| 21st-* (nine skills) | https://github.com/21st-dev/magic-mcp | 4c9de1c | ISC |

Notes
- The site is plain HTML built by `web/build.py`. Astryx, Hairline's React wrapper and 21st components are React; use them only in a trial branch.
- 21st MCP asks you to sign in to 21st.dev on first use. Some of its component code is paid.
- Hallmark's image script calls Together AI only when TOGETHER_API_KEY is set. Unslop offers paid image services and always asks first.
- The site's own rules still win: no made-up content and the banned AI-design list (see project notes).
- Run the Hallmark checker: `node .claude/skills/hallmark/scripts/sloplint.mjs site/index.html`
