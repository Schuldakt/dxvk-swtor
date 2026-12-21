---
phase: 01-baseline-and-stock-build
plan: 05
subsystem: testing
tags: [measurement, baseline, go-no-go, deferred]

requires:
  - phase: 01-baseline-and-stock-build
    provides: "capture protocol and smoke test (01-04), analysis scripts (01-02), BASE-01 gate (01-03)"
provides:
  - "go-no-go.md: the author's decision (GO WITH CONDITIONS, baseline deferred), fork base choice move-to-tag, conditions carried forward"
  - "Protocol note: baseline set deferred, whole-session recording purpose and limits"
affects: [01-06, 01-07, 02-01, BASE-02, BASE-03, BASE-04, BUILD-02]

tech-stack:
  added: []
  patterns: []

key-files:
  created:
    - .planning/phases/01-baseline-and-stock-build/evidence/go-no-go.md
  modified:
    - docs/swtor-capture-protocol.md

key-decisions:
  - "Go with the baseline deferred, by the author's direction (2026-12-20)"
  - "Fork base: move-to-tag, rebase onto 83247ae0 before Phase 2's first code change; the force-push needs separate consent"
  - "Whole-session recordings join Phase 2's stutter diagnosis, alongside short repeatable captures for build comparison"

requirements-completed: [BASE-05]

coverage:
  - id: D1
    description: "Nine baseline sessions, results, environment record, BASE-04 evidence"
    verification: []
    human_judgment: true
    rationale: "Not run. Deferred by the author on 2026-12-20; no results-baseline, env-baseline or base04-visual file exists"
  - id: D2
    description: "Go/no-go decision recorded in the author's words before any toolchain or fork code"
    verification:
      - kind: other
        ref: "grep of go-no-go.md for the Decision, Reason and Base choice lines"
        status: pass
    human_judgment: true

duration: one session
completed: 2026-12-20
status: deferred
---

# Phase 1 Plan 05: Baseline and go/no-go Summary

**Plan 01-05 is closed as deferred by the author: no baseline session was run, the author made the go call without the measured baseline, chose to rebase onto the 3.2.1 tag, and the only timed data in the project is the one valid smoke pair.**

## What happened

After the smoke test the author answered the two checkpoint questions ("CapFrameX still records with its overlay layer disabled. and I accept the smoke test", commit 8e71e739). The author then decided not to run the nine baseline sessions now: "At this point I want to keep going with our improvements and new implementations. I can always test for these things later. Also instead of just running these things where I am standing still I can have it record a whole gaming session so we have a wide variety of data to work with instead of snippets". The orchestrator set out what deferring gives up (the go/no-go was meant to stop wasted work if official DXVK were clearly worse than native; later milestones need a before-number taken the same way) and that whole-session recordings suit characterising stutter but cannot compare two builds. The author's one answer on the fork base was "move-to-tag".

## What exists

- `evidence/go-no-go.md`: `Decision (author): GO WITH CONDITIONS`, the author's reason verbatim, `Base choice (author): move-to-tag`, the deferral and what it leaves unmeasured, the smoke pair as the only numbers with caveats, the `Skipped FORK-PLAN Phase 0 step:` line, conditions carried forward, and a table of the files not produced.
- `docs/swtor-capture-protocol.md`: a dated note under section 8 that the baseline set was deferred and remains the procedure, and a paragraph on whole-session recording (for stutter diagnosis; not for build comparison).

The only timed data: `A_fleet_r02` (native, average 177.06, P1 126.67) and `B_fleet_r02` (official 3.2.1, in-game AA High, average 176.72, P1 146.95), one run each, Fleet only, both at the roughly 178 fps ceiling, B taken before the Vulkan layer fix (OBS hook and CapFrameX overlay loaded) and about two minutes after a launch on a cleared shader cache. No configuration C capture, no noise figure, no BASE-04 stills or clips exist. The FORK-PLAN guide (B's 1% lows more than about 10% worse than A's) cannot be evaluated; the pair is recorded as an observation only.

## Deviations from Plan

