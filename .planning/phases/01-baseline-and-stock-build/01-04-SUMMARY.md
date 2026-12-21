---
phase: 01-baseline-and-stock-build
plan: 04
subsystem: testing
tags: [measurement, capframex, protocol, smoke-test]

requires:
  - phase: 01-baseline-and-stock-build
    provides: "capture protocol sections 1 to 3 and swap_dll.py (01-01), ingest_capture.py, analyze_captures.py, env_record.py (01-02), AA level for B and C (01-03)"
provides:
  - "Capture protocol sections 4 to 10: fixed settings, CapFrameX settings, driver profile, spot cards, nine-session Latin square, BASE-04 shot list, smoke test"
  - "Smoke-test record with a FAIL result and a fix list for the author"
  - "Frame cap finding: about 178 fps ceiling under every INI value, capped measurement accepted by the author (D-10 rewritten)"
  - "Corrected AA INI mapping: Off 0, Medium 2, High 3, Very High 4"
  - "Profile Inspector backup swtor.nip (data root) and its limiter, V-Sync and low-latency findings"
affects: [01-05, 01-06, BASE-02, BASE-03, BASE-04]

tech-stack:
  added: []
  patterns:
    - "Measurements compared on P1 and percentiles, not on averages, because the game holds a frame-rate ceiling"

key-files:
  created:
    - .planning/phases/01-baseline-and-stock-build/evidence/smoke-test.md
    - .planning/phases/01-baseline-and-stock-build/evidence/env-smoke.md
    - .planning/phases/01-baseline-and-stock-build/evidence/env-smoke.json
    - .planning/phases/01-baseline-and-stock-build/evidence/client_settings/smoke-a.ini
    - .planning/phases/01-baseline-and-stock-build/evidence/client_settings/smoke-a2.ini
    - .planning/phases/01-baseline-and-stock-build/evidence/client_settings/smoke-b.ini
    - .planning/phases/01-baseline-and-stock-build/evidence/client_settings/smoke-b2.ini
  modified:
    - docs/swtor-capture-protocol.md
    - .planning/phases/01-baseline-and-stock-build/evidence/base01-msaa-premise.md

key-decisions:
  - "Capped measurement accepted by the author (\"Also accept the capped measurement.\"); averages at the ceiling are reported as at ceiling and A/B/C compared on P1 and percentiles"
  - "AA INI mapping corrected by the author to Off 0, Medium 2, High 3, Very High 4; B and C stay at High, now AntiAliasingLevel = 3"
  - "B and C use the official-3.2.1 DLL, not the probe build (author: \"okay I will use the original one then\")"

requirements-completed: []

coverage:
  - id: D1
    description: "Protocol sections 4 to 10 with nine session rows and nine ingest commands"
    verification:
      - kind: other
        ref: "grep of the seven headings, nine 'ingest_capture.py session --id s0' lines, no 'TO FILL' markers"
        status: pass
    human_judgment: false
  - id: D2
    description: "Smoke test: measurement chain proven on native and DXVK"
    verification:
      - kind: other
        ref: "evidence/smoke-test.md, final line 'Smoke result: FAIL'"
        status: fail
    human_judgment: true
    rationale: "Checks 2, 3 and 4 are not met; the author decides what to waive"
  - id: D3
    description: "Spot cards filled from the author's words"
    verification: []
    human_judgment: true
    rationale: "D-12 deviations are listed for the author to confirm, not waived"

duration: multi-session
completed: 2026-12-20
status: complete
---

# Phase 1 Plan 04: Capture protocol and smoke test Summary

**The capture protocol is complete through section 10 and the smoke test ran, but it ended FAIL: it caught a swapped-DLL procedure error in the first pair, showed that the game holds about 178 fps whatever the INI says, and left the layer check and the P1 agreement unproven. The nine baseline sessions are gated on the author's answers below.**

## Accomplishments

- Protocol sections 4 to 10 written: fixed settings with the AA label from the premise file, CapFrameX settings, driver profile, three spot cards, the nine-session Latin square (A B C, B C A, C A B) with one `ingest_capture.py session` command each, the BASE-04 shot list, and the smoke-test checklist.
- Smoke test run by the author (two pairs of launches), checked against the files. See `evidence/smoke-test.md`.
- The smoke test caught a procedure error: the first pair was taken on the wrong DLLs (the capture named A on the probe DLL, the one named B on native), so the author's first-report numbers sit on the wrong labels. The files were kept as they are.
- The second pair is the valid smoke result: native A (average 177.06, P1 126.67, 10624 frames) and official 3.2.1 B (average 176.72, P1 146.95, 10604 frames, `Binding model: Descriptor heap`, `Build: x86_64 gcc 16.2.0`). One run each, so no A versus B conclusion.
- Frame cap found: median frame time 5.61 to 5.64 ms (about 178 fps) in all four captures under both `MinFrameTime = 0` and `4.9999999e-003`, native and DXVK alike. Protocol section 4.1 rewrites D-10 for capped measurement, quoting the author's acceptance.
- INI mapping corrected everywhere it was written (protocol section 4, premise file), with the earlier statement kept as superseded.
- Profile Inspector backup `swtor.nip` (5584 bytes) searched: no frame-rate limiter in it; `FRL Low Latency` 0; Vertical Sync raw 138504007 (read as Force off, unchecked); `Maximum pre-rendered frames` 1.
- Environment record `env-smoke.md` / `.json` and four INI copies committed.

## Task Commits

