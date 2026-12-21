# SWTOR capture protocol

This is the written procedure behind every baseline and milestone comparison of the SWTOR DXVK fork: where files live, how a measurement session is run, and how the BASE-01 premise check is done. It is reused at every milestone (QA-02), so each step is written to be repeated, not read once. Every "3.0" in FORK-PLAN.md means DXVK 3.2.1 (D-03). Sections 1 to 3 come from plans 01-01 and 01-03; sections 4 to 10 come from plan 01-04.

## 1. Folders and tools

**Data root.** Large and raw files live outside the repository under `D:\dxvk-swtor-data\` (override with the `SWTOR_DATA_ROOT` environment variable or `--data-root`):

```text
D:\dxvk-swtor-data\
  builds\
    manifest.json              hash allowlist of every DLL and conf the swap tool may use
    official-3.2.1\d3d9.dll    the official DXVK 3.2.1 DLL (the self-built ones are added later)
    conf\                      B.conf  C.conf  R.conf
    swap-log.txt               one line per swap action
  evidence\phase01\
    base01\                    BASE-01 RenderDoc captures, texture listings, screenshots
    captures\inbox\            CapFrameX writes here; captures are renamed out of it
    captures\                  renamed capture files and their sidecars
    sessions\                  one folder per game launch: log, INI copy, session record
    screenshots\  clips\  nip\
