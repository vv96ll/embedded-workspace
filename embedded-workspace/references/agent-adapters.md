# Agent adapters

Skill instructions, templates, and `init_workspace.py` are agent-neutral. Discovery paths depend on the host tool:

| Agent | Skill Location | Project Rule Entry | Notes |
|---|---|---|---|
| Codex | `~/.codex/skills/embedded-workspace/` (or `$CODEX_HOME/skills/`) | `AGENTS.md` | Native hierarchical `AGENTS.md` loading |
| Claude Code | `~/.claude/skills/embedded-workspace/` or `.claude/skills/embedded-workspace/` | `CLAUDE.md` (`@AGENTS.md`) | `init_workspace.py --adapter claude` generates `@AGENTS.md` in root and `firmware/CLAUDE.md` (relies on native ancestor walk) |
| Antigravity | `~/.gemini/config/skills/embedded-workspace/` | `AGENTS.md` / workspace rules | Discovers `SKILL.md` automatically from skills directory |
| Cursor | Tool-documented skills / rules location | `.cursor/rules/` or `AGENTS.md` | Point to `AGENTS.md` rather than duplicating rules |
| Gemini CLI | Tool-documented skills location | `GEMINI.md` (`@./AGENTS.md`) or `.gemini/settings.json` | Set `{"contextFileName": ["AGENTS.md", "GEMINI.md"]}` in `.gemini/settings.json`, or run `init_workspace.py --adapter gemini` to generate `@./AGENTS.md` in `GEMINI.md` and `firmware/GEMINI.md` |
| GitHub Copilot | `.github/skills/embedded-workspace/` (if enabled) | `.github/copilot-instructions.md` | Keep concise pointer to root & `firmware/AGENTS.md` |

Rules:
- Generate tool-specific entry points only when requested or in active use.
- Do not invent import directives; if only a copied rule file is supported, mark it as generated from `AGENTS.md`.
- Agents without hierarchical rule loading must explicitly read both root `AGENTS.md` and `firmware/AGENTS.md` for firmware tasks.
