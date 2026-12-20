---
phase: 01-baseline-and-stock-build
plan: 01
subsystem: testing
tags: [python, dll-swap, renderdoc, dxvk-3.2.1, measurement]

requires: []
provides:
  - "swap_dll.py: hash-checked swap of d3d9.dll and dxvk.conf in the SWTOR game folder, with selftest"
  - "Official DXVK 3.2.1 DLL adopted into the builds manifest (byte-identical to the author's d3d9.dll.bak)"
  - "Configs B, C, R and launch-measure.cmd"
  - "docs/swtor-capture-protocol.md sections 1-3 with the author's signed-off fallback order and ToS acknowledgement"
  - "rd_list_targets.py for listing render-target sample counts in RenderDoc"
affects: [01-03, 01-04, BASE-01, BUILD-04]

tech-stack:
  added: []
  patterns:
    - "Stdlib-only Python scripts with a selftest on temp fixtures"
    - "Every swap is checked against a hash manifest; unknown files are never overwritten"

key-files:
  created:
    - tools/swtor/swap_dll.py
    - tools/swtor/conf/B.conf
    - tools/swtor/conf/C.conf
    - tools/swtor/conf/R.conf
    - tools/swtor/launch-measure.cmd
    - tools/swtor/rd_list_targets.py
    - docs/swtor-capture-protocol.md
  modified: []

key-decisions:
  - "D-06 deviation chosen by the author: direct start of swtor.exe is tried as a third RenderDoc route before fallback 1 (debug logging); fallback 1 is not skipped"
  - "Data root stays D:\\dxvk-swtor-data"
  - "Terms-of-service question acknowledged by the author in their own words; DLL swaps into the game folder are unblocked"

requirements-completed: []

coverage:
  - id: D1
    description: "swap_dll.py with hash-verified use/native/conf/adopt/status and a selftest"
    verification:
      - kind: unit
        ref: "python -I tools/swtor/swap_dll.py selftest"
        status: pass
    human_judgment: false
  - id: D2
    description: "Capture protocol section 3 and the author's fallback order and ToS line"
    verification: []
    human_judgment: true
    rationale: "The BASE-01 procedure is only proven by the author's sweep in plan 01-03"

duration: multi-session
completed: 2026-12-20
status: complete
---

# Phase 1 Plan 01: Swap tooling and BASE-01 procedure Summary

**A hash-checked DLL and dxvk.conf swap tool with the official DXVK 3.2.1 DLL adopted, plus a written BASE-01 RenderDoc sweep procedure whose fallback order and ToS line carry the author's own words.**

## Accomplishments

- `tools/swtor/swap_dll.py` swaps `d3d9.dll` and `dxvk.conf` in retailclient only from a hash manifest. It refuses while swtor.exe, swtor_RC2.exe or launcher.exe runs, refuses to replace an unmanaged file, and never touches `*.bak`. Selftest: `20 checks passed`, `SELFTEST PASS` (re-run at plan end).
- Official 3.2.1 DLL adopted: sha256 `4dfa75535232d7197e20d03a04e4929883d0c8090338cd3d6a9d611d9bedb3db`, 7,532,544 bytes, byte-identical to the author's `d3d9.dll.bak`. The tarball sha256 matched the published value (`18798917...405c`).
- Confs B, C, R and `launch-measure.cmd` added.
- `docs/swtor-capture-protocol.md` sections 1-3 give the BASE-01 sweep: two launcher attach routes, per-level file set, the D-08 gate rule, and the workaround mechanics paragraph. `rd_list_targets.py` lists target sample counts.
- Task 3 (checkpoint) recorded: sections 3.1 and 3.2 now hold the author's decisions.

## Task Commits

| Task | Commit | Description |
| ---- | ------ | ----------- |
| 1 RED | 2de102b0 | Failing selftest for the swap tool |
| 1 GREEN | c2b0c079 | Hash-checked swap tool, official DLL adopted, confs, launcher |
| 2 | f7b4a678 | BASE-01 premise procedure and RenderDoc target listing |
| 3 | b36d0716 | Author's fallback order and ToS acknowledgement |

