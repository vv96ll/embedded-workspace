# Embedded Workspace Skill

English | [简体中文](README.zh-CN.md)

An agent-neutral skill for initializing embedded product workspaces, generating lean `AGENTS.md` guidance and `README.md` indexes, and organizing loose root materials by purpose. Requires Python 3.9+ (standard library only).

## Workspace layout

```text
workspace/
├── AGENTS.md
├── README.md
├── .gitignore
├── requirements/   # Specifications, acceptance criteria
├── hardware/       # Schematics, PCB, BOM, manufacturing, datasheets
├── firmware/       # Firmware projects
│   └── AGENTS.md   # Firmware-specific rules
├── software/       # Companion apps and tools
└── docs/           # Architecture, interfaces, guides
```

Optional directories (`mechanical/`, `assets/`, `references/`, `tasks/`, `tests/`, `scripts/`, `releases/`) are created on demand. See [layout.md](embedded-workspace/references/layout.md) for classification and revision rules.

## Installation & updating

Clone this repository and copy **only the inner `embedded-workspace/` folder** into your agent's skill directory:

- **Codex**: `~/.codex/skills/embedded-workspace/` (or `$CODEX_HOME/skills/embedded-workspace/`)
- **Claude Code**: `~/.claude/skills/embedded-workspace/` or `.claude/skills/embedded-workspace/`
- **Antigravity**: `~/.gemini/config/skills/embedded-workspace/`
- **Other agents**: see [agent-adapters.md](embedded-workspace/references/agent-adapters.md), or instruct the agent to read [SKILL.md](embedded-workspace/SKILL.md).

To update an existing installation, run `git pull` in your clone and re-copy `embedded-workspace/` into your agent's skill directory.

## Usage with an agent

- "Use `embedded-workspace` to initialize this product workspace without creating firmware projects or moving existing files."
- "Complete `AGENTS.md` and `README.md` for this existing workspace while preserving directory names and Git repositories."
- "Organize loose root files by purpose, keep new schematic arrivals as `pending`, and update the material index."

## CLI initialization

```bash
python embedded-workspace/scripts/init_workspace.py /path/to/workspace
python embedded-workspace/scripts/init_workspace.py /path/to/workspace --dry-run
python embedded-workspace/scripts/init_workspace.py /path/to/workspace --adapter claude
python embedded-workspace/scripts/init_workspace.py /path/to/workspace --adapter gemini
```

Existing files are never overwritten. `--adapter claude` adds `CLAUDE.md` and `firmware/CLAUDE.md` importing `@AGENTS.md`; `--adapter gemini` adds `GEMINI.md` and `firmware/GEMINI.md` importing `@./AGENTS.md`.

`init_workspace.py` targets new or standard workspace layouts. For existing workspaces with non-standard directory names (such as `fw/` or `hw/`), let the agent merge targeted templates from `embedded-workspace/assets/` instead of creating parallel folders.

## Testing

```bash
python -m unittest discover -s tests -v
```
