# Firmware guidance

Applies together with root `AGENTS.md`; project-local rules take precedence. Agents without hierarchical loading must read both explicitly.

## Hardware & SDK alignment

- Reuse documented MCU, board, SDK, toolchain, probe, and build/flash commands; avoid repeating environment discovery.
- Reuse existing project drivers and HAL patterns first; start new peripheral work from the closest matching official SDK example with real application error handling.
- Verify pin, clock, DMA, interrupt, startup, and low-power changes against the `current` schematic and datasheet/reference manual/errata.

## Embedded code rules

- Use `stdint.h` fixed-width types where bit width matters. Use `volatile` for hardware registers and ISR-shared flags (note: `volatile` does not provide atomicity or memory ordering).
- Keep ISRs short and bounded: no blocking waits, `printf`, or dynamic memory allocation; defer heavy work or logging.
- Avoid dynamic memory allocation unless the project already uses it or the task explicitly requires it.
- Mind stack, RAM, and Flash budgets: avoid large stack allocations, and check `.map`/memory impact for major buffers or dependencies.
- Fix compiler warnings introduced by your changes while preserving the project's existing warning policy.
- When a watchdog is enabled, feed it only on verified critical-task progress, covering worst-case execution, startup, update, and sleep paths.

## Build, flash & validation

- Reuse existing build/flash/log scripts; do not introduce a new build system unnecessarily.
- Use the programmer's built-in verification when flashing (ask before full-chip erase to preserve bootloader, calibration, or NVS/data partitions); report unavailable hardware checks honestly as `NOT_RUN`, and never treat a passing build or flash verify as proof of board functionality.
