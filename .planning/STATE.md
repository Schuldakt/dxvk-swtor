---
foundry_state_version: 1.0
status: planning
progress:
  total_phases: 5
  completed_phases: 0
  total_plans: 14
  completed_plans: 0
  percent: 0
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-12-20)

**Core value:** The combined result must beat native DX9 with Profile Inspector 4x MSAA overall: a better-looking 3D scene, untouched UI text, and frame times no worse.
**Current focus:** Phase 1 - Baseline and Stock Build

## Current Position

Phase: 1 of 5 (Baseline and Stock Build)
Plan: 0 of 2 in current phase
Status: Ready to execute
Last activity: 2026-12-20 - Roadmap created (5 phases, 50/50 requirements mapped)

Progress: [░░░░░░░░░░] 0%

## Performance Metrics

**Velocity:**

- Total plans completed: 0
- Average duration: -
- Total execution time: 0.0 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
| ----- | ----- | ----- | -------- |
| -     | -     | -     | -        |

**Recent Trend:**

- Last 5 plans: -
- Trend: -

_Updated after each plan completion_

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [Roadmap]: Coarse granularity, 5 phases. M1 comes before the classifier. Classifier and M2 share Phase 4. M3 and M4 share Phase 5.
- [Roadmap]: STUT-04, A2C-05 and LOD-01 are conditional. Each is built only if its trigger test fires, otherwise closed as "not needed" with evidence.
- [Roadmap]: `src/dxvk` changes are allowed. The SSAA-01 design note decides where M2's variant code lives. The only limit is the QA-05 rebase target.
- [Roadmap]: The base is DXVK 3.2.1. The build is WSL2 + MinGW-w64 (posix).

### Pending Todos

None yet.

### Blockers/Concerns

- [Phase 1]: BASE-01 is a hard gate. If in-game AA creates no multisampled targets, Phases 3 and 4 must be re-planned before continuing.
- [Phase 1]: BASE-05 go/no-go is an author decision. No fork code until it is recorded.
- [Phase 1]: GPU generation is unrecorded. On a 50-series card, descriptor heaps are force-disabled in this tree, and the baseline must record the descriptor path.
- [Phase 1]: Build traps: empty submodules, CRLF `.sh` files, missing `hwdata`, no local version tag.
- [Phase 3]: Tooling unknowns: RenderDoc attach through the launcher, and whether RenderDoc 1.45 handles `VK_EXT_descriptor_heap`.

## Deferred Items

| Category | Item | Status | Deferred At |
| -------- | ---- | ------ | ----------- |
| _(none)_ |      |        |             |

## Session Continuity

Last session: 2026-12-20T21:11:09.599Z
Stopped at: Phase 1 context gathered
Resume file: .planning/phases/01-baseline-and-stock-build/01-CONTEXT.md