| Task | Commit | Description |
| ---- | ------ | ----------- |
| 1 | 7563cb88 | Capture protocol sections 4 to 10 |
| 2 (author, outside the repo) | n/a | Smoke sessions and captures under `D:\dxvk-swtor-data\evidence\phase01\`, `nip\swtor.nip` |
| (deviation fix, plan 01-02's script) | 6922889a | `ingest_capture.py` stale-log rule was backwards; now judged against the installed DLL's mtime, plus a stale-capture check |
| 3 | d4119b05 | Smoke-test record, environment record, INI copies, spot cards, D-10 section, AA mapping correction |

## Deviations from Plan

1. **The smoke test did not pass.** `Smoke result: FAIL`. Check 2 (P1 of the DXVK-label capture reads 130.1 by script against the author's 106.8, and nothing was reported for the second pair), check 3 (`MinFrameTime` is 0.005, not 0, in the valid pair) and check 4 (only the `tasklist` line was reported; the module listing was not run) are not met. Per the plan, plan 01-05 does not start on FAIL.
2. **D-10 ("uncapped") is not achievable.** The author accepted capped measurement. The protocol now says so (section 4.1); this departs from D-10 and the author is on record for it.
3. **First smoke pair mislabelled** (procedure error caught by the test). Not a script bug; the swap log shows what ran.
4. **`ingest_capture.py` stale-log rule fixed** (commit 6922889a, orchestrator): DXVK logs only at startup, so the old rule was backwards. A deviation fix to plan 01-02's script.
5. **AA mapping corrected** after the fact (High 2 became 3). The label, the sample count and the gate decision are unchanged. `01-03-SUMMARY.md` still says 2 in its frontmatter and body; the corrected value lives in the premise file and the protocol.
6. **Spot cards deviate from D-12, for the author to confirm (not waived):** no camera heading and no reference screenshot for any spot; the foliage spot is the museum inside the Ziost Shadow ship on Fleet (indoors), where the roadmap's success criterion names an open-world foliage area; the dummy is on the Ziost Shadow bridge deck and its type was not stated; the reflective floor is the Fleet spot itself ("Same as Fleet"); the dummy rotation is the author's key sequence exactly as given, with no cadence; the Fleet crowd size was not reported (the smoke notes say "~N"). Fields the author gave no value for read "not provided (author, 2026-12-20)", so section 7 has no `TO FILL` markers.

## Author's statements, verbatim (2026-12-20)

- "Native - Average: 168.7; P1: 108.2 - DXVK - Average: 176.7; P1: 106.8 - Both layer-checks returned: INFO: No tasks are running which match the specified criteria"
- On the DLL for B after first using the probe build: "okay I will use the original one then"
- "The engine has a built-in cap of 200 and you cannot uncap it." and "Also accept the capped measurement."
- "Okay I was mistaken with my numbers for the ini file. Off = 0, Medium = 2, High = 3, Very High = 4."
- Settings: "G-Sync ON - Maximum Performance"
- Spots: "Fleet: 4751,4699 - No camera heading available. Training Dummy: Fleet - Ziost Shadow; Bridge Deck; Location: 1302,-4251; Rotation: 0, Shift + 1, 2, 4, 3, 5, 6, 6, 7, 6, Shift + 2, 2, 6, 6, 3. Foliage: Fleet - Ziost Shadow; Museum; Location: 1829,-3816. Reflective Floor: Same as Fleet."

## What the author must confirm before the nine baseline sessions

1. The CapFrameX average, P1 and 1% low rows for the second-pair captures (`A_fleet_r02`, `B_fleet_r02`), and which row was read as "P1" in the first report (DXVK P1 106.8 matches the mean of the slowest 1% of frames, not P1).
2. One DXVK launch with both layer checks run, the PowerShell module listing run separately and its table pasted. The `tasklist` line alone does not prove the OBS, graphics-hook and renderdoc modules are absent, and it prints the same line when no `swtor.exe` matches.
3. That the frame cap (about 178 fps, INI `4.9999999e-003`) is the normal state and that comparisons run on P1 and percentiles.
4. The spot-card deviations from D-12 above, and the open items in protocol section 7.4 (heading, zoom, route, which Fleet, crowd, dummy type and rotation cadence, the meaning of the leading `0`, museum versus an open-world foliage area).
5. What "Maximum Performance" refers to (Windows power plan or NVIDIA power management mode).

## Known limits and stubs

No stubs. Open: whether `launch-measure.cmd`'s variables reach the game is still unverified; whether the engine or G-Sync with a driver-side limit sets the ceiling is unknown. The Vertical Sync decoding of the `.nip` value was not checked against Profile Inspector.

## Requirements

None marked complete. BASE-02, BASE-03 and BASE-04 need the nine baseline sessions.

## Next steps

Author answers the list above and, if the author does not waive it, re-runs a short smoke launch (layer checks plus the CapFrameX values). Then plan 01-05 (the nine baseline sessions).

## Self-Check: PASSED

Files exist: `docs/swtor-capture-protocol.md`, `evidence/smoke-test.md`, `evidence/env-smoke.md`, `evidence/env-smoke.json`, four `client_settings/smoke-*.ini`, `D:\dxvk-swtor-data\evidence\phase01\nip\swtor.nip`. Commits 7563cb88, 6922889a and d4119b05 are in `git log`. `grep -c 'TO FILL' docs/swtor-capture-protocol.md` prints 0; smoke-test.md ends `Smoke result: FAIL`.
