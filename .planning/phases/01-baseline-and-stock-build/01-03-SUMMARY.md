---
phase: 01-baseline-and-stock-build
plan: 03
subsystem: testing
tags: [renderdoc, msaa, gate, measurement, dxvk-3.2.1]

requires:
  - phase: 01-baseline-and-stock-build
    provides: "swap_dll.py, rd_list_targets.py, capture protocol section 3 (plan 01-01)"
provides:
  - "BASE-01 premise table: 4x multisampled 3440x1440 B8G8R8A8_UNORM colour and D24S8 depth at High and Very High, single-sample at Off and Medium"
  - "D-08 verdict pass and the author's gate decision PASS (2026-12-20)"
  - "AA level for B and C: High (INI AntiAliasingLevel = 3, samples = 4). Corrected 2026-12-20; superseded: AntiAliasingLevel = 2. Mapping: Off 0, Medium 2, High 3, Very High 4."
  - "Environment record env-base01.md/.json (RTX 4080, driver 621.47, Descriptor buffer binding model)"
  - "tools/swtor/build_probe.sh and a probe DLL adopted as probe-renderdoc-v3.2.1"
affects: [01-04, 01-05, 01-06, BASE-01]

tech-stack:
  added: []
  patterns:
    - "RenderDoc Vulkan layer switched on by a marker file the probe DLL checks (D:\\dxvk-logs\\renderdoc.on)"

key-files:
  created:
    - .planning/phases/01-baseline-and-stock-build/evidence/base01-msaa-premise.md
    - .planning/phases/01-baseline-and-stock-build/evidence/env-base01.md
    - .planning/phases/01-baseline-and-stock-build/evidence/env-base01.json
    - .planning/phases/01-baseline-and-stock-build/evidence/client_settings/base01-aa-all.ini
    - tools/swtor/build_probe.sh
  modified: []

key-decisions:
  - "Author gate decision: Pass (option pass). The MSAA premise holds."
  - "Configurations B and C use High (INI AntiAliasingLevel = 3, 4 samples); the author named no other level. Corrected 2026-12-20; superseded: AntiAliasingLevel = 2."
  - "BASE-01 was met on a probe build, not the official 3.2.1 DLL, on the author's direction."

requirements-completed: [BASE-01]

coverage:
  - id: D1
    description: "AA level table with control check and D-08 verdict from saved listings and screenshots"
    verification:
      - kind: other
        ref: "grep of premise file: AA level table, Verdict (D-08), AA level for B and C: line, Binding model in env-base01.md"
        status: pass
    human_judgment: false
  - id: D2
    description: "Author's gate decision recorded in their word"
    verification: []
    human_judgment: true
    rationale: "D-04: the author decides; recorded verbatim as Pass"

duration: multi-session
completed: 2026-12-20
status: complete
---

# Phase 1 Plan 03: BASE-01 MSAA premise check Summary

**At High and Very High the stock-rendering DXVK 3.2.1 code gets a 4x multisampled 3440x1440 B8G8R8A8_UNORM colour image and a 4x D24S8 depth image; Off and Medium have none. The author passed the gate and chose High (INI 2, 4 samples) for configurations B and C. The evidence comes from a probe build, not the official DLL.**

## Accomplishments