TDD: RED 2de102b0, GREEN c2b0c079, no refactor commit.

## Author decisions at the Task 3 checkpoint (2026-12-20)

1. **Fallback order:** `deviation-direct-launch-early`. Sign-off, verbatim: "I approve trying a direct start of swtor.exe before the debug-log fallback." (The first reply was only the option id; the sign-off came after being asked for it.) Fallback 1 is not skipped. Resulting order: layer route, Capture Child Processes route, direct start of swtor.exe, fallback 1 (debug logging), fallback 2 (conf R), stop and ask the author.
2. **Data root:** "data root ok" so `D:\dxvk-swtor-data` stays.
3. **Terms of service:** ACKNOWLEDGED. Verbatim: "tos acknowledged: the devs are aware of such tools being used. People actively post about them on the forums with no repurcussions".

Additional fact from the author: RenderDoc is now installed. Plan 01-03 can skip the install step. It was not run or configured here.

## Deviations from Plan

**1. [Rule 1/3] `--dry-run use` while the game runs** (previous agent). It now previews with a NOTE instead of refusing; real runs still refuse.

**2. [Rule 2] Selftest strengthened** (previous agent). After a mutation spot-check (15/15 seeded faults caught), `list_running_images()` raises on failure or empty output so unknown process state refuses the swap.

**3. In-discretion choices** (previous agent). Manifest conf `lines` hold settings lines only; confs are stored with LF endings; `adopt` refuses one hash under two names; refusals are logged to `swap-log.txt`; global flags are accepted after the subcommand.

None at Task 3 beyond recording the author's words; the checkpoint was resolved with the author's reply and one follow-up for the sign-off sentence, as the plan requires.

## Verification evidence

- Task 3 verify command: `Chosen option:` line count 1, `ToS acknowledgement (author):` line count 1.
- Section 3.1 holds `d3d9_device.cpp:8895-8904`, `d3d9_common_texture.cpp:59-72`, a numbered list ending "stop and ask the author", and the `api_dump` stop-point sentence; no `PENDING` or placeholder text remains. Only one sign-off line (one deviation chosen); no data-root change, so no re-init needed.
- Task 2 verify re-run: `rd_list_targets.py` parses, section 3 heading count 1, workaround paragraph count 1, `msSamp` count 2.
- Final game-folder state (read-only): `swap_dll.py status` reports `d3d9.dll: absent (native)` and `dxvk.conf: absent`; the retailclient listing shows 18 files with no d3d9.dll, matching the listings taken before the previous agent's work. Nothing was written to the game folder. Note: `status` reported swtor.exe RUNNING at the time (the author was playing); nothing was started or stopped by this run.

## Known limits and stubs

- `rd_list_targets.py` was tested against fake objects only; the RenderDoc API names are unverified until the first real capture (RESEARCH A16).
- `launch-measure.cmd` variable logic was verified with the `start` line replaced; the launcher has never been started by the tooling.
- No stubs that block the plan goal.

## Requirements

No requirement is marked complete here. BASE-01 needs the author's sweep in plan 01-03, and BUILD-04 needs plan 01-07. BASE-02 and BASE-03 need real sessions.

## Next steps

- Plan 01-03 runs the BASE-01 sweep with RenderDoc already installed, following the order in section 3.1.
- From plan 01-02: CapFrameX is set to `CaptureTime = 20.0` with the overlay on. Change it to 60 s with the overlay off before real runs.

## Self-Check: PASSED

Files exist (`tools/swtor/swap_dll.py`, confs, `launch-measure.cmd`, `rd_list_targets.py`, `docs/swtor-capture-protocol.md`); commits 2de102b0, c2b0c079, f7b4a678, b36d0716 are in `git log`.
