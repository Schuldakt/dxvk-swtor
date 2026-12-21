# Smoke test record (plan 01-04, Task 3)

Date of the author's smoke run: 2026-12-20. Everything below was read from the files on disk; the author's own statements are quoted and marked. Nothing in the game folder, the launcher or CapFrameX was touched while writing this.

## What was run

Four smoke sessions exist, in two pairs, not one:

| Session folder | Label | What was actually installed (from `builds/swap-log.txt`) | Capture file |
| -------------- | ----- | -------------------------------------------------------- | ------------ |
| `20261220_smoke-a_A` | A | `probe-renderdoc-v3.2.1` (installed 01:45:33Z, removed 02:05:49Z); the capture was taken at 19:03 local, 02:03Z | `A_fleet_r01__...T190333.json` |
| `20261220_smoke-b_B` | B | no DLL at the capture time (native window 02:05:49Z to 02:09:56Z); the capture was taken at 19:08 local, 02:08Z. The session's log is the probe build (`DXVK: v3.2.1-1-g5f44cb22`) from a later launch with no capture | `B_fleet_r01__...T190828.json` |
| `20261220_smoke-a2_A` | A | no DLL (native, removed 02:30:10Z, reinstalled 02:44:54Z); capture 19:43 local, 02:43Z | `A_fleet_r02__...T194336.json` |
| `20261220_smoke-b2_B` | B | `official-3.2.1` (installed 02:44:54Z, sha256 `4dfa7553...b3db`); capture 19:47 local, 02:47Z | `B_fleet_r02__...T194737.json` |

Finding: the first pair is unusable as labelled. The capture named A was taken on the probe DLL and the capture named B on native Direct3D 9, so the labels are swapped between the files and what ran, and both INIs had `AntiAliasingLevel = 0`. The smoke test caught a procedure error (the DLL swap did not match the launch). The files were not relabelled, moved or deleted. The author's first report (native average 168.7 and P1 108.2; DXVK average 176.7 and P1 106.8) belongs to this first pair, so those numbers are attached to the wrong labels. The second pair is the valid smoke result.

Smoke ingest also needed a script fix on the way: the stale-log rule in `tools/swtor/ingest_capture.py` was backwards (DXVK logs only at startup), so it now judges the log against the installed DLL's modification time, plus a stale-capture check (commit 6922889a, a fix to plan 01-02's script).

## Numbers (script: `python -I tools/swtor/analyze_captures.py metrics`)

| Capture | Frames | Duration | Process | Average fps | P1 fps | Author's CapFrameX values |
| ------- | ------ | -------- | ------- | ----------- | ------ | ------------------------- |
| A_fleet_r01 (probe DLL) | 10120 | 60.00 s | swtor.exe | 168.66 (168.7) | 108.20 (108.2) | "Native": average 168.7, P1 108.2 |
| B_fleet_r01 (native) | 10605 | 60.00 s | swtor.exe | 176.75 (176.7) | 130.13 (130.1) | "DXVK": average 176.7, P1 106.8 |
| A_fleet_r02 (native, INI AA 0) | 10624 | 60.00 s | swtor.exe | 177.06 (177.1) | 126.67 (126.7) | not reported |
| B_fleet_r02 (official 3.2.1, INI AA 3 High) | 10604 | 60.00 s | swtor.exe | 176.72 (176.7) | 146.95 (147.0) | not reported |

The script's dominant present mode is 5 in all four captures, so there is no native-versus-DXVK difference to note (Pitfall 11). The `.meta.json` sidecars give "missing key Runs" from the script when passed as input; they are not capture files and only the `.json` files count.

One run each: no conclusion about A versus B may be drawn from these numbers. The second B capture started about two minutes after the launch; the log shows `Cache: 1920 shaders`.

## The six checks

