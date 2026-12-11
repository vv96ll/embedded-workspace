# Embedded Workspace Skill

English | [简体中文](README.zh-CN.md)

An agent-neutral skill for initializing embedded product workspaces, generating lean `AGENTS.md` guidance and `README.md` indexes, and organizing loose root materials by purpose. Requires Python 3.9+ (standard library only).

## Workspace layout

```text
workspace/
├── AGENTS.md
├── README.md
├── .gitignore
├── .gitattributes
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

To update an existing installation, ask your agent `"Update embedded-workspace"`, run `python <skill-path>/scripts/update_skill.py --dry-run` (then without `--dry-run`, plus `--prune` if you want to remove obsolete local files), or `git pull` and re-copy `embedded-workspace/`.

## Usage with an agent

- **Initialize**: "Use `embedded-workspace` to initialize this product workspace without creating firmware projects or moving existing files."
- **Re-initialize / migrate**: "Re-initialize this existing workspace to merge the latest `AGENTS.md` and `.gitattributes` rules; inspect existing directories and propose migration options before moving anything."
- **Organize**: "Organize loose root files by purpose, keep new schematic arrivals as `pending`, and update the material index."
- **Update skill**: "Update `embedded-workspace`."

## CLI tools

```bash
python embedded-workspace/scripts/init_workspace.py /path/to/workspace
python embedded-workspace/scripts/init_workspace.py /path/to/workspace --dry-run
python embedded-workspace/scripts/init_workspace.py /path/to/workspace --adapter claude --adapter gemini
python embedded-workspace/scripts/init_workspace.py /path/to/workspace --reset-rules --dry-run

python /path/to/installed/embedded-workspace/scripts/update_skill.py --dry-run
python /path/to/installed/embedded-workspace/scripts/update_skill.py
```

Existing files are never overwritten by default; `--reset-rules` updates managed rule/config files when changed and never overwrites `README.md`. `update_skill.py` also accepts `--ref <branch|tag|sha>` to pin a release or commit, and `--prune` to remove obsolete local files. Generated `.gitattributes` defaults text files to LF, keeps `.bat`/`.cmd` as CRLF, marks `.hex`/`.s19`/`.srec` as `-text`, and marks `.bin`/`.elf`/`.axf`/`.uf2` as `binary` to protect firmware images and checksums. `--adapter claude` adds `CLAUDE.md` and `firmware/CLAUDE.md` importing `@AGENTS.md`; `--adapter gemini` adds `GEMINI.md` and `firmware/GEMINI.md` importing `@./AGENTS.md`.

`init_workspace.py` targets new or standard workspace layouts. For existing workspaces with non-standard directory names (such as `fw/` or `hw/`), let the agent merge targeted templates from `embedded-workspace/assets/` instead of creating parallel folders.

## Testing

```bash
python -m unittest discover -s tests -v
```
