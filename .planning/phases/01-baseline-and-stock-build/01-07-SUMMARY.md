---
phase: 01-baseline-and-stock-build
plan: 07
subsystem: verification
tags: [verification, dll-swap, deferred]

requires:
  - phase: 01-baseline-and-stock-build
    provides: "self-built release and debugoptimized DLLs and manifest entries (01-06), protocol section 11"
provides:
  - "evidence/build-verification.md: log identification of official, probe and self-built release DLLs, startup-log comparison, deferral record"
  - "evidence/client_settings/v07.ini"
affects: [BUILD-02, BUILD-04, 02-01]

tech-stack:
  added: []
  patterns: []

key-files:
  created:
    - .planning/phases/01-baseline-and-stock-build/evidence/build-verification.md
    - .planning/phases/01-baseline-and-stock-build/evidence/client_settings/v07.ini

key-decisions:
  - "Plan 01-07 closed as deferred by the author, apart from one identification launch of the self-built release DLL"
  - "Author consents to the rebase of swtor onto v3.2.1 and the force-push to origin/swtor; recorded for Phase 2 preparation, not done here"

requirements-completed: []

coverage:
  - id: D1
    description: "Self-built release DLL identified by its log lines and recorded sha256"
    verification:
      - kind: other
        ref: "session 20261220_v07_B: DXVK: v3.2.1, Build: x86_64 gcc 13.0.0, sha256 e127956b..., matches manifest expect_log"
        status: pass
    human_judgment: false
  - id: D2
    description: "BUILD-02 Fleet comparison against baseline noise"
    verification: []
    human_judgment: true
    rationale: "Not run. Deferred by the author on 2026-12-20; no results-build02 or env-build02 file exists"
  - id: D3
    description: "Debugoptimized DLL launch"
    verification: []
    human_judgment: true
    rationale: "Not run. Deferred by the author; the DLL has never been loaded"

duration: one short session
completed: 2026-12-20
status: deferred
---

# Phase 1 Plan 07: Swap and log identification, Fleet verification (deferred) Summary

**Plan 01-07 was closed as deferred by the author after one launch: the self-built release DLL loads and logs `DXVK: v3.2.1` / `Build: x86_64 gcc 13.0.0`, matching the manifest, and its startup log differs from the official one only in version, compiler and the shader-cache line; the Fleet comparison and the debugoptimized launch were not done.**

## What happened

- The orchestrator offered one identification launch or deferring the whole plan. The author did the launch (session `v07`, set `ident`, conf B, no captures) and ran `ingest_capture.py`, then said "Defer All of 01-07."
- Evidence was checked read-only. Session `v07` records `self-v3.2.1-release`, sha256 e127956ba53e..., and its log has `DXVK: v3.2.1`, `Build: x86_64 gcc 13.0.0`, `Binding model: Descriptor heap`. Earlier sessions identify the official DLL (`3.2.1`, gcc 16.2.0) and the probe (`v3.2.1-1-g5f44cb22`, gcc 13.0.0).
- A normalised diff of the official (`smoke-b2`) and self-built (`v07`) startup logs gave: version and compiler lines, the shader-cache line (DXVK discarded the old cache because the version string changed from `3.2.1` to `v3.2.1`), and a shorter tail in v07. Binding model, extensions, effective configuration and device lines match. Details in `evidence/build-verification.md`.
- This also settles the 01-06 open item that the stock `Build:` line was unverified: the loaded self-built release prints `gcc 13.0.0`, as the manifest expects.

## Acceptance criteria not met

Plan Task 1 (Fleet pairs and identification launches):
- Three `B` and three `Bs` captures of set `build02`: not met. None taken (deferred by the author).
- Session folders v01 to v07: not met. Only v07 exists.

Plan Task 2 (identification, comparison, analysis):
- `results-build02.{md,csv,json}` and `env-build02.{md,json}`: not produced. The comparison needs the baseline's pooled noise, which does not exist (baseline deferred in 01-05).
- Seven identification rows: not met. Four sessions are tabulated (official, probe twice, self-built release) plus one never-launched row for debugoptimized.
- Fleet comparison with ratio, band and verdict for average fps and P1: not met; section states it was not run.
- `BUILD-02 decision (author): PENDING` line: replaced by `DEFERRED`, which is truthful but not the plan's literal string.

Plan Task 3 (author confirms the BUILD-02 reading):
- `BUILD-02 decision (author): ACCEPT|INVESTIGATE`: not met. The author deferred; no accept or investigate decision was made.

Plan truths not shown: the debugoptimized launch; BUILD-02 (self-built matches B within noise); the Fleet-based half of the success criteria.

## Requirements

- BUILD-02: not met, deferred 2026-12-20.
- BUILD-04: partial. Wording: "swap between the official 3.2.1 DLL and any fork build in the game directory and confirm which one is loaded from the log." Shown for official, probe and self-built release, each identified by its log lines and recorded hash. Missing: the debugoptimized build has never been loaded, and the log cannot tell it from release (only the sha256 can). Left unchecked.

## Deviations from Plan

None in execution. The whole plan except the identification launch was deferred at the author's direction; this is a scope decision, not a Rule 1 to 4 deviation.

## Open items

- BUILD-02 Fleet comparison (needs baseline pooled noise) and the debugoptimized launch.
- Probe manifest entry `Build: gcc 13.2.0` is still wrong (real 13.0.0).
- The rebase of `swtor` onto `v3.2.1` (83247ae0) and the force-push to `origin/swtor`: the author consented ("You have my consent for the rebase onto the tag and the force-push to origin/swtor"); not done in this plan; recorded in STATE.md Pending Todos.
- First launch after switching DLLs rebuilds the shader cache (version string differs); allow for it when timing.

## Known Stubs

None.

## Threat Flags

None. No file was written into the game folder, no DLL was swapped, and the game was not started or stopped by this run.

## Self-Check: PASSED

`evidence/build-verification.md` and `evidence/client_settings/v07.ini` exist. Session `v07` values were re-read from `session.json` and the log. No push or branch change.