| # | Check | Expected | Observed | Result |
| - | ----- | -------- | -------- | ------ |
| 1 | `env_record.py --check-capframex` | CaptureTime 60, inbox folder, overlay off, display-change metrics off | `CaptureTime = 60.0`, `ObservedDirectory = D:\dxvk-swtor-data\evidence\phase01\captures\inbox`, `IsOverlayActive = False`, `UseDisplayChangeMetrics = False`, `CaptureHotKey = F11`, `CaptureDelay = 0.0` | PASS |
| 2 | Metrics and D-09 agreement | frames in the thousands, 59.5 s or more, swtor.exe, script 1-decimal values equal CapFrameX's average and P1 | All four captures: 10120 to 10624 frames, 60.00 s, swtor.exe. Agreement: A_r01 average 168.7 and P1 108.2 match exactly. B_r01 average 176.7 matches, but P1 does not: the script says 130.1, the author reported 106.8. 106.8 is what the mean of the slowest 1% of frames of B_r01 gives (106.82), so the author may have read CapFrameX's 1% low row, not P1; that is a guess, not a finding. The author gave no CapFrameX values for the second pair | FAIL (P1 for the DXVK-label capture does not match; second pair uncompared) |
| 3 | INI copies | `MinFrameTime` 0 in both (D-10); `AntiAliasingLevel` matches section 4 | First pair: `MinFrameTime = 0`, `AntiAliasingLevel = 0` in both. Second pair: `MinFrameTime = 4.9999999e-003` in both; `AntiAliasingLevel = 0` (A, correct) and `3` (B, High under the corrected mapping, correct) | FAIL on `MinFrameTime` as written; the AA values pass. The cap itself is explained and accepted below |
| 4 | Layers (T-01-13) | no `cfx_osd_vklayer.dll`, graphics-hook or renderdoc module in swtor.exe | The author reports "INFO: No tasks are running which match the specified criteria" for both launches. That is `tasklist` output; the PowerShell module listing cannot print it, so it was not run (or its output was not kept). `tasklist` prints the same line when the module is absent and when no `swtor.exe` matches the filter | NOT PROVEN (counts as FAIL): the CapFrameX layer is reported absent, the OBS and graphics-hook check and the `d3d9` presence check were not run |
| 5 | DXVK log of the valid DXVK launch (`smoke-b2`) | `DXVK: 3.2.1`, `Build: x86_64 gcc 16.2.0`, `Found config file: dxvk.conf`, `Binding model: Descriptor heap`, `d3d9.samplerAnisotropy = 16` | All five present. Also `Windowed: true`, `Present mode: VK_PRESENT_MODE_IMMEDIATE_KHR (dynamic: yes)`, `Image count: 3`, `Reported refresh rate: 180.0 Hz`, 4 `Invalid VS float constant index 305` errors (same as the premise run) | PASS |
| 6 | Profile backup | a `.nip` under the data root, searched for limiter, V-Sync and low-latency settings | `D:\dxvk-swtor-data\evidence\phase01\nip\swtor.nip`, 5584 bytes, sha256 `1892f78d95ef78da9abe123dc3d1b52a259ae14694c8b86969d6fa82aefd57ca`, profile `Star Wars: The Old Republic`, 23 settings. No frame-rate-limiter setting is in it. `Vertical Sync` is raw value 138504007 (hex 08416747), which I read as "Force off" from memory of Profile Inspector's list, not checked against its UI. `FRL Low Latency` 0, `Maximum pre-rendered frames` 1, `Power management mode` 1, `Threaded optimization` 1, `Antialiasing - Mode` 1 with `Antialiasing - Setting` 16, `Antialiasing - Transparency Supersampling` 0, `Anisotropic filtering mode` 1 with setting 16, `Texture filtering - LOD Bias` raw 4294967272 (-24 read as a signed 32-bit integer; the unit was not checked), `Texture filtering - Quality` raw 4294967286, `Ambient Occlusion` 0 | PASS |

Environment record for the set: `evidence/env-smoke.md` and `env-smoke.json`. It lists G-Sync as "G-Sync ON; Maximum Performance" in the author's words, and the author did not say whether "Maximum Performance" is the Windows power plan or NVIDIA's power management mode (the `.nip` has `Power management mode` 1).

## Frame cap finding (D-10)

Median frame time is 5.61 to 5.64 ms (about 178 fps) in all four captures, with `MinFrameTime = 0` (first pair) and `4.9999999e-003` (second pair) alike, native and DXVK alike; fewer than 3% of frames are under 4.9 ms in any capture (0.0% in B_r02). So changing the INI value did not move the ceiling, and the effective ceiling is about 178 fps, not 200. Which limiter sets it (the engine, or G-Sync with a driver-side limit at the 180 Hz refresh) is not known; the `.nip` has no limiter of its own. The author's words: "The engine has a built-in cap of 200 and you cannot uncap it." and "Also accept the capped measurement." D-10 ("uncapped") is therefore not achievable as written. Protocol section 4.1 now covers capped measurement: averages at the ceiling are reported as "at ceiling", and A, B and C are compared on P1 and the frame-time percentiles.

