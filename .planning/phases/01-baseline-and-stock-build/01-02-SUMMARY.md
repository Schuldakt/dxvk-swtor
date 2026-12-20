---
phase: 01-baseline-and-stock-build
plan: 02
subsystem: testing
tags: [python, capframex, measurement, analysis, evidence]

requires:
  - phase: 01-baseline-and-stock-build
    provides: "plan 01-01 manifest.json (dll and conf sha256) and data root layout"
provides:
  - "analyze_captures.py: metrics, report, compare, selftest with CapFrameX-identical avg and P1 (R-8) and pooled noise band"
  - "ingest_capture.py: per-launch session ingest, capture renaming, sidecars, log and INI preservation"
  - "env_record.py: BASE-02 environment record and CapFrameX settings check"
affects: [01-baseline-and-stock-build, BUILD-02, QA-02]

tech-stack:
  added: []
  patterns:
    - "Standalone stdlib-only Python scripts with argparse subcommands and a selftest on temp fixtures"
    - "All-or-nothing ingest: validate everything before moving any file"
    - "Sidecar .meta.json is the only grouping input of report"

key-files:
  created:
    - tools/swtor/analyze_captures.py
    - tools/swtor/ingest_capture.py
    - tools/swtor/env_record.py
  modified: []

key-decisions:
  - "Pooled band uses the plan's conservative step-down t table; guide verdict is a reading aid only (D-15)"
  - "Log staleness is checked only when captures are ingested; premise sessions (no spots) skip it"
  - "env_record redacts USERPROFILE on all output text, not only paths"

requirements-completed: []

duration: 25min
completed: 2026-12-20
status: complete
---

# Phase 1 Plan 02: Measurement Tooling Summary

**Three stdlib-only Python tools turn raw CapFrameX JSON plus each launch's DXVK log and INI into per-run, group, pooled-noise and A/B/C ratio tables, with CapFrameX-identical average fps and R-8 P1.**

## Performance

- **Duration:** about 25 min
- **Completed:** 2026-12-20
- **Tasks:** 3
- **Files modified:** 3 (all new)

## Accomplishments

- `analyze_captures.py`: selftest fixture reproduces avg 198.02 and P1 133.67; pooled SD 0.0200 (df 2) and band 0.0703; t95(11) steps down to 2.228; guide verdicts below / above / inconclusive; 30 s captures excluded as `duration<59.5s`.
- `ingest_capture.py session`: renames the oldest N inbox captures, writes sidecars with sha256 and parsed log fields, preserves log and INI per session, copies the INI (redacted) to the repo evidence folder; refuses on stale log, wrong DLL/conf state, wrong ProcessName or too few files, before moving anything.
- `env_record.py`: record per session (log fields, INI keys, D-10 limiter flag `LIMITER ACTIVE (200 fps cap)` for 4.9999999e-003), machine section (nvidia-smi, implicit layers, GPU preference, persistent env vars, nip hash), and `--check-capframex`.

## Task Commits

1. **Task 1: analyze_captures.py** - `d81ad703` (feat)
2. **Task 2: ingest_capture.py** - `285cc6f1` (feat)
3. **Task 3: env_record.py** - `8756a274` (feat)

## Files Created/Modified

- `tools/swtor/analyze_captures.py` - metrics, report, compare, selftest
- `tools/swtor/ingest_capture.py` - session ingest and evidence preservation
- `tools/swtor/env_record.py` - BASE-02 record and CapFrameX settings check

## Decisions Made

- Followed the plan's formulas and interfaces as written; see key-decisions above for small interpretation choices.

## Deviations from Plan

- The tasks are marked `tdd="true"`, but the selftest and implementation were written together and committed as one `feat` commit per task, so there are no separate RED commits. The selftests pin every behavior listed in the plan and pass.
- `env_record.py` got a small post-run cleanup (a dead loop, and an operator-precedence slip in the VS-error check line) before its commit. No functional change to the plan's behaviors.

## Issues Encountered

- First T95 formatting did not contain the literal `18:2.101` the acceptance criteria look for; reformatted before committing.

## Known Stubs

None.

## Threat Flags

None. The scripts only read local evidence and write to the data root and the repo evidence folder; USERPROFILE is redacted in repo-bound text. `launcher.settings` is never read.

## Verification Evidence

- `python -I tools/swtor/analyze_captures.py selftest`: `SELFTEST PASS`
- `python -I tools/swtor/ingest_capture.py selftest`: `SELFTEST PASS`
- `python -I tools/swtor/env_record.py selftest`: `SELFTEST PASS`
- `python -I tools/swtor/env_record.py --check-capframex`: exit 0, printed `%USERPROFILE%\AppData\Roaming\CapFrameX\Configuration\AppSettings.json` and Capture-related keys (for example `CaptureTime = 20.0`, `CaptureRootDirectory`, `CaptureHotKey = F11`). Note for plan 01-01 and the author: CapFrameX `CaptureTime` is currently 20 s and `IsOverlayActive = True`; the Pattern 3 settings (60 s capture, overlay off) still need to be set before the real runs.

## Next Phase Readiness

- Ready for capture sessions (smoke test, baseline) once the author sets CapFrameX options.
- Requirements BASE-02 and BASE-03 are supported by this tooling but are not satisfied until real sessions and reports exist; none is marked complete here.

## Self-Check: PASSED

---

_Phase: 01-baseline-and-stock-build_
_Completed: 2026-12-20_
