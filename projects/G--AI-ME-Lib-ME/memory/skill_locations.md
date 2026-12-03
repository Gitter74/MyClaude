---
name: skill_locations
description: Where custom skills and slash commands are stored on this machine
type: reference
---

Custom skills (slash commands) are stored as `.md` files in:
- **Global**: `C:/Users/bart/.claude/commands/` — available in all projects
- **Project-level**: `.claude/commands/` inside a project folder

Skill *source files* (drafts/originals) are kept at:
- `G:\AI\ME_Lib\.claude\skills\` — e.g. `line-out-vars.skill.md`

To deploy a skill, copy it (without the `.skill` infix) to `C:/Users/bart/.claude/commands/`.
