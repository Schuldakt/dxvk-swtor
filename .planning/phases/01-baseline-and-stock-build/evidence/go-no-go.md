# Go/no-go record (BASE-05), plan 01-05

Date: 2026-12-20. The baseline set was deferred by the author; this record holds the author's decision, what was and was not measured, and the conditions carried forward. It follows the structure plan 01-05 Task 2 asks for, adapted so that nothing is stated that was not measured. No section below quotes a number from `results-baseline.*`, because that file was not produced.

## Decision (author)

Decision (author): GO WITH CONDITIONS

The author's words say GO with the baseline deferred (the orchestrator relayed this as "GO with the baseline deferred, by the author's direction"). The token `GO WITH CONDITIONS` is the plan's token for "proceed while recording conditions"; the conditions are in the last section.

## Reason (author)

Reason (author): "At this point I want to keep going with our improvements and new implementations. I can always test for these things later. Also instead of just running these things where I am standing still I can have it record a whole gaming session so we have a wide variety of data to work with instead of snippets"

Before this, the author answered the two checkpoint questions: "CapFrameX still records with its overlay layer disabled. and I accept the smoke test" (recorded in commit 8e71e739).

## What was deferred, and what is left unmeasured

The nine baseline sessions (s01 to s09: configurations A, B and C at fleet, dummy and foliage, three interleaved rounds) were not run. The author chose not to run them now. Consequences, stated plainly:

- No A, B or C capture set exists at the three spots. The only spot ever captured is Fleet.
- No configuration C (B plus `d3d9.forceSampleRateShading`) capture exists at all.
- No run-to-run noise figure exists. One run per configuration cannot give one, so there is no band to judge any later difference against.
- No BASE-04 evidence exists: no configuration C stills of UI text, the reflective floor or foliage, no strafing clips, no A Fleet still for the missing-geometry check (RESEARCH Pitfall 14).
- No `env-baseline` record exists. The smoke environment record (`env-smoke.md`) is the only environment record.
- FORK-PLAN's guide ("B's 1% lows more than about 10% worse than A's", kept by D-15 as a guide, not a rule) cannot be evaluated: there are no per-spot means, no band, and no verdict. None is stated here.
- The FORK-PLAN decision rows (stutter diagnosis if B is worse, continue if B is as smooth or smoother, M2 shrinks if C is already clean) cannot be assigned to a row from numbers. The go call rests on the author's reason above, not on a measured row.
- The go/no-go was meant to stop wasted work if official DXVK were clearly worse than native. That check has not happened. Later milestones need a before-number taken the same way as the after-number; it does not exist yet.

The Phase 0 gate in PROJECT.md and CLAUDE.md ("no feature code until the baseline is measured and the author makes the go/no-go call") was set aside by the author: the go call was made without the measured baseline. The gate's wording is left as it is; the departure is recorded here and in the SUMMARY.

## Numbers that exist (smoke pair only)

These are not a baseline. They are the second smoke pair (`A_fleet_r02`, `B_fleet_r02`), read from `evidence/smoke-test.md`, one capture each, Fleet only.

| Capture | Configuration | Frames | Duration | Average fps | P1 fps |
| ------- | ------------- | ------ | -------- | ----------- | ------ |
| A_fleet_r02 | native D3D9, INI AA Off (0) | 10624 | 60.00 s | 177.06 | 126.67 |
| B_fleet_r02 | official 3.2.1, in-game AA High (INI 3), `Binding model: Descriptor heap` | 10604 | 60.00 s | 176.72 | 146.95 |

Caveats that apply to this pair:

- One run each. Run-to-run noise is unknown, so no A versus B conclusion may be drawn.
- Both captures sit at the engine's ceiling of about 178 fps (median frame time 5.61 to 5.64 ms). The averages are "at ceiling", and the average does not separate the two. P1 and the frame-time percentiles are the usable measures (protocol section 4.1).
- The B capture was taken before the Vulkan layer fix: the OBS hook (`graphics-hook64.dll`) and the CapFrameX overlay layer (`cfx_osd_vklayer.dll`) were loaded in that launch. It is not a layers-off result. Native A never loads them.
- The B capture started about two minutes after the launch, on a cleared shader cache (`Cache: 1920 shaders`).
- No configuration C capture, so the C/A and C/B comparisons do not exist.
- The first smoke pair is unusable as labelled (swapped DLLs) and is not used here.
- The CapFrameX P1 row equals the script's P1 on both captures. CapFrameX's DXVK average (176.1) differs from the script's (176.72); unexplained and not used.

Observation only, not a result: in this single pair the two averages differ by 0.34 fps and the B P1 is higher than the A P1 (146.95 against 126.67). With one run each, an unknown noise band, a ceiling on both, and the layer and cold-cache caveats on B, this shows nothing about whether B is better, worse or equal.

## Against the D-15 guide

Not evaluated. The P1 ratio B/A, its band and the script's verdict (above guide, below guide, inconclusive) need the baseline set, and it was not run. The 0.90 figure is a guide, not a rule (D-15); it is neither met nor missed here, because it was not measured. The author's go call does not depend on it.

## Premise