1. **The plan's three tasks were not executed as written.** Task 1 (the nine sessions and stills) was not run, so Task 2 (analysis, environment record, BASE-04 index) had no input, and Task 3 (decision) was recorded without those numbers. Plan wording kept: `Decision (author)`, `Reason (author)` and `Base choice (author)` lines match the Task 3 verify patterns.
2. **The Phase 0 gate was set aside by the author.** PROJECT.md and CLAUDE.md say "no feature code until the baseline is measured and the author makes the go/no-go call". The author made the go call without the measured baseline. The gate's wording is unchanged; this is the record of the departure.
3. **Decision token.** The author said GO with the baseline deferred; `GO WITH CONDITIONS` is the plan's token for proceeding with conditions recorded, and the conditions are listed in go-no-go.md.

### Acceptance criteria not met

| Criterion (plan 01-05) | Why not met |
| ---------------------- | ----------- |
| Task 1: nine (config, spot) pairs with three or more baseline runs; stills and clips exist | Sessions not run (deferred) |
| Task 2: results-baseline `.md/.csv/.json` with B/A, C/A, C/B rows, bands and verdicts | Not produced; no captures to analyse |
| Task 2: env-baseline lists every baseline session | Not produced; no sessions |
| Task 2: base04-visual.md with six stills and two clips | Not produced; none exist |
| Task 2: go-no-go `## Numbers` quoted from results-baseline | Replaced by the smoke pair, quoted from smoke-test.md, labelled as not a baseline |
| Task 2/3: `Decision (author): PENDING` lines and the `PENDING` verify greps | Superseded by Task 3's final form; the file was written once with the decision filled |
| must_haves: capture set A/B/C at three spots; analysis by script; env-baseline for BASE-02; base04-visual for D-16; numbers against the D-15 guide and noise band | None produced; the guide and band could not be evaluated |
| Task 2: `^Skipped FORK-PLAN Phase 0 step:` line | Met, in truthful form (the comparison was not run, and no baseline existed to compare modes) |
| Task 3: decision and base choice lines, decision before any `build_dll.sh` commit | Met |
| Task 3 note: Task 2's `grep -c 'Decision (author): PENDING'` | Would fail by design; the decision is filled |

## What plans 01-06 and 01-07 should now do

- **01-06 (stock builds):** run as planned. It starts on the author's go. It does not depend on baseline numbers.
- **01-07:** keep only log identification of the three DLLs (BUILD-04). The Fleet comparison of self-built against official (BUILD-02) judges against `results-baseline.json`'s pooled noise, which does not exist, so it is deferred with the baseline. BUILD-02 stays incomplete. The plan's `depends_on: ["01-05", "01-06"]` and its baseline file references need revising before it is run.
- **Before Phase 2's first code change:** the rebase onto `83247ae0`, with `29706d6e` replaced by a commit carrying only the RenderDoc marker-file switch (FORK-PLAN.md's tracked status for the author to confirm). No rebase was performed here. A force-push to `origin/swtor` needs the author's separate consent.
- **Phase 2 planning:** add whole-session recording to the stutter diagnosis, alongside short repeatable captures for build comparison; carry the author's observation that stability problems occur on planets with few players and many NPCs; the fullscreen versus borderless comparison goes to STUT-02.

## Deferred

Nine-session baseline (BASE-02, BASE-03, BASE-04), to be captured before the first feature milestone needs a before-number; BUILD-02's Fleet noise test.

## Requirements

BASE-05 complete (the decision is written, cites the numbers that exist, and notes the deferral). BASE-02, BASE-03, BASE-04 not complete, deferred 2026-12-20.

## Known stubs

None. No code or measurement was invented; absent files are listed in go-no-go.md.

## Self-Check: PASSED

`go-no-go.md` exists with `Decision (author): GO WITH CONDITIONS`, a `Reason (author):` line, `Base choice (author): move-to-tag` and a `Skipped FORK-PLAN Phase 0 step:` line. No `results-baseline.*`, `env-baseline.*` or `base04-visual.md` was created.
