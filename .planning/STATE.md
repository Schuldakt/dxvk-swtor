---
foundry_state_version: 1.0
status: Ready to execute
progress:
  [███░░░░░░░] 29%
  completed_phases: 0
  total_plans: 7
  completed_plans: 2
  percent: 29
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-12-20)

**Core value:** The combined result must beat native DX9 with Profile Inspector 4x MSAA overall: a better-looking 3D scene, untouched UI text, and frame times no worse.
**Current focus:** Phase 01 — Baseline and Stock Build

## Current Position

Phase: 01 (Baseline and Stock Build) — EXECUTING
Plan: 3 of 7 (01-01 and 01-02 complete)
Status: Ready to execute
Last activity: 2026-12-20 — Plans 01-01 and 01-02 complete

Progress: [███░░░░░░░] 29%

## Performance Metrics

**Velocity:**

- Total plans completed: 2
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
- [01-01]: Author signed off deviation `deviation-direct-launch-early`: RenderDoc attach order is layer route, Capture Child Processes, direct start of swtor.exe, then debug-log fallback 1, conf R, then stop and ask. Fallback 1 is not skipped.
- [01-01]: Data root stays `D:\dxvk-swtor-data`. ToS question acknowledged by the author in their own words (docs/swtor-capture-protocol.md 3.2); DLL swaps into the game folder are unblocked.
- [01-01]: RenderDoc is installed (author, 2026-12-20); plan 01-03 skips the install step.
- [01-02]: Before real runs, change CapFrameX from `CaptureTime = 20.0` with overlay on to 60 s with overlay off.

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

Last session: 2026-12-20
Stopped at: Completed 01-01-PLAN.md and 01-02-PLAN.md
Resume file: .planning/phases/01-baseline-and-stock-build/01-03-PLAN.md
