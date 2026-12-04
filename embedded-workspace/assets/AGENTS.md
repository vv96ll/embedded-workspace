# AGENTS.md

## Workspace

- Start from `README.md` to locate projects, hardware targets, and key materials.
- Core directories: `requirements/`, `hardware/`, `firmware/`, `software/`, `docs/`. Respect existing directory names, independent Git repositories, and more specific local rules.

## Engineering facts & materials

- Verify MCU, pinout, clock, peripheral, and dependency facts against `current` datasheets, schematics, matching SDK sources, and project code. State uncertainty instead of guessing.
- Keep original files and previous revisions. New material arrivals default to `pending`; develop against `current` baselines unless asked to compare revisions. Update `README.md` indexes and affected links when organizing files.

## Validation & safety

- Reuse existing project build, test, and flash commands. Check changed behavior proportionally; skip builds for doc-only edits.
- Distinguish code review, build, software tests, flash verification, board behavior, and physical measurements. Never claim an unperformed check passed.
- Ask before irreversible flash lock/fuse/protection changes, destructive file deletion, or Git commit/push/history rewrites unless explicitly requested.