## Other findings

- Configuration B and C use `official-3.2.1`, per the author: "okay I will use the original one then" (after first using the probe build), as D-02 says.
- CapFrameX captured `swtor.exe` fine in both a native and a DXVK launch with its `cfx_osd_vklayer.dll` reported absent from the process, which suggests capture does not need that layer (reported by the author, not verified here).
- Whether `launch-measure.cmd`'s variables reach the game is still unverified.
- INI mapping correction by the author: "Okay I was mistaken with my numbers for the ini file. Off = 0, Medium = 2, High = 3, Very High = 4." The repo was corrected (protocol section 4, `base01-msaa-premise.md`).

## Fixes and confirmations for the author

1. The CapFrameX values on screen for `A_fleet_r02` and `B_fleet_r02` (average, P1, and the 1% low row if it shows one), to close check 2. Say which row you read as "P1" in the first report.
2. One DXVK launch with both layer checks run, the module listing separately, with its table pasted (check 4). The `tasklist` line alone does not prove the other layers are absent.
3. Confirm you accept the frame cap and the INI value `4.9999999e-003` as the normal state (rewritten D-10, protocol section 4.1).
4. The spot-card open items in protocol section 7.4, and the deviations from D-12 listed there.

Smoke result: FAIL

Author acceptance (2026-12-20): "I accept the smoke test". The author accepted the smoke test as passed for the purpose of starting the baseline sessions. The verdict line above is kept as the result of the plan's own checks.

## Amendments of 2026-12-20 (author's answers after plan 01-04)

The sections above are kept as written. Where they state the opposite of what follows, the text here supersedes them.

**Check 4 (layers) and the "Other findings" bullet on CapFrameX.** Superseded. The non-elevated module listing returns nothing for `swtor.exe` at all, so it proved nothing in either direction; and the statement that the CapFrameX layer was "reported absent" was wrong in effect. From an elevated PowerShell on a DXVK launch before the fix the author listed `d3d9.dll` (game folder), `graphics-hook64.dll` (`C:\ProgramData\obs-studio-hook\`) and `cfx_osd_vklayer.dll` (`C:\Program Files\CapFrameX\vulkan\`). So `B_fleet_r02` and the other DXVK captures taken before the fix carried two modules that native A never loads. After the registry fix (protocol section 2.1) the elevated check lists only `d3d9.dll` from the game folder. The sentence "CapFrameX captured swtor.exe fine ... which suggests capture does not need that layer" is withdrawn: the layer was loaded. Whether CapFrameX still records with the layer disabled is unconfirmed.

**Check 2 (metric).** The author's newest CapFrameX readings: native average 177.1, P1 126.7, 1% low average 103.1; official DXVK average 176.1, P1 147, 1% low average 113.7. CapFrameX's P1 row equals the script's P1 on both valid captures (126.67 and 146.95). The 106.8 in the first report was the 1% low average row (as guessed above, now consistent with 103.1 and 113.7 being that row). The DXVK average differs (CapFrameX 176.1, script 176.72); unexplained, possibly a typo.

**Check 3 (`MinFrameTime`).** Protocol section 4.1 accepts both `0` and `4.9999999e-003` and the author accepted the capped measurement; the author has not separately confirmed `4.9999999e-003` as the normal state.

**Other.** "Maximum Performance" is NVIDIA's power management mode (author). G-Sync is ON.

### Which failed checks this resolves

| Check | Status after the amendments |
| ----- | --------------------------- |
| 2, P1 mismatch | Resolved: the P1 row is identified and matches the script on both valid captures. The DXVK average difference (176.1 against 176.72) stays unexplained and is not used for decisions. |
| 3, `MinFrameTime` | Resolved by the accepted cap (section 4.1); the INI value itself is not separately confirmed. |
| 4, layers | Layers verified (elevated check) and removed (registry fix). Remains: no capture has been taken with the layers off, so `B_fleet_r02` is not a layers-off result, and it is unconfirmed that CapFrameX records with its layer disabled. |
| Spot cards (fix item 4) | Decided: foliage moved to Taris (-1602,-125), the `0` explained, the other items declined by the author (protocol section 7.5). |
| 1, 5, 6 | Already passed. |

The result line above is not changed here. Whether the author accepts the smoke test as passed for the purpose of starting the baseline is put to the author at the plan 01-05 checkpoint.
