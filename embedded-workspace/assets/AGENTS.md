# AGENTS.md

## Workspace

- Start from `README.md` to locate projects, hardware targets, and key materials.
- Core directories: `requirements/`, `hardware/`, `firmware/`, `software/`, `docs/`. Respect existing directory names, independent Git repositories, and more specific local rules.

## Engineering facts & materials

- Verify MCU, pinout, clock, peripheral, and dependency facts against `current` datasheets, schematics, matching SDK sources, and project code. State uncertainty instead of guessing.
- Keep original files and previous revisions. New material arrivals default to `pending`; develop against `current` baselines unless asked to compare revisions. Update `README.md` indexes and affected links when organizing files.

## Tools & scripts

- Reuse and extend existing project build, flash, test, and automation scripts before writing new ones. Place project-specific scripts inside their owning project and shared automation in `scripts/`; do not leave one-off throwaway scripts in the repository.
- Keep scripts reusable and portable: pass paths, ports, targets, and options via CLI arguments or environment variables, resolve relative paths from the script's location rather than `cwd`, and prefer standard libraries or existing project tools over extra dependencies.
- Make scripts reliable: validate required tools and inputs up front, check subprocess exit codes and fail with non-zero status and clear errors (never fail silently), set timeouts on serial/probe/network/wait operations, and avoid unintended overwrites (support `--dry-run` where destructive or multi-file).
- Document script usage via `--help` (and register recurring entry points in the owning `README.md`), keep script line endings valid (`.sh` LF, `.bat`/`.cmd` CRLF), and run a real smoke or boundary check after creating or editing a script.

## Validation & safety

- Check changed behavior proportionally using existing commands; skip builds for doc-only edits.
- Preserve existing line endings (`CRLF`/`LF`) and file encoding when editing existing files; do not reformat unrelated files. For new text files, follow `.gitattributes` (default `LF`; `CRLF` for `.bat`/`.cmd`).
- Distinguish code review, build, software tests, flash verification, board behavior, and physical measurements. Never claim an unperformed check passed.
- Ask before irreversible flash lock/fuse/protection changes, destructive file deletion, or Git commit/push/history rewrites unless explicitly requested.
