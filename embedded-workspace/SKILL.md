---
name: embedded-workspace
description: Initialize or complete embedded product workspaces, generate shared AGENTS.md guidance and README material indexes, and organize loose root materials by purpose.
---

# Embedded Workspace

Manage an embedded product workspace containing requirements, hardware, firmware, companion software, and documentation.

## Scope

- Choose **initialize/complete** or **organize** based on the request. Initialization does not move existing files, create firmware projects, import SDKs, flash hardware, or run Git commits.
- Inspect the workspace root (existing guidance, `README.md`, immediate entries) first. Preserve existing directory names, projects, Git repository boundaries, and user rules; map non-standard directories in `README.md` instead of renaming them.
- Read [references/layout.md](references/layout.md) for classification and revision rules, and [references/agent-adapters.md](references/agent-adapters.md) when setting up tool-specific entry points.

## Initialize or complete

- For a new or standard-layout workspace, run `python <skill-path>/scripts/init_workspace.py <workspace-root>` (supports `--dry-run`, `--adapter claude`, and `--adapter gemini`). It creates missing core directories, `AGENTS.md`, `firmware/AGENTS.md`, `README.md`, and a minimal `.gitignore` without overwriting existing files.
- For an existing workspace (especially with non-standard directories such as `fw/` or `hw/`), do not create parallel folders. Apply targeted additions from [assets/AGENTS.md](assets/AGENTS.md), [assets/firmware-AGENTS.md](assets/firmware-AGENTS.md), and [assets/workspace-readme.md](assets/workspace-readme.md): preserve existing guidance and merge only missing compatible sections into existing files or the actual firmware directory.
- Independent Git repository boundary: if `firmware/` (or the actual firmware directory) is itself an independent Git repository (`.git` present) and lacks `AGENTS.md`, confirm with the user whether to add and track it in that repo, ignore it via `.git/info/exclude`, or fold firmware rules into root `AGENTS.md` rather than silently dirtying the firmware repository.
- Update `README.md` with verified workspace facts only. Never guess MCU, board, SDK, probe, toolchain, or build/flash commands.
- Create tool-specific entry points only when requested or clearly in use. Agents without hierarchical rule loading must read both root `AGENTS.md` and `firmware/AGENTS.md` for firmware tasks.

## Organize root materials

- Organize only when requested. Classify loose root files and loose non-project folders by purpose using name, format, and enough content to decide; create destination directories on demand.
- Move clearly classified items directly with standard file operations, respecting five safety rules:
  1. Never overwrite an existing destination file or folder (guard against silent overwrites such as POSIX `mv`).
  2. Leave protected root items in place: dotfiles and IDE/agent directories (`.git*`, `.vscode/`, `.claude/`, `.cursor/`, `.env*`), `README.md`, `LICENSE`, guidance files, manifests, build files, scripts, and configs.
  3. Loose non-project folders at root (e.g., `BoardA_Gerber_V2/`, `Datasheets/` without project/repo markers such as `.git/`, `CMakeLists.txt`, `Makefile`, `*.uvprojx`, `*.ioc`, `*.wvproj`, `*.kicad_pro`, `platformio.ini`) may be moved as a unit when clearly classified; folders containing project/repo markers stay in place.
  4. Do not unpack archives automatically; leave uncertain or conflicting items in place and report them together.
  5. Check references before moving files linked by projects or scripts.
- Follow [references/layout.md](references/layout.md) for revision grouping (`current`, `pending`, `superseded`). Support standalone revision-adoption requests (`pending` -> `current`, previous `current` -> `superseded`) in `README.md` (or `docs/materials-index.md`) without requiring file moves.
- Update `README.md` (or `docs/materials-index.md`) and affected relative links afterward. Wrap Markdown links whose filenames contain spaces or parentheses in `<...>` (or percent-encode them).

## Finish

- Verify any newly edited Markdown links, then report changes and unresolved items concisely. When files or folders are moved, include a concise `old -> new` move table in the report for traceability. Do not run unrelated builds, hardware flashing, or Git commits unless requested.
