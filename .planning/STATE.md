---
foundry_state_version: 1.0
status: Ready to execute
progress:
  [██████░░░░] 57%
  completed_phases: 0
  total_plans: 7
  completed_plans: 4
  percent: 57
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-12-20)

**Core value:** The combined result must beat native DX9 with Profile Inspector 4x MSAA overall: a better-looking 3D scene, untouched UI text, and frame times no worse.
**Current focus:** Phase 01 — Baseline and Stock Build

## Current Position

Phase: 01 (Baseline and Stock Build) — EXECUTING
Plan: 5 of 7 (01-01 to 01-04 complete; 01-05 is gated on the author's answers, smoke result FAIL)
Status: Ready to execute
Last activity: 2026-12-20 — Plan 01-04 complete; protocol written, smoke test FAIL (cap found, first pair mislabelled)

Progress: [██████░░░░] 57%

## Performance Metrics

**Velocity:**

- Total plans completed: 4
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
- [01-03]: BASE-01 gate decision: author said "Pass" (2026-12-20). 4x multisampled 3440x1440 colour and D24S8 depth exist at High and Very High; Off and Medium have none.
- [01-03]: AA level for B and C is High (INI AntiAliasingLevel = 2, 4 samples); the author named no other level. INI mapping per the author: 0 Off, 1 Medium, 2 High, 3 Very High.
- [01-03]: BASE-01 was met on a probe build (v3.2.1 release commit plus an 8-line RenderDoc marker-file switch, manifest `probe-renderdoc-v3.2.1`), not the official DLL, on the author's direction. Departs from D-05, D-06 route order and D-01 toolchain-after-go.
- [01-03]: WSL toolchain is installed (MinGW GCC 13 posix, Meson 1.10.1, Ninja 1.13.2, glslang, hwdata); clone at `~/dxvk-swtor-build` has a local annotated `v3.2.1` tag. Plan 01-06 reuses or resets it knowingly.
- [01-03]: Open: `MinFrameTime = 4.9999999e-003` (200 fps cap) must come off before timed captures; manifest `expect_log.Build` says gcc 13.2.0 but the probe logs 13.0.0 (fix in 01-06); Very High applying is unproven; scene was a burner character, not Fleet.
- [01-04]: Author accepted capped measurement ("Also accept the capped measurement."): the game holds about 178 fps whatever `MinFrameTime` says. D-10 is rewritten in protocol section 4.1; averages at the ceiling are reported as "at ceiling" and A/B/C are compared on P1 and percentiles.
- [01-04]: AA INI mapping corrected by the author: Off 0, Medium 2, High 3, Very High 4 (supersedes the 01-03 line). B and C use High, `AntiAliasingLevel = 3`, 4 samples.
- [01-04]: B and C use the `official-3.2.1` DLL, not the probe build (author: "okay I will use the original one then").
- [01-04]: Smoke result FAIL (`evidence/smoke-test.md`): first pair taken on the wrong DLLs (procedure error, files kept), DXVK P1 106.8 does not match the script's 130.1, layer module listing not run. 01-05 waits for the author's answers; spot-card D-12 deviations and open items are in protocol section 7.4.

### Pending Todos

None yet.

### Blockers/Concerns

- [Phase 1]: BASE-01 gate passed (01-03, author, 2026-12-20), on a probe build; see decisions.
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
Stopped at: Completed 01-03-PLAN.md
Resume file: .planning/phases/01-baseline-and-stock-build/01-04-PLAN.md