```

**What is committed.** Small files only (D-13): result tables and summaries, environment records, `client_settings.ini` copies, the BASE-01 premise table and the go/no-go record, all under `.planning/phases/01-baseline-and-stock-build/evidence/`. Everything large or raw stays in the data root and is referenced by path: CapFrameX capture files, `.rdc` captures, full-size screenshots, clips and raw DXVK logs (a raw log carries the Windows user path, so commit extracts only).

**Swap tool.** All commands run from the repository root as `python -I tools/swtor/swap_dll.py <command>`:

| Command | What it does |
| ------- | ------------ |
| `status` | Read-only. Shows the active `d3d9.dll` and `dxvk.conf` by name and sha256, whether the game is running, and the `DXVK:` and `Build:` log lines the next launch should show. |
| `use official-3.2.1` | Copies the hash-verified DLL from the builds folder into `retailclient\d3d9.dll` and prints what is now active. |
| `conf B\|C\|R\|none` | Puts one of the manifest configurations in `retailclient\dxvk.conf`, or removes a managed one with `none`. B is `d3d9.samplerAnisotropy = 16`; C adds `d3d9.forceSampleRateShading = True`; R is the RenderDoc variant, used for capture runs only. |
| `native` | Removes a managed `d3d9.dll`, so the next launch is native Direct3D 9 (configuration A). |

Put `--dry-run` before a command to print what it would do and change nothing. The tool refuses while `swtor.exe`, `swtor_RC2.exe` or `launcher.exe` runs, refuses to replace or delete a `d3d9.dll` or `dxvk.conf` whose hash is not in the manifest, and never touches the `.bak` files in the game folder.

**Who runs what (D-19).** The author runs `use`, `native` and `conf`. The agent never writes into the game folder; it runs only `status`, `init`, `adopt`, `--dry-run` and `selftest`.

**Tool versions.** RenderDoc 1.47, CapFrameX 1.9.3.2 (with CX-PresentMon 2.6.1), NVIDIA Profile Inspector 3.0.2.2. Do not change a version in the middle of a comparison.

## 2. Session hygiene

Rules for every game launch, DXVK or native.

- At the start of every session run `python -I tools/swtor/swap_dll.py status`. It shows which DLL and conf are active. A game patch or repair might remove a dropped-in `d3d9.dll`, so never assume.
- Close OBS, the NVIDIA overlay and Instant Replay, the Discord overlay and any RGB software before a measurement.
- Close the launcher fully, then start DXVK sessions with `tools\swtor\launch-measure.cmd`. It switches off the third-party Vulkan layers (they only load into DXVK processes, so they would bias B and C against A), sets `DXVK_LOG_LEVEL=info` and clears `DXVK_HUD`.
- `DXVK_HUD` stays off for every measurement run. A diagnosis run with the HUD on is labelled as such and never enters a results table.
- Check that the layers are off once the game runs: `tasklist /m cfx_osd_vklayer.dll /fi "imagename eq swtor.exe"` must report no match. Run it in cmd or PowerShell; Git Bash rewrites the slash options unless `MSYS_NO_PATHCONV=1` is set.
- After every launch, exit the game and run the ingest command, because the next launch truncates `swtor_d3d9.log`: `python -I tools/swtor/ingest_capture.py session --id <ID> --cfg <A|B|C|Bs|R> [--round N] [--spots fleet,dummy,foliage] [--note TEXT]`. Plan 01-02 builds it. It copies `swtor_d3d9.log` and `client_settings.ini` into `D:\dxvk-swtor-data\evidence\phase01\sessions\<date>_<ID>_<cfg>\`.
- Amended 2026-12-20 (section 2.1): the two bullets above on `launch-measure.cmd` switching the layers off, and on the `tasklist` check, are superseded. Layers are controlled by the registry fix in section 2.1 and proven by the elevated module check there, once per day of sessions.
- Never compare a RenderDoc run, a run with a Vulkan layer loaded, or a cold-cache run with a normal run. Swapping the DLL changes the DXVK version string, which discards the shared shader cache, so the first launch after a swap is cold.

### 2.1 Vulkan layers: findings, fix and daily check (amended 2026-12-20)

Findings, from the author's reports of 2026-12-20:

- (a) Listing the modules of `swtor.exe` from a non-elevated shell returns nothing at all. The orchestrator's own `tasklist /m d3d9.dll` and `/m vulkan-1.dll` found no match while the game was rendering through DXVK. So every non-elevated layer check made so far, the smoke test's included, proved nothing. The check must run from an elevated PowerShell.
- (b) Before the fix, OBS's `graphics-hook64.dll` and CapFrameX's `cfx_osd_vklayer.dll` were loaded in DXVK runs. They never load on native DX9. So every DXVK capture taken before the fix, smoke `B_fleet_r02` included, carried two modules that configuration A did not.
- (c) `launch-measure.cmd` does not disable the layers, because the launcher does not pass the environment on to `swtor.exe`. Its `DISABLE_*` variables are harmless but are not the control. (It still sets `DXVK_LOG_LEVEL=info` and clears `DXVK_HUD` for the processes that do inherit them.)
- (d) The fix, applied by the author from an elevated PowerShell: the registry values under `HKLM:\SOFTWARE\Khronos\Vulkan\ImplicitLayers` and `HKCU:\SOFTWARE\Khronos\Vulkan\ImplicitLayers` whose names match `obs-vulkan64|cfx_osd_vklayer` are set to 1 (the Vulkan loader skips a registered layer whose value is non-zero). It covers `obs-vulkan64.json`, `cfx_osd_vklayer.json` and Wallpaper Engine's `we-obs-vulkan64.json`.
- (e) After the fix the elevated check lists only `d3d9.dll` from the game folder (author: "Okay we only get the d3d9.dll from the game folder now.").

The author's output before the fix, on a DXVK launch, from an elevated PowerShell:

```text
d3d9.dll             D:\Star Wars - The Old Republic\swtor\retailclient\d3d9.dll
graphics-hook64.dll  C:\ProgramData\obs-studio-hook\graphics-hook64.dll
cfx_osd_vklayer.dll  C:\Program Files\CapFrameX\vulkan\cfx_osd_vklayer.dll
```

The three command blocks below were written by the repo from the author's description of the fix (the author's own script was not pasted); they are equivalent in effect, not a copy.

Fix (elevated PowerShell, once; applies to every Vulkan program on the machine until undone):

```powershell
foreach ($p in 'HKLM:\SOFTWARE\Khronos\Vulkan\ImplicitLayers','HKCU:\SOFTWARE\Khronos\Vulkan\ImplicitLayers') { if (Test-Path $p) { $k = Get-Item $p; foreach ($n in $k.Property) { if ($n -match 'obs-vulkan64|cfx_osd_vklayer') { Set-ItemProperty -Path $p -Name $n -Value 1 -Type DWord } } } }
```

Undo (elevated PowerShell; sets the same values back to 0, which enables the layers again):

```powershell
foreach ($p in 'HKLM:\SOFTWARE\Khronos\Vulkan\ImplicitLayers','HKCU:\SOFTWARE\Khronos\Vulkan\ImplicitLayers') { if (Test-Path $p) { $k = Get-Item $p; foreach ($n in $k.Property) { if ($n -match 'obs-vulkan64|cfx_osd_vklayer') { Set-ItemProperty -Path $p -Name $n -Value 0 -Type DWord } } } }
```

Check (elevated PowerShell, while the game runs through DXVK):

```powershell
Get-Process swtor | ForEach-Object { $_.Modules } | Where-Object ModuleName -match 'd3d9|cfx_osd|graphics-hook|renderdoc' | Select-Object ModuleName, FileName
```

Expected output: one line, `d3d9.dll` from `...\swtor\retailclient\`. Any `graphics-hook64.dll`, `cfx_osd_vklayer.dll` or `renderdoc.dll` line means the layer is back (a driver or tool update can re-register it): stop, do not capture, and rerun the fix.

Session-start rule: run the elevated check once per day of sessions, on the first DXVK launch of that day. Write the result in the first ingest note of the day.

Open question for the author (asked at the plan 01-05 checkpoint, not answered yet): whether CapFrameX still records with its layer disabled. The smoke captures taken before the fix had the layer loaded, so they do not answer it.

Answered by the author (2026-12-20): "CapFrameX still records with its overlay layer disabled."
- Never copy `launcher.settings` (it holds the login name) or `*_PlayerGUIState.ini` (character names are in the file names) anywhere, and never commit them.

## 3. BASE-01 premise sweep

The question: on stock DXVK 3.2.1, which SWTOR render targets are multisampled at each in-game Anti Aliasing level? The answer is a table of AA level against target and sample count (D-07), written up by plan 01-03. This is the hard gate of the project: no fps capture starts before the gate is decided (D-01).

**Before you start.** Section 3.2 must hold your own terms-of-service line. Install RenderDoc once (one UAC prompt; it also registers the Vulkan layer):

```text
winget install --id BaldurKarlsson.RenderDoc -e
```

**Setup.**

- Run `python -I tools/swtor/swap_dll.py status`, then `python -I tools/swtor/swap_dll.py use official-3.2.1` and `python -I tools/swtor/swap_dll.py conf B`.

**Scene.** The scene is any stable Fleet main-ring pose with the UI visible, the same pose for every AA level. Write down the in-game coordinates if the game shows them, and the camera heading. If the game shows no coordinates, save a reference screenshot `base01-pose.png` into the base01 folder. Both go into the premise file `evidence/base01-msaa-premise.md` (written by plan 01-03). This scene is independent of the 01-04 spot cards, which plan 01-04 fixes later; it only needs the main scene and the UI on screen.

**Attach routes.** Try them in this order and stop at the first that works. There are exactly two, and both go through the launcher (D-06):

1. Layer route. Close the launcher fully, run `tools\swtor\launch-measure.cmd renderdoc` (it sets `ENABLE_VULKAN_RENDERDOC_CAPTURE=1` for the launcher and what it starts), log in, and once `swtor.exe` is at character select use RenderDoc `File > Attach to Running Instance` and pick `swtor.exe`. This needs the launcher to hand its environment on to `swtor.exe`, which is not verified.
2. Child capture. In RenderDoc `Launch Application` set the executable to `launcher.exe` in the game root, the working directory to the game root, switch on `Capture Child Processes` (it is off by default), launch, and pick the `swtor.exe` entry in the child process list. The launcher is a Chromium-based app and starts many helper processes; only `swtor.exe` matters. RenderDoc starts this process itself, so `launch-measure.cmd` cannot set its environment; that is acceptable for a premise capture, which is never timed.

If both routes fail, try nothing else from this section. Go to section 3.1 and follow the order recorded there; D-06 puts fallback 1 (stock debug logging) before any RenderDoc workaround. Never use RenderDoc's global process hook: it works through `AppInit_DLLs` and needs Secure Boot off.

**Workaround mechanics (D-06 fallback 2, used only when section 3.1 reaches it).** Reference only; nothing in this paragraph is tried before section 3.1 says so.

- (a) Direct start of `swtor.exe` from RenderDoc `Launch Application`, with the command line read from a normal launch while the game runs: `Get-CimInstance Win32_Process -Filter "Name='swtor.exe'" | Select-Object CommandLine,ParentProcessId`. Whether the game accepts a direct start without the launcher is unverified (RESEARCH Pattern 1).
- (b) `swap_dll.py conf R` (descriptor heap and descriptor buffer off) for the capture run only, combined with whichever route attached. RenderDoc already hides the descriptor-heap extension from the game, so this is belt and braces.

**Sweep (D-07).** Cover every Anti Aliasing level the in-game menu offers, Off included. Off is the control: it shows that the method reads sample counts correctly. `<label>` is the menu label in lower case with spaces turned into hyphens, for example `off`. For each level:

- set the level in the menu, fully restart the client with the route that works, and stand at the pose;
- capture one frame (RenderDoc `F12`, or the Trigger Capture button of the attached application);
- save into `D:\dxvk-swtor-data\evidence\phase01\base01\` the capture as `aa-<label>.rdc`; the listing `aa-<label>_textures.txt`, made by setting `OUT_PATH` at the top of `tools\swtor\rd_list_targets.py` and running it in `Window > Python Shell`; and Texture Viewer screenshots of the main colour target and of its depth buffer, `aa-<label>_color.png` and `aa-<label>_depth.png`, with the status line under the image visible (it shows size, format and MSAA sample count);
- exit the game and run `python -I tools/swtor/ingest_capture.py session --id base01-aa-<label> --cfg B` (use `--cfg R` when the R variant was in place) to keep that run's log and INI.

**Finding the main targets.** The main colour target is the 3440x1440 colour image bound for most draws and the source of the last resolve before present. Its depth buffer is the 3440x1440 depth image bound with it; DXVK logs a D16 to D24S8 format change, so expect D24S8. Side targets are smaller or depth-only: shadow maps (the INI has `ShadowMapResolution = 2048` and `ShadowMapNumCascades = 8`), screen-space ambient occlusion, and bloom. These are heuristics; when a listing is ambiguous, check in the Texture Viewer which image the last resolve reads.

**What a capture-run log shows.** Instead of `Binding model: Descriptor heap` it reads `Binding model: Descriptor buffer` or `Legacy`, with a shorter `Enabled extensions:` list and the warning `Debug Utils are enabled. May affect performance.` RenderDoc hides the extensions it does not support, so a capture run uses a different binding model from a normal run. A capture run is never timed and never enters a results table.

**Gate rule (D-08).** The gate passes when, at one AA level or more, both the main scene colour target and its depth buffer have more than one sample. A partial result (colour multisampled but depth not, or only a side target multisampled) is neither a pass nor a fail: it goes to the author for review before any further work. A fail means no render target is multisampled at any level; it stops the project before any fps capture, and Phases 3 and 4 would need re-planning.

**Fallbacks.** If the two attach routes fail, section 3.1 gives the order. It is filled in by the author's decision at the end of plan 01-01.

### 3.1 Fallback order (D-06)

Chosen option: deviation-direct-launch-early

Deviation sign-off (author, deviation-direct-launch-early): "I approve trying a direct start of swtor.exe before the debug-log fallback." (2026-12-20)

Order of methods:

1. RenderDoc route 1 (layer route, `launch-measure.cmd renderdoc`).
2. RenderDoc route 2 (`Launch Application` on `launcher.exe` with Capture Child Processes).
3. Direct start of swtor.exe from RenderDoc `Launch Application`, using the command line from the Workaround mechanics paragraph in section 3 (moved here from fallback 2 by the deviation above).
4. Fallback 1, stock debug logging: one launch of `launcher.exe` from a cmd window after `set DXVK_LOG_LEVEL=debug` (not through `launch-measure.cmd`, which sets `info`), reach the premise pose at one AA level above Off, exit, run `ingest_capture.py session --id base01-fallback1 --cfg B`, and search the saved log for sample or multisample lines.
5. Fallback 2, the rest of the RenderDoc workarounds: `swap_dll.py conf R` for the capture run only, combined with whichever route attached.
6. If none of the above works, stop and ask the author.

At the stop point the agent lists the remaining options (RESEARCH Pattern 1, including the `api_dump` layer and a logging DLL) and waits; `api_dump` is raised only at the stop point, and none of these options is approved in advance.

Source evidence: `src/d3d9/d3d9_device.cpp:8895-8904` logs no MultiSampleType; `src/d3d9/d3d9_common_texture.cpp:59-72` logs samples only on a creation error. Recorded 2026-12-20.

### 3.2 Terms of service (author)

No official statement on replacement `d3d9.dll` files for SWTOR was found in research. The fork only translates rendering and reads no game memory, but whether using a replacement `d3d9.dll` puts an account at risk is the author's call (RESEARCH assumption A15). No `swap_dll.py use` into the game folder happens until the line below holds the author's own words.

ToS acknowledgement (author): ACKNOWLEDGED

Author's words: "tos acknowledged: the devs are aware of such tools being used. People actively post about them on the forums with no repurcussions" (2026-12-20)

## 4. Fixed in-game settings

Three configurations, all at 3440x1440 and 180 Hz (D-02, D-03):

| Config | DLL | dxvk.conf | In-game AA | Driver profile |
| ------ | --- | --------- | ---------- | -------------- |
| A | native Direct3D 9 (`swap_dll.py native`) | none (`conf none`) | Off (`AntiAliasingLevel = 0`) | 4x MSAA and 16x AF forced in Profile Inspector |
| B | official 3.2.1 (`use official-3.2.1`) | B (`d3d9.samplerAnisotropy = 16`) | High (`AntiAliasingLevel = 3`, 4 samples) | same profile, no override applies under DXVK |
| C | official 3.2.1 | C (B plus `d3d9.forceSampleRateShading = True`) | High (`AntiAliasingLevel = 3`, 4 samples) | same profile |

AA level for B and C: High (INI AntiAliasingLevel = 3, samples = 4). This is copied from `evidence/base01-msaa-premise.md` (BASE-01 gate: PASS; D-11). The menu mapping is the author's, corrected on 2026-12-20: Off 0, Medium 2, High 3, Very High 4. Very High showed the same 4 samples and was not shown to differ from High, so High is used.

Superseded (kept for the record): the author's earlier statement on 2026-12-20, "0 = Off, 1 = Medium, 2 = High, and 3 = Very High", which this repo first wrote down as High = 2. The author then wrote: "Okay I was mistaken with my numbers for the ini file. Off = 0, Medium = 2, High = 3, Very High = 4." The smoke capture `smoke-b2` has `AntiAliasingLevel = 3` in its INI copy while the author reports High, which agrees with the corrected mapping. The premise table's Medium, High and Very High INI values were corrected in `evidence/base01-msaa-premise.md`; the sample counts there are unaffected.

Every setting below is identical in all sessions. Values are the keys of `client_settings.ini` as read from the BASE-01 copy (`evidence/client_settings/base01-aa-all.ini`); the author changes only what the table marks "change". The same character, gear and power plan are used in every session.

| Setting (FORK-PLAN row) | INI key | Value | Note |
| ----------------------- | ------- | ----- | ---- |
| Anti Aliasing | `AntiAliasingLevel` | A: 0 (Off). B and C: 3 (High) | change per config. A's 4x comes from the driver profile (D-11). |
| Vertical Sync | not in the INI | Off | change if needed; record by menu screenshot (RESEARCH Pitfall 12). Also off in the driver profile and in DXVK (D-10). |
| Power management mode | NVIDIA control panel / driver profile | Maximum Performance (author, 2026-12-20: this is NVIDIA's power management mode, not the Windows power plan) | recorded, not changed. The Windows power plan was not stated. |
| Frame Rate | `MinFrameTime` | whatever the game writes: `4.9999999e-003` after login (smoke-a2, smoke-b2), `0` in the first smoke pair | not changeable in practice; see section 4.1. Read the INI copy after each launch and record the value. |
| Full Screen Exclusive mode | `FullScreen`, `D3DFullScreen` | `FullScreen = true`, `D3DFullScreen = false` | borderless for A, B and C; DXVK logs `Windowed: true`. FORK-PLAN's "test both modes" is left to STUT-02 in Phase 2. |
| Resolution, Refresh Rate | `Width`, `Height`, `RefreshRate` | 3440, 1440, 180 | |
| Texture Quality | `TextureQuality` | 0 as read; the menu must show the highest option | confirm in the menu that 0 is the highest, and change if not. |
| Texture Anisotropy | `TextureAnisotropy` | 1 as read | overridden by `d3d9.samplerAnisotropy = 16` in B and C; 16x comes from the driver in A. |
| Shader Complexity | `ShaderSet` | 9 as read | |
| Bloom | `EnableBloom` | false as read | FORK-PLAN says on; the author's current value stands for all sessions and is recorded. |
| Enhanced Shadows / SSAO | `EnableSSAO`, `doShadows`, `doBlobShadows` | true, true, true as read | |
| Shadow Map Cascades, Resolution | `ShadowMapNumCascades`, `ShadowMapResolution` | 8, 2048 as read | |
| Depth Of Field | `AllowDepthOfField` | true as read | |
| Character Texture Atlasing | `AtlasQuality` | 0 as read | |
| Plant density | `PlantDensity` | 100 as read | |
| Mesh LOD, graphics quality, draw distance | `MeshLODQuality`, `GraphicsQuality`, `DYDDrawDistancePreset`, `FarClipScale` | 1, 6, 3, 3.9371195 as read | |
| Dynamic lights | `DynamicLightsLimit` | 16 as read | |
| Colorblind | not in the INI | Off | |
| DXVK HUD | none | off: `DXVK_HUD` unset and no `dxvk.hud` line in any conf | |

FORK-PLAN rows with no INI key (Visible Character Limit, Grass and Tree quality, Character Level of Detail) stay at whatever they are today; the author notes them once at the smoke test and does not change them afterwards. The INI copy ingested after each launch is the proof of the values.

### 4.1 Frame cap (D-10 rewritten for capped measurement)

D-10 asked for uncapped runs. The smoke test showed that is not reachable. The author's words (2026-12-20): "The engine has a built-in cap of 200 and you cannot uncap it." and then "Also accept the capped measurement."

What the four smoke captures show: the median frame time is 5.61 to 5.64 ms (about 178 fps) in all four, with `MinFrameTime = 0` (first pair) and `4.9999999e-003` (second pair) alike, native and DXVK alike; fewer than 3% of frames are under 4.9 ms. So the INI value did not change the ceiling, and the effective ceiling is about 178 fps, not 200. Which limiter sets it (the engine, or G-Sync with a driver-side limit at the 180 Hz refresh) is not known. The Profile Inspector backup has `Vertical Sync` forced off and `FRL Low Latency` at 0 (see `evidence/smoke-test.md`), so the driver profile itself carries no frame limiter.

Rules for the baseline:

- Every session is a capped measurement. The average of a run that sits at the ceiling is reported as "at ceiling", not as a result, and A, B and C are compared on P1 and the frame-time percentiles, not on the average.
- V-Sync stays off in the game, the driver profile and DXVK. G-Sync is ON (author); that state is written into the environment record. The `--gsync` text for the environment record is: `G-Sync ON; NVIDIA power management mode: Maximum Performance` (author's words, 2026-12-20, with the clarification that Maximum Performance is NVIDIA's power management mode).
- Metric (amended 2026-12-20): on both valid smoke captures CapFrameX's P1 row equals the script's P1 (A_fleet_r02: 126.7, B_fleet_r02: 147). The 106.8 in the first smoke report was CapFrameX's 1% low average row, not P1. The baseline compares on P1 (D-09). Averages sit at the roughly 178 fps ceiling at the Fleet. The author's newest CapFrameX readings: native average 177.1, P1 126.7, 1% low average 103.1; official DXVK average 176.1, P1 147, 1% low average 113.7. The script gives 176.72 for the DXVK average; the 0.6 difference is unexplained (possibly a typo).
- A session whose INI copy shows `MinFrameTime` other than `0` or `4.9999999e-003` is discarded and repeated.
- This is a deviation from D-10 that the author accepted in these words; it is not a waiver of anything else.

## 5. CapFrameX settings

| Setting | Value |
| ------- | ----- |
| `CaptureTime` | 60 (seconds; it is 20 by default) |
| `CaptureDelay` | 0 |
| Capture hotkey | F11 |
| Capture folder | `D:\dxvk-swtor-data\evidence\phase01\captures\inbox` |
| Overlay | off (`IsOverlayActive = false`, toggle Alt+O); it is on today and must be switched off before timed runs |
| `UseDisplayChangeMetrics` | off, so metrics use `MsBetweenPresents`, which the analysis script reproduces |
| Process | the process shown in CapFrameX must be `swtor.exe`, not `launcher.exe` |

Check with `python -I tools/swtor/env_record.py --check-capframex`. 1% low is defined as P1 (D-09): the frame rate that 99% of frames beat, the figure CapFrameX displays as P1, reproduced by `analyze_captures.py`. Use one capture tool only; no other overlay or capture software runs at the same time.

## 6. Driver profile

- The Profile Inspector SWTOR profile is unchanged across A, B and C. 4x MSAA and 16x AF in the profile are what make A; under DXVK the Direct3D 9 AA override does not apply, so the same profile is inert for B and C.
- No frame limiter, no forced V-Sync, no low-latency override in the profile or the NVIDIA control panel (D-10; the engine's own cap is covered in section 4.1). The smoke-test `.nip` search found Vertical Sync forced off, `FRL Low Latency` 0, `Maximum pre-rendered frames` 1 and `Power management mode` 1: see `evidence/smoke-test.md`. G-Sync/VRR stays in the author's normal state and is written into the environment record (`--gsync`).
- Back up the profile once with the game closed: `nvidiaProfileInspector.exe -exportCustomized` (the exe is under `%LOCALAPPDATA%\Microsoft\WinGet\Packages\Orbmu2k.nvidiaProfileInspector_Microsoft.Winget.Source_8wekyb3d8bbwe\`). It writes a timestamped `.nip` next to the exe; move it to `D:\dxvk-swtor-data\evidence\phase01\nip\`. The `.nip` stays in the data root and is never committed.

## 7. Spot cards

Every capture uses one of three fixed spots, the same in every session (D-12). Each is a fixed pose held still for 60 s, except the dummy, which is a written rotation. The author's burner character may not reach the places FORK-PLAN names (the Fleet main ring, an operations training dummy, Alderaan). Where a D-12 requirement cannot be met, it is written under Deviation on the card. The author decides on it; nobody else waives it.

D-12 targets: `fleet` is the Fleet main ring with its crowd noted; `dummy` is an operations training dummy, not a mob pull; `foliage` is an open-world area with foliage over at least half the view (Alderaan is the suggestion).

Filled from the author's smoke-test report of 2026-12-20, in the author's words where quoted. Where the author gave no value the field reads "not provided (author, 2026-12-20)" and the item is listed in section 7.4. The deviations are recorded for the author to confirm; none is waived here.

### 7.1 Card `fleet`

| Field | Value |
| ----- | ----- |
| Location | Fleet. The author wrote "Fleet: 4751,4699". Which Fleet (faction) and which part of it was not provided (author, 2026-12-20). |
| How to get there | not provided (author, 2026-12-20) |
| Pose | Coordinates 4751, 4699, as the author wrote them (axis order and where the game shows them not stated). No reference screenshot. |
| Camera | Heading: "No camera heading available." Zoom: not provided (author, 2026-12-20); the protocol default is zoomed out to the limit. |
| Duration | 60 s still, after a 60 s dwell |
| Reflective floor (for BASE-04) | "Same as Fleet": the floor in view at the Fleet pose above. Which floor and where it is in view was not provided (author, 2026-12-20). |
| Notes | visible crowd is noted per session (the smoke notes said "~N"; the count was not provided (author, 2026-12-20)); UI on |
| Deviation from D-12 (for the author to confirm) | No camera heading and no reference screenshot, so the pose is a coordinate pair only. Whether it is the Fleet main ring was not stated. |

### 7.2 Card `dummy`

| Field | Value |
| ----- | ----- |
| Location | "Fleet - Ziost Shadow; Bridge Deck; Location: 1302,-4251" (the Ziost Shadow ship on Fleet, its bridge deck). |
| How to get there | not provided (author, 2026-12-20) |
| Pose | Coordinates 1302, -4251. No reference screenshot. |
| Camera | not provided (author, 2026-12-20); no heading was reported. |
| Duration | 60 s of the rotation below after a 60 s dwell |
| Rotation | The author's key sequence, exactly as given: `0, Shift + 1, 2, 4, 3, 5, 6, 6, 7, 6, Shift + 2, 2, 6, 6, 3`. Same character and gear every session. Cadence between keys: not provided (author, 2026-12-20). The leading `0` is not explained (a key press, or a facing of 0 for "Rotation: 0"); the author confirms. |
| Target | an operations training dummy, not a mob pull. The author called it "Training Dummy"; which kind of dummy it is was not provided (author, 2026-12-20). |
| Notes | not provided (author, 2026-12-20) |
| Deviation from D-12 (for the author to confirm) | The dummy's type was not stated; no camera heading, no reference screenshot; rotation cadence not given, so it is not yet repeatable to a fixed cadence. |

### 7.3 Card `foliage`

| Field | Value |
| ----- | ----- |
| Location | "Fleet - Ziost Shadow; Museum; Location: 1829,-3816" (inside the Ziost Shadow ship, the museum). |
| How to get there | not provided (author, 2026-12-20) |
| Pose | Coordinates 1829, -3816. No reference screenshot. |
| Camera | not provided (author, 2026-12-20); no heading was reported. |
| Duration | 60 s still, after a 60 s dwell |
| Notes | not provided (author, 2026-12-20). Whether foliage covers at least half the view was not stated. |
| Deviation from D-12 (for the author to confirm) | This spot is indoors on Fleet. D-12 and the roadmap's success criterion name an open-world foliage area (Alderaan is the suggestion). The alpha-to-coverage work in Phase 3 targets foliage alpha-test draws, and the museum may not give a fair test of them. No camera heading, no reference screenshot. |

### 7.4 Open items on the spot cards

Each is "not provided (author, 2026-12-20)" unless noted. The author supplies them before session s01, or says they are not needed.

- Camera heading and reference screenshot for all three spots.
- Camera zoom for all three spots.
- Route to each spot.
- Fleet: which Fleet and whether the pose is the main ring; the crowd size (the smoke notes say "~N").
- Reflective floor: which floor it is and where it is in view (the author said "same as Fleet").
- Dummy: its type, the cadence of the rotation, and the meaning of the leading `0`.
- Foliage: whether the museum is acceptable in place of an open-world area; foliage coverage of the view.

### 7.5 Amendments of 2026-12-20 (author's answers after plan 01-04)

The cards above are kept as written. Where this section differs, this section applies.

**Foliage spot.** Now Taris, coordinates -1602,-125 (author: "Taris -1602,-125"), an open-world spot. It replaces the Ziost Shadow museum (1829,-3816), which the author judged "probably not acceptable". Superseded, kept visible: card 7.3's location and pose. Card 7.3's deviation (indoors on Fleet) no longer applies; foliage coverage of the view at the Taris spot has not been stated.

**Kept.** Fleet (4751,4699) and the dummy (Ziost Shadow bridge deck, 1302,-4251) stay as in cards 7.1 and 7.2.

**Dummy rotation.** The leading `0` in the rotation is the number key zero, pressed before the rotation begins (author: "The 0 is the number key zero, used before the rotation begins."). Card 7.2's note that it was unexplained is resolved.

**Declined items (author decision).** For camera heading, zoom, reference screenshots, Fleet crowd size, dummy type and rotation cadence the author said: "I am not really worried about this right now. I don't really know what it is going to provide us." These are recorded as an author decision, not as open items blocking the sessions. Consequence: the poses rest on coordinates alone, so differences in view direction and zoom add run-to-run noise. The pooled noise figure from the baseline will partly absorb that noise, and the Fleet crowd is still noted per session where the author sees it. Section 7.4's items for these fields are closed by this decision; the route to each spot is not needed once the author is at the coordinates.

**Context for Phase 2.** The author's observation: "Most of the stability issues I run into occur when I am out on planets where there aren't many people but a number of NPCs." This is context for the stutter diagnosis (Phase 2, STUT) and the reason the foliage spot is on a planet. The baseline's Fleet and dummy spots are crowd-heavy or ship-interior spots and do not reproduce that case.

## 8. Baseline session plan

**Deferred 2026-12-20 (author).** The author deferred the nine-session baseline set (sections 8 and 9) and went on to the stock builds and feature work. The set was not run. It remains the procedure to follow when it is run, and it is needed before the first feature milestone has a before-number. See `.planning/phases/01-baseline-and-stock-build/evidence/go-no-go.md`.

Nine sessions as a Latin square, one game launch per session (D-02 and RESEARCH Pattern 3). Between sessions the author reruns the swap commands in the row. At the start of every session run `python -I tools/swtor/swap_dll.py status` and check that the marker file `D:\dxvk-logs\renderdoc.on` is absent (the probe DLL is never used for timed runs; only `official-3.2.1` is).

For every session (amended 2026-12-20: on the first DXVK launch of each day, also run the elevated layer check of section 2.1; expected output is the single `d3d9.dll` line): launch with `tools\swtor\launch-measure.cmd` (A included, for identical conditions; it sets the log level and clears the HUD, but it does not disable layers, see section 2.1); at each spot in the fixed order fleet, dummy, foliage, hold a 60 s dwell before pressing F11 (it absorbs streaming and the cold shader cache after a swap, RESEARCH Pitfall 6), then capture 60 s; note the visible Fleet crowd and take the reference screenshot; then exit and run the ingest command in the row.

| Session | Round | Config | Swap commands | Ingest command (after exiting the game) |
| ------- | ----- | ------ | ------------- | --------------------------------------- |
| s01 | 1 | A | `python -I tools/swtor/swap_dll.py native` and `python -I tools/swtor/swap_dll.py conf none` | `python -I tools/swtor/ingest_capture.py session --id s01 --cfg A --set baseline --round 1 --spots fleet,dummy,foliage --note "fleet crowd ~N; ..."` |
| s02 | 1 | B | `use official-3.2.1` and `conf B` | `python -I tools/swtor/ingest_capture.py session --id s02 --cfg B --set baseline --round 1 --spots fleet,dummy,foliage --note "fleet crowd ~N; ..."` |
| s03 | 1 | C | `use official-3.2.1` and `conf C` | `python -I tools/swtor/ingest_capture.py session --id s03 --cfg C --set baseline --round 1 --spots fleet,dummy,foliage --note "fleet crowd ~N; ..."` |
| s04 | 2 | B | `use official-3.2.1` and `conf B` | `python -I tools/swtor/ingest_capture.py session --id s04 --cfg B --set baseline --round 2 --spots fleet,dummy,foliage --note "fleet crowd ~N; ..."` |
| s05 | 2 | C | `use official-3.2.1` and `conf C` | `python -I tools/swtor/ingest_capture.py session --id s05 --cfg C --set baseline --round 2 --spots fleet,dummy,foliage --note "fleet crowd ~N; ..."` |
| s06 | 2 | A | `native` and `conf none` | `python -I tools/swtor/ingest_capture.py session --id s06 --cfg A --set baseline --round 2 --spots fleet,dummy,foliage --note "fleet crowd ~N; ..."` |
| s07 | 3 | C | `use official-3.2.1` and `conf C` | `python -I tools/swtor/ingest_capture.py session --id s07 --cfg C --set baseline --round 3 --spots fleet,dummy,foliage --note "fleet crowd ~N; ..."` |
| s08 | 3 | A | `native` and `conf none` | `python -I tools/swtor/ingest_capture.py session --id s08 --cfg A --set baseline --round 3 --spots fleet,dummy,foliage --note "fleet crowd ~N; ..."` |
| s09 | 3 | B | `use official-3.2.1` and `conf B` | `python -I tools/swtor/ingest_capture.py session --id s09 --cfg B --set baseline --round 3 --spots fleet,dummy,foliage --note "fleet crowd ~N; ..."` |

All swap commands are `python -I tools/swtor/swap_dll.py <command>` run by the author (D-19). Config A also needs the in-game AA set to Off, and B and C to High, before the launch.

**Discard and repeat rules.** Repeat the spot (and, if the session cannot be continued, the session) when: a capture is under 59.5 s; the game crashes or disconnects; an outside hitch hits the capture (a patch download, an alt-tab, a notification, a streaming stall at a loading screen); CapFrameX shows a process other than `swtor.exe`; the INI copy shows `MinFrameTime` other than `0` or `4.9999999e-003` (section 4.1); or any overlay or layer was on. Mark the discarded capture in the ingest note; do not delete it.

**Extra runs.** If the analysis calls a spot inconclusive, add runs for that spot as s10 onward, with the same order rules and the same swap commands.

## 9. BASE-04 visual evidence (D-16)

Stills are taken in B and C in sessions s09 (B) and s07 (C), and the strafing clip in each, always after the spot's own 60 s capture has finished so they never touch a timed capture:

- UI text at the Fleet pose, the reflective floor (the one named on the `fleet` card), and foliage at the foliage pose;
- one short strafing clip across the reflective floor, with whatever tool the author already has (no OBS requirements revived);
- one Fleet still in session s08 (A) to compare against B and C for missing geometry (RESEARCH Pitfall 14: stock 3.2.1 rejects four vertex shaders on this machine).

Naming, under `D:\dxvk-swtor-data\evidence\phase01\`: `screenshots\<cfg>_<ui|floor|foliage>_<session>.png` and `clips\<cfg>_floor-strafe_<session>.<ext>`.

**Whole-session recording (added 2026-12-20, author's proposal).** Instead of only standing at a spot for 60 s, the author can record a whole play session, so the data covers a wide variety of places and situations. It is for finding and characterising stutter (Phase 2): where spikes occur, how often, and under which conditions, including the planets with few players and many NPCs. It cannot be used to compare two builds, because no two sessions cover the same scenes, crowds or load, so a difference between them cannot be separated from run-to-run noise. Build-to-build comparison still needs a short repeatable segment at a fixed spot, as in section 8.

## 10. Smoke test

Two launches before the nine sessions: smoke-a (native, config A) and smoke-b (DXVK, config B). They prove that CapFrameX captures `swtor.exe` in both, that the analysis script matches CapFrameX, that no limiter is active, and that no third-party layer is loaded into the DXVK run.

Checklist (author):

- [ ] CapFrameX set per section 5; `python -I tools/swtor/env_record.py --check-capframex` passes.
- [ ] In game, per section 4: limiter unlimited (`MinFrameTime = 0`), V-Sync off, AA per config. Profile Inspector profile per section 6 (no limiter, no V-Sync, no low-latency).
- [ ] Game closed: back up the profile with `-exportCustomized` into `D:\dxvk-swtor-data\evidence\phase01\nip\` (section 6).
- [ ] smoke-a: `swap_dll.py native`, `swap_dll.py conf none`, check `D:\dxvk-logs\renderdoc.on` is absent, close the launcher, launch `tools\swtor\launch-measure.cmd`, AA Off, go to the Fleet pose, wait 60 s, F11, 60 s capture. While still in game run the layer checks below. Exit, then `python -I tools/swtor/ingest_capture.py session --id smoke-a --cfg A --set smoke --spots fleet --note "fleet crowd ~N"`.
- [ ] smoke-b: `swap_dll.py use official-3.2.1`, `swap_dll.py conf B`, AA High, the same steps, then `python -I tools/swtor/ingest_capture.py session --id smoke-b --cfg B --set smoke --spots fleet --note "fleet crowd ~N"`.
- [ ] Visit the dummy and foliage spots in either launch and fill the three cards in section 7, including any Deviation.
- [ ] Report: CapFrameX Analysis average and P1 for both captures, the output of both layer checks for each launch, the spot-card details, the G-Sync/VRR state and the power plan.

**Layer checks (run while the game is running, in cmd or PowerShell; Git Bash rewrites the slash options).**

```text
tasklist /m cfx_osd_vklayer.dll /fi "imagename eq swtor.exe"
Get-Process swtor | ForEach-Object { $_.Modules } | Where-Object ModuleName -match 'd3d9|cfx_osd|graphics-hook|renderdoc' | Select-Object ModuleName, FileName
```

Smoke-test outcome, 2026-12-20: see `evidence/smoke-test.md`. The author reported "INFO: No tasks are running which match the specified criteria" for both launches. That line is `tasklist` output; PowerShell cannot print it, so the second (module listing) check counts as not run. `tasklist` prints the same line when the module is absent and when no `swtor.exe` matches the filter, so the check should be repeated with the module listing as well. Run the PowerShell line separately and paste its table.

`d3d9` must appear in the module list in both launches: for A it is the system `d3d9.dll`, for B the DXVK one from the game folder. `cfx_osd`, `graphics-hook` and `renderdoc` must not appear.

**Amended 2026-12-20:** the layer checks above, run from a non-elevated shell, proved nothing, and the layers were in fact loaded in the DXVK runs. See section 2.1 for the findings, the registry fix, the undo and the elevated check, which replace the two checks above. The paragraph below is kept as written.

**What `launch-measure.cmd` proves, and what it does not.** The wrapper sets `DISABLE_CAPFRAMEX_VULKAN_LAYER=1` and `DISABLE_VULKAN_OBS_CAPTURE=1`, but the SWTOR launcher did not pass `ENABLE_VULKAN_RENDERDOC_CAPTURE` through to `swtor.exe` in the BASE-01 sweep. It is therefore unverified whether these two variables reach the game. Running the wrapper is not proof that the layers are off. The two layer checks above are the only proof. If either check shows a layer module in `swtor.exe`, use this fallback, which does not rely on the environment: close OBS fully (including its virtual camera and game-capture hook), close or exit the CapFrameX overlay (Alt+O and no overlay-based capture) and disable the tool's Vulkan layer in its own settings where it has such a switch, then relaunch and check again. This fallback is also unverified until the smoke test runs it. What is known about CapFrameX: its capture service reads present events through PresentMon, which may run out of process. Whether the capture itself needs the `cfx_osd_vklayer` layer is not known. If captures work with the layer absent, say so in the report; if captures fail without it, report that instead and do not decide it here. If a layer cannot be removed, note "layers ON" in the environment record for every run.


## 11. Stock-build verification (BUILD-02)

Purpose: show that a stock build made by the WSL pipeline (`self-v3.2.1-release`, abbreviated Bs) behaves like the official 3.2.1 DLL (`official-3.2.1`, abbreviated B). Fleet spot only, settings as section 4 (in-game AA High, INI `AntiAliasingLevel = 3`; the label "B/C AA" there), conf B in place for every launch (`python -I tools/swtor/swap_dll.py conf B`, once). Section 2.1 (layers disabled at the registry) and section 4.1 (capped measurement, compare on P1) apply unchanged.

Prerequisite: the baseline noise. The pass rule compares against the pooled run-to-run noise of the baseline set (section 8), which has not been measured yet (deferred 2026-12-20). Run the baseline first, or at least its B and C rounds, and write the pooled noise file with `python -I tools/swtor/analyze_captures.py report --set baseline --out <prefix>` (it writes `<prefix>.json`). Without that file the six launches below still produce data, but nobody can say whether a difference is inside the noise; do not invent a figure.

Six launches in alternating pairs, with the game launched from `tools\swtor\launch-measure.cmd` as in section 8:

| Launch | Pair | Cfg | Swap command (author) | Ingest command (after exiting the game) |
| ------ | ---- | --- | --------------------- | --------------------------------------- |
| v01 | 1 | B | `python -I tools/swtor/swap_dll.py use official-3.2.1` | `python -I tools/swtor/ingest_capture.py session --id v01 --cfg B --set build02 --round 1 --spots fleet --note "fleet crowd ~N"` |
| v02 | 1 | Bs | `python -I tools/swtor/swap_dll.py use self-v3.2.1-release` | `python -I tools/swtor/ingest_capture.py session --id v02 --cfg Bs --set build02 --round 1 --spots fleet --note "fleet crowd ~N"` |
| v03 | 2 | Bs | `use self-v3.2.1-release` | `python -I tools/swtor/ingest_capture.py session --id v03 --cfg Bs --set build02 --round 2 --spots fleet --note "fleet crowd ~N"` |
| v04 | 2 | B | `use official-3.2.1` | `python -I tools/swtor/ingest_capture.py session --id v04 --cfg B --set build02 --round 2 --spots fleet --note "fleet crowd ~N"` |
| v05 | 3 | B | `use official-3.2.1` | `python -I tools/swtor/ingest_capture.py session --id v05 --cfg B --set build02 --round 3 --spots fleet --note "fleet crowd ~N"` |
| v06 | 3 | Bs | `use self-v3.2.1-release` | `python -I tools/swtor/ingest_capture.py session --id v06 --cfg Bs --set build02 --round 3 --spots fleet --note "fleet crowd ~N"` |

Every launch starts with a cold DXVK shader cache, because the version string differs between `3.2.1` and `v3.2.1` and a version-string change clears the cache (RESEARCH Pitfall 6). Each launch therefore dwells 120 s at the Fleet pose before F11, which treats both DLLs alike. Then capture 60 s. Run `swap_dll.py status` at the start of each launch: it must show the expected DLL, conf B and no `renderdoc.on` marker. The discard and repeat rules of section 8 apply.

Identification launch v07: `python -I tools/swtor/swap_dll.py use self-v3.2.1-debugoptimized`, launch, no capture, reach the character screen, exit, then `python -I tools/swtor/ingest_capture.py session --id v07 --cfg Bs --set ident`. Check in `swtor_d3d9.log`: `DXVK: v3.2.1` and the `Build:` line. The `Build: x86_64 gcc 13.0.0` expectation comes from the probe DLL's log and is unverified for the stock builds until v02 or v07 is read.

Pass rule: `python -I tools/swtor/analyze_captures.py compare --set build02 --test Bs --ref B --spots fleet --noise <prefix>.json --out <out prefix>` reports whether the Bs/B ratio of average and P1 is within the baseline's pooled noise. Within noise on both, with the expected log lines, means the pipeline adds nothing; the author confirms the reading. Outside noise is not a verdict by itself: look at the three pairs for a trend before calling it a pipeline effect.