From `evidence/base01-msaa-premise.md` (plan 01-03), unchanged by this plan: the BASE-01 gate passed on the author's word ("Pass", 2026-12-20). 4x multisampled 3440x1440 colour and D24S8 depth exist at High and Very High; Off and Medium have none. The INI mapping is Off 0, Medium 2, High 3, Very High 4 (author's correction); B and C use High (`AntiAliasingLevel = 3`, 4 samples). The BASE-01 evidence was taken on a probe build, not the official DLL. The descriptor path logged in the valid official 3.2.1 launch (`smoke-b2`) is `Binding model: Descriptor heap`; no configuration C launch has been logged.

## Visual check

Not done. BASE-04 stills and clips were not taken, so there is no comparison of UI text, foliage edges or the reflective floor in C against B, and no A, B and C Fleet comparison for missing characters or objects. The four `Invalid VS float constant index 305` errors in the smoke logs are the only related fact on disk (same count as the premise run).

## Measurement caveats

- Present modes: the script's dominant present mode is 5 in all four smoke captures, native and DXVK alike (Pitfall 11).
- Layer state: layers are now disabled at the registry and verified by the author from an elevated shell (protocol section 2.1). The only DXVK smoke capture predates the fix. The author states CapFrameX still records with its overlay layer disabled; no capture has been taken since to show it on disk.
- Capped measurement accepted by the author (protocol section 4.1); the game holds about 178 fps whatever `MinFrameTime` says. D-10 ("uncapped") is not achievable as written.
- No excluded runs, per-round drift or crowd sizes exist, because no baseline runs exist.
- The spot cards rest on coordinates alone; the author declined camera heading, zoom, reference screenshots, Fleet crowd size, dummy type and rotation cadence (protocol section 7.5). The foliage spot was moved to Taris (-1602,-125).

Skipped FORK-PLAN Phase 0 step: the exclusive-fullscreen versus borderless comparison (keep the smoother) was not run. The only measured mode is borderless ("Windowed or Borderless" in the CapFrameX record), on the two smoke captures only, and there was no baseline to compare modes within, so the choice is unmeasured; the comparison is deferred to STUT-02 in Phase 2.

## FORK-PLAN decision rows

No row can be assigned. The rows read: B's 1% lows worse than A's by more than about 10% means run the stutter diagnosis after the build (Phase 2) and stop only if the stutter is the game's own or cannot be fixed in DXVK; B as smooth or smoother means continue; C already sharp and flicker-free means M2 shrinks to tuning and alpha-to-coverage becomes the main feature. None of this is measured. Phase 2's stutter diagnosis (below) is the first place a comparison can be made.

## Agent reading

The baseline was not run, so there is no reading of A, B or C numbers. The single smoke pair shows B's P1 above A's with both at the frame cap, but one run each and a layers-on B capture make it unusable as evidence. Whether official 3.2.1 is as smooth as native at Fleet, the spots, or in C is unknown. The go call rests on the author's reason, not on a measurement. This record makes no recommendation to go or stop.

## Branch base (author)

Facts: `swtor` sits on upstream `104cf5c7`, 11 upstream commits after the 3.2.1 release commit `83247ae0` (14 files under `src/`: memory and residency, HUD composition, a pipeline-handle fix, one profile entry). Options were `keep-base` and `move-to-tag` (rebase onto `83247ae0`).

Base choice (author): move-to-tag

The author's word was "move-to-tag". Entailed, with nothing performed in this plan:

- The fork is rebased onto the 3.2.1 release commit `83247ae0` before Phase 2's first code change.
- The author's commit `29706d6e` (a whole-file reformat of `src/dxvk/dxvk_instance.cpp`, the RenderDoc marker-file switch, and the previously untracked `FORK-PLAN.md`) is to be replaced during that rebase by a commit carrying only the switch. FORK-PLAN.md's tracked status is for the author to confirm then.
- Any force-push to `origin/swtor` needs the author's separate consent.

## Date

2026-12-20

## Conditions carried forward

1. The nine-session baseline (BASE-02, BASE-03, BASE-04) is deferred, to be captured before the first feature milestone needs a before-number. The procedure stays as written in protocol sections 8 and 9.
2. Plan 01-07's Fleet comparison of the self-built DLL against official 3.2.1 (BUILD-02's noise test) is deferred with the baseline, because it judges against the baseline's pooled noise. Plan 01-07 keeps only log identification of the three DLLs.
3. Whole-session recordings are added to Phase 2's stutter diagnosis, alongside (not instead of) short repeatable captures for build-to-build comparison.
4. The author's observation, for the stutter work: "Most of the stability issues I run into occur when I am out on planets where there aren't many people but a number of NPCs." The Fleet and dummy spots do not reproduce that case.
5. The rebase onto `83247ae0` happens before Phase 2 code; `origin/swtor` force-push needs separate consent.
6. The exclusive-fullscreen versus borderless comparison is deferred to STUT-02.

## Files named in plan 01-05 `files_modified` that were not produced

| File | Status | Reason |
| ---- | ------ | ------ |
| `evidence/results-baseline.md`, `.csv`, `.json` | not produced | no baseline captures exist to analyse |
| `evidence/env-baseline.md`, `.json` | not produced | no baseline sessions were run |
| `evidence/base04-visual.md` | not produced | no stills or clips exist |
| `evidence/client_settings/s01.ini` to `s09.ini` | not produced | written by ingest, which was not run for baseline sessions |
