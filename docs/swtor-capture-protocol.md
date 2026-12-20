# SWTOR capture protocol

This is the written procedure behind every baseline and milestone comparison of the SWTOR DXVK fork: where files live, how a measurement session is run, and how the BASE-01 premise check is done. It is reused at every milestone (QA-02), so each step is written to be repeated, not read once. Every "3.0" in FORK-PLAN.md means DXVK 3.2.1 (D-03). Sections 1 to 3 come from plan 01-01; later plans append sections 4 and onward.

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
- Never compare a RenderDoc run, a run with a Vulkan layer loaded, or a cold-cache run with a normal run. Swapping the DLL changes the DXVK version string, which discards the shared shader cache, so the first launch after a swap is cold.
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
