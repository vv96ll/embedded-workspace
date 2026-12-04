# Project workspace

## Workspace map

| Path | Purpose |
|---|---|
| `requirements/` | Requirements, specifications, acceptance criteria |
| `hardware/` | Schematics, PCB, BOM, manufacturing, component references |
| `firmware/` | Firmware projects and repositories |
| `software/` | Companion software and independent tools |
| `docs/` | Project design, interfaces, analysis, and guides |

Optional directories are added on demand. Independent repositories may live inside this workspace.

## Projects & targets

| Project | Target MCU / Board | SDK / Toolchain | Probe / Build & Flash | Path |
|---|---|---|---|---|

Add verified project entries as repositories and hardware targets are confirmed.

## Key materials

| Object | Type | Version | Status | Path / Source |
|---|---|---|---|---|

Group revisions by object and type; keep originals. Status: `current` (adopted), `pending` (received), `superseded` (replaced). Component docs live in `hardware/references/`; vendor SDK archives in `references/sdk/`.

## Agent guidance

Read root `AGENTS.md` for shared workspace rules and `firmware/AGENTS.md` for firmware work.
