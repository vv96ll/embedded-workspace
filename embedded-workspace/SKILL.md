---
name: embedded-workspace
description: Initialize, re-initialize/upgrade, migrate, or organize embedded product workspaces (AGENTS.md guidance, README material indexes, loose root materials), or update this installed embedded-workspace skill (e.g. "update embedded-workspace", "更新 embedded-workspace", "更新这个 Skill").
---

# Embedded Workspace

Manage an embedded product workspace containing requirements, hardware, firmware, companion software, and documentation.

## Mode routing

- **1. Initialize** (brand-new workspace) -> follow **Initialize**.
- **2. Re-initialize / complete** (existing workspace, older scaffold upgrade, or legacy project migration) -> follow **Re-initialize or complete**.
- **3. Organize** (classify loose root materials or adopt material revisions) -> follow **Organize root materials**.
- **4. Update skill** (requests such as `"update embedded-workspace"`, `"更新 embedded-workspace"`, `"更新这个 Skill"`) -> follow **Update this skill** only; do not modify any project workspace.
- Inspect the workspace root (existing guidance, `README.md`, immediate entries, Git boundaries) before acting on Modes 1–3. Never guess MCU, board, SDK, probe, toolchain, or build/flash commands. Read [references/layout.md](references/layout.md) and [references/agent-adapters.md](references/agent-adapters.md) on demand.

## 1. Initialize

- For a brand-new or standard-layout workspace, run `python <skill-path>/scripts/init_workspace.py <workspace-root>` (supports `--dry-run`, `--adapter claude`, `--adapter gemini`). It creates missing core directories, `AGENTS.md`, `firmware/AGENTS.md`, `README.md`, and minimal `.gitignore` / `.gitattributes` without overwriting existing files.
- Populate `README.md` with verified facts only. Create tool-specific entry points only when requested or clearly in use; agents without hierarchical rule loading must read both root `AGENTS.md` and `firmware/AGENTS.md` for firmware tasks.
- Initialization alone does not move existing files, create firmware projects, import SDKs, flash hardware, or run Git commits.

## 2. Re-initialize or complete

- **Interactive migration for existing projects**: when an existing workspace contains non-standard directories (such as `fw/`, `hw/`, `MCU_Code/`, `PCB_Files/`) or loose root materials, inspect first and present clear options for the user to choose (never move or rename existing directories without confirmation):
  1. Keep existing directory names in place — add/merge guidance and map existing paths in `README.md`.
  2. Organize loose root materials only — leave existing project directories untouched.
  3. Migrate specified directories and files into the standard layout — present the exact `old -> new` plan and cross-directory risks before moving.
- **Migration safety guardrails** (when the user approves migrating files or directories):
  - Before moving project or shared directories, check `Makefile`, `CMakeLists.txt`, `Cargo.toml`, `SConstruct`, `*.uvproj*`, `*.ewp`, `*.wvproj`, `*.cproject`, `*.kicad_pro`, `*.PrjPcb`, scripts, and `.gitmodules` for cross-directory `../` references and flag risks in the proposal.
  - Use `git mv` for tracked items inside the same Git repository; move independent sub-repositories intact (preserving `.git`, warning if submodules need path updates).
  - Never overwrite an existing destination; after moving, update `README.md` and affected relative links, report the full `old -> new` table, and note any IDE project re-open or build verification needed.
- **Template & rule sync**:
  - Default (safe incremental upgrade): compare the workspace against [assets/AGENTS.md](assets/AGENTS.md), [assets/firmware-AGENTS.md](assets/firmware-AGENTS.md), [assets/workspace-readme.md](assets/workspace-readme.md), and `init_workspace.py` defaults (`.gitignore`, `.gitattributes`). Add missing files without creating parallel folders, merge missing compatible sections/entries, and preserve custom rules plus filled-in `README.md` facts and indexes.
  - Explicit reset: only when the user explicitly asks to overwrite rule templates, preview with `python <skill-path>/scripts/init_workspace.py <workspace-root> --reset-rules --dry-run` (plus any requested `--adapter`), confirm changes, then run without `--dry-run` (`--reset-rules` never overwrites `README.md`).
- **Git repository boundaries**:
  - If `firmware/` (or the actual firmware directory) is an independent Git repository (`.git` present) lacking `AGENTS.md`, confirm whether to track it there, ignore via `.git/info/exclude`, or fold firmware rules into root `AGENTS.md`.
  - `.gitattributes` applies only to the Git repository containing it; confirm before adding `.gitattributes` to an existing repository or sub-repository, or bulk-normalizing line endings.

## 3. Organize root materials

- Organize only when requested. Classify loose root files and loose non-project folders by purpose using name, format, and enough content to decide; create destination directories on demand.
- Move clearly classified items directly with standard file operations, respecting five safety rules:
  1. Never overwrite an existing destination file or folder (guard against silent overwrites such as POSIX `mv`).
  2. Leave protected root items in place: dotfiles and IDE/agent directories (`.git*`, `.vscode/`, `.claude/`, `.cursor/`, `.env*`), `README.md`, `LICENSE`, guidance files, manifests, build files, scripts, and configs.
  3. Loose non-project folders at root (e.g., `BoardA_Gerber_V2/`, `Datasheets/` without project/repo markers such as `.git/`, `CMakeLists.txt`, `Makefile`, `Cargo.toml`, `SConstruct`, `*.uvproj*`, `*.ewp`, `*.ioc`, `*.wvproj`, `*.cproject`, `*.kicad_pro`, `*.PrjPcb`, `platformio.ini`) may be moved as a unit when clearly classified; folders containing project/repo markers stay in place.
  4. Do not unpack archives automatically; leave uncertain or conflicting items in place and report them together.
  5. Check references before moving files linked by projects or scripts.
- Follow [references/layout.md](references/layout.md) for revision grouping (`current`, `pending`, `superseded`). Support standalone revision-adoption requests (`pending` -> `current`, previous `current` -> `superseded`) in `README.md` (or `docs/materials-index.md`) without requiring file moves.
- Update `README.md` (or `docs/materials-index.md`) and affected relative links afterward. Wrap Markdown links whose filenames contain spaces or parentheses in `<...>` (or percent-encode them).

## 4. Update this skill

- Locate the active installed skill directory (`<skill-path>`). Do not modify any project workspaces or other agents' installations unless requested.
- Preview first: `python <skill-path>/scripts/update_skill.py --dry-run` (supports `--source <local-dir>` and `--ref <branch-tag-or-commit>`). Stop if already up to date.
- Apply update: `python <skill-path>/scripts/update_skill.py`. By default local-only files are kept and reported as `extra (kept)`; pass `--prune` only after reviewing the preview and getting user confirmation to delete obsolete local files.
- If the target skill directory has uncommitted Git changes, the script warns on `--dry-run` and refuses to overwrite; report and stop.
- Report the source commit, changed files, and any `extra (kept)` files. Remind the user that existing project workspaces can be upgraded separately via **Re-initialize** if desired.

## Finish

- Verify any newly edited Markdown links, then report changes and unresolved items concisely. When files or folders are moved, include a concise `old -> new` move table in the report for traceability. Do not run unrelated builds, hardware flashing, or Git commits unless requested.
