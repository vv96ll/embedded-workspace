# Layout and classification

Core directories: `requirements/`, `hardware/`, `firmware/`, `software/`, `docs/`.

Optional directories (create on demand):

| Directory | Purpose |
|---|---|
| `mechanical/` | CAD, enclosures, mechanical assemblies |
| `assets/` | Shared UI graphics, fonts, animations, audio |
| `references/` | External protocol specs, unintegrated examples, original SDK packages |
| `tasks/` | Plans, issues, progress notes |
| `tests/` | System tests, hardware integration, test evidence |
| `scripts/` | Workspace-level automation |
| `releases/` | Versioned firmware/product deliveries and release notes |

A workspace may contain multiple independent repositories. Keep project-specific dependencies, unit tests, and build outputs inside their owning project.

## Embedded artifacts placement

- Component datasheets, reference manuals, errata, and application notes -> `hardware/references/<vendor-or-part>/`.
- Schematics, atomic EDA/PCB project folders (`hardware/pcb/<board>/`, kept together as a unit), BOM, Gerbers, pick-and-place, and 3D STEP -> `hardware/` (e.g., `hardware/schematics/<board>/`, `hardware/pcb/<board>/`, `hardware/manufacturing/<board>/`); enclosure/CAD assemblies -> `mechanical/`.
- Lab measurements, oscilloscope captures, and logic-analyzer traces (`.sal`, waveforms, measurement logs) -> `tests/`; EMC, safety, and compliance reports -> `docs/`.
- Original vendor SDK archives and standalone tools -> `references/sdk/<vendor>/<name-version>/`. Build-active SDKs stay inside their project; externally installed SDKs are indexed by absolute path rather than copied.
- External protocol specs -> `references/`; project-authored architecture, interfaces, and guides -> `docs/`.
- Versioned firmware/product deliveries (`.hex`, `.bin`, `.elf`, `.map`, checksums, release notes, hardware compatibility) -> `releases/<version>/`.
- Classify customer-supplied files by purpose rather than dumping them into a generic customer folder.

## Material revisions

- Group revisions of the same object (distinguishing board/model variants) and document type in one directory; retain original filenames and older revisions.
- Track `Version` and `Status` separately in the index: `current` (adopted baseline), `pending` (received, not yet adopted), or `superseded` (replaced baseline). Record unknown versions as `unconfirmed`.
- Keep all new arrivals `pending` by default unless explicitly adopted by the user or confirmed by an established project baseline. On adoption, mark the previous baseline `superseded` and keep its file (move to a local `archive/` only if consistent with project convention). Never infer adoption from timestamps or silently update code dependencies when a document arrives. When no `current` baseline exists or multiple revisions claim `current`, ask the user only when choosing one affects the current task; otherwise continue unrelated work and note the ambiguity.
- Same-name files are never overwritten, even if byte-identical; report duplicates instead of deleting automatically. On same-name/different-content conflicts, separate into distinct version/source subdirectories when identity is known; otherwise leave the incoming file in place and report the conflict.

## Index & ambiguity

- Keep `README.md` focused on the workspace map, project/target summary, and key materials (manuals, baselines, SDKs, project entries). Move large indexes to `docs/materials-index.md` and link from `README.md`.
- Read enough context to classify ambiguous PDFs or binaries; leave unknown archives and root config/scripts in place.