- One RenderDoc capture per AA level (Off, Medium, High, Very High) with a target listing each, plus eight Texture Viewer screenshots, all under `D:\dxvk-swtor-data\evidence\phase01\` (outside the repo).
- Premise table: Off and Medium have no target above 1 sample (control check passes). High and Very High show `Image (3)` B8G8R8A8_UNORM and `Image (4)` D24S8, both 3440x1440 samples=4. The status bars of all eight screenshots were read: High (orchestrator) and Very High show `MS 4x` for both; Off and Medium depth show the listing's depth ids.
- D-08 verdict: **pass** (the author's decision is the gate; see below).
- `AA level for B and C: High (INI AntiAliasingLevel = 3, samples = 4)`. Corrected 2026-12-20: the author's mapping is Off 0, Medium 2, High 3, Very High 4. Superseded (kept visible): "`AA level for B and C: High (INI AntiAliasingLevel = 2, samples = 4)`. INI values 0, 1, 2, 3 for Off, Medium, High, Very High come from the author's statement; only Off is backed by a saved INI copy." The sample counts are unaffected.
- Environment record `env-base01.md` / `.json` and the INI copy `client_settings/base01-aa-all.ini` committed.

## Task Commits

| Task | Commit | Description |
| ---- | ------ | ----------- |
| 1 (author, outside the repo) | n/a | AA sweep on a burner account, listings and `.rdc` under the data root |
| (deviation) | 29706d6e | Author's `dxvk_instance.cpp` edit, also committed FORK-PLAN.md and reformatted the whole file |
| (deviation) | e320f1e5 | `tools/swtor/build_probe.sh`, so RenderDoc can load past the launcher |
| 2 | 595958fd | Premise table, verdict, environment record |
| 3 | 0d70c16d | Gate decision and B/C level recorded; INI mapping and screenshots folded in |

## Author gate decision (2026-12-20)

Verbatim: "Pass". Option `pass`. The author named no other AA level, so B and C use High. The file line is `Gate decision (author): PASS`. Plan 01-04 reads the `AA level for B and C:` line.

## Deviations from Plan

The method changed at the author's direction. Each quote is verbatim, 2026-12-20.

1. **Launcher routes failed.** Author: "launch-measure.cmd is not getting renderdoc to attach or load with the game."
2. **Author edited the DXVK source.** They edited `src/dxvk/dxvk_instance.cpp` and asked: "can your recompile the dll?" Their commit 29706d6e also committed FORK-PLAN.md and reformatted the whole file.
3. **Author ran the WSL `sudo apt install` step** for the toolchain.
4. **Orchestrator built the probe** from the 3.2.1 release commit 83247ae0 with only an 8-line marker-file switch (`tools/swtor/build_probe.sh`). Log version `v3.2.1-1-g5f44cb22`, sha256 `d6ad73fd8a5e62b128e9efc243075e6b84b41106b239905325c02bea6667fb8d`, manifest name `probe-renderdoc-v3.2.1`.
5. **Attach worked.** Author: "Okay that actually got renderdoc to attach properly."
6. **Sweep on a burner account away from the Fleet, with AA switched live** in one session, one capture per level, no restarts.

These depart from locked decisions: D-05 (the official 3.2.1 DLL under test), D-06's route order (no protocol route and no section 3.1 fallback was used), and D-01 (toolchain work after a go: the toolchain was installed and a DLL built before the gate). The author directed each step. No source change touched rendering code, by the author's and the build script's claim; that was not re-checked.

Other plan deviations, all recorded in the premise file under `## Deviations from the plan`:

- Premise scene was the burner character's location, not the Fleet main ring; no coordinates or heading (RESEARCH Open Question 9 stays open).
- One session folder `sessions/20261220_base01-aa-all_B` and one INI copy, not one per level; file names `aa-<label>.txt`, not `aa-<label>_textures.txt`.
- Screenshots live in `screenshots\`, hyphen-named, not in `base01\`. At Off and Medium the colour screenshot shows `Image (72157)` / `Image (50731)`, not the `72152` / `50726` named in the table; sample count is 1 either way.
- Very High's listing is byte-identical to High's, so it is unproven that Very High applied.
- Menu label order is inferred from file names plus the author's INI mapping.

## Carried forward

- **Toolchain already installed:** MinGW GCC 13 posix, Meson 1.10.1, Ninja 1.13.2, glslang, hwdata, in WSL. A clone exists at `~/dxvk-swtor-build` with a local annotated `v3.2.1` tag. Plan 01-06 should reuse it or reset it knowingly.
- **Manifest mismatch:** `expect_log.Build` says `gcc 13.2.0`; the probe logs `gcc 13.0.0`. The fix belongs to plan 01-06.
- **Frame limiter:** `MinFrameTime = 4.9999999e-003` (200 fps cap) must come off before timed captures (D-10).
- **CapFrameX** still needs 60 s captures with the overlay off (currently 20 s with the overlay on).
- Four `Invalid VS float constant index 305` errors in the session log.
- Machine state after the sweep: game folder holds `official-3.2.1`, the marker file is `D:\dxvk-logs\renderdoc.off`, game and launcher not running. The four `.rdc` files are in `base01\`.

## Known limits and stubs

No stubs. The `.rdc` captures were never reopened in this plan; the numbers come from the listings and screenshots.

## Requirements

BASE-01 is complete, met on the probe build (see Deviations). No other requirement is marked.

## Next steps

Plan 01-04 (capture protocol, settings table with High for B and C, spot cards, smoke test).

## Self-Check: PASSED

Files exist (premise file, env-base01.md/.json, client_settings/base01-aa-all.ini, tools/swtor/build_probe.sh); commits 29706d6e, e320f1e5, 595958fd, 0d70c16d are in `git log`.
