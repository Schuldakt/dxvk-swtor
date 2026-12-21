---
foundry_state_version: 1.0
status: Phase 1 plans closed, awaiting verification
progress:
  [██████████] 100%
  completed_phases: 1
  total_plans: 7
  completed_plans: 7
  percent: 100
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-12-20)

**Core value:** The combined result must beat native DX9 with Profile Inspector 4x MSAA overall: a better-looking 3D scene, untouched UI text, and frame times no worse.
**Current focus:** Phase 02 — Smooth Keys-Off Base (M0)

## Current Position

Phase: 02 (Smooth Keys-Off Base (M0)) — not started; Phase 01 complete with four accepted overrides
Plan: Phase 01 closed 7 of 7 (01-05 and 01-07 as deferred by the author); Phase 02 not planned yet
Status: Phase 01 verified with overrides; branch rebuilt on v3.2.1; next is Phase 02 discuss
Last activity: 2026-12-20 — Phase 01 verification found gaps; the author accepted four overrides (baseline, Fleet comparison, debug-build launch, go decision without numbers) and chose to continue

Progress: [██████████] 100%

## Performance Metrics

**Velocity:**

- Total plans completed: 5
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
- [01-05]: Go with the baseline deferred (author, 2026-12-20): "At this point I want to keep going with our improvements and new implementations. I can always test for these things later." The Phase 0 gate (no feature code before the measured baseline) was set aside by the author. Record: `evidence/go-no-go.md`, `Decision (author): GO WITH CONDITIONS`. No A/B/C numbers exist; the only timed data is the Fleet smoke pair.
- [01-05]: Fork base `move-to-tag` (author): rebase onto 83247ae0 before Phase 2's first code change; `29706d6e` is replaced by a commit carrying only the RenderDoc marker-file switch; a force-push to `origin/swtor` needs separate consent.
- [01-06]: Stock builds at annotated local tag v3.2.1 (83247ae0) with Ubuntu GCC 13 posix MinGW: release e127956b, debugoptimized 6e200fe3 (340 MB, symbols), adopted as self-v3.2.1-release and self-v3.2.1-debugoptimized. No .gitattributes rule. Probe clone ~/dxvk-swtor-build reused, its output moved to ~/dxvk-probe-archive. Open: probe manifest Build line says gcc 13.2.0 (real 13.0.0), no way to correct it; stock `Build:` line unverified until loaded.
- [01-07]: Author deferred all of 01-07 after one identification launch (2026-12-20): "Okay I did the quick launch and I ran the ingest_capture.py. Defer All of 01-07. You have my consent for the rebase onto the tag and the force-push to origin/swtor". Self-built release logs `DXVK: v3.2.1`, `Build: x86_64 gcc 13.0.0`, matching the manifest. BUILD-02 deferred; BUILD-04 partial (debugoptimized never loaded; log cannot tell it from release, only the sha256 can). Startup logs of official and self-built differ only in version, compiler and a shader-cache discard.
- [01-05]: Whole-session recordings are added to Phase 2's stutter diagnosis, alongside short repeatable captures for build-to-build comparison (author's proposal). Stability problems occur on planets with few players and many NPCs (author).

### Pending Todos

- Done 2026-12-20: `swtor` rebuilt on the `v3.2.1` tag (83247ae0) and force-pushed to `origin/swtor` with the author's consent. Source now differs from 3.2.1 by 8 lines in `src/dxvk/dxvk_instance.cpp` (the RenderDoc marker-file switch); the 11 later upstream commits and the whole-file reformat are gone; FORK-PLAN.md stays tracked in its own commit. The old history is kept locally as branch `swtor-pre-rebase` (not pushed); commit hashes quoted in Phase 1 summaries refer to that branch. The WSL build clone must re-fetch before the next build.
- Add whole-session recording to Phase 2 planning (STUT-01).

### Blockers/Concerns

- [Phase 1]: BASE-01 gate passed (01-03, author, 2026-12-20), on a probe build; see decisions.
- [Phase 1]: BASE-05 go call recorded 2026-12-20 with the baseline deferred; the project has no before-number and no noise figure until the baseline is run.
- [Phase 1]: GPU generation is unrecorded. On a 50-series card, descriptor heaps are force-disabled in this tree, and the baseline must record the descriptor path.
- [Phase 1]: Build traps: empty submodules, CRLF `.sh` files, missing `hwdata`, no local version tag.
- [Phase 3]: Tooling unknowns: RenderDoc attach through the launcher, and whether RenderDoc 1.45 handles `VK_EXT_descriptor_heap`.

## Deferred Items

| Category | Item | Status | Deferred At |
| -------- | ---- | ------ | ----------- |
| Baseline | Nine-session A/B/C set (BASE-02, BASE-03, BASE-04); protocol sections 8 and 9 | Deferred by the author; capture before the first feature milestone needs a before-number | 2026-12-20 (01-05) |
| Verification | BUILD-02 Fleet comparison of self-built against official 3.2.1 (needs baseline pooled noise) | Deferred with the baseline | 2026-12-20 (01-05) |
| Verification | BUILD-02 comparison and the first launch of `self-v3.2.1-debugoptimized` (plan 01-07 deferred) | Deferred by the author; BUILD-04 stays partial until the debugoptimized DLL is loaded | 2026-12-20 (01-07) |
| Measurement | Exclusive fullscreen versus borderless comparison | Deferred to STUT-02 (Phase 2) | 2026-12-20 (01-05) |

## Session Continuity

Last session: 2026-12-20
Stopped at: Closed 01-07-PLAN.md as deferred
Resume file: None (Phase 1 verification next)
