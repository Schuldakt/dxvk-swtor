# Phase 1: Baseline and Stock Build - Research

**Researched:** 2026-12-20
**Domain:** Rendering-baseline measurement (RenderDoc premise check, CapFrameX frame-time capture, driver-profile backup) and a reproducible WSL2 + MinGW-w64 cross-build of unmodified DXVK 3.2.1 with a hash-tracked DLL swap workflow
**Confidence:** MEDIUM-HIGH. Machine, source-tree, log and upstream facts were read this session (HIGH). How RenderDoc, the SWTOR launcher and CapFrameX behave with SWTOR on this machine has not been run and is MEDIUM or LOW.

<user_constraints>

## User Constraints (from CONTEXT.md)

### Locked Decisions

**Already locked by PROJECT.md, REQUIREMENTS.md and ROADMAP.md (not re-discussed)**

- **D-01:** Order within the phase is fixed: BASE-01 premise check, then fps captures, then go/no-go, then toolchain work (plan 01-02 starts only after a "go").
- **D-02:** Configurations are A (native DX9, Profile Inspector 4x MSAA, 16x AF, in-game AA off), B (official DXVK 3.2.1, in-game AA on, `d3d9.samplerAnisotropy = 16`) and C (B plus `d3d9.forceSampleRateShading = True`). Captures are 60 seconds at three spots, at least three interleaved runs each, at 3440x1440 and 180 Hz.
- **D-03:** Every "3.0" in FORK-PLAN.md reads as "3.2.1". OBS, recording and streaming requirements do not apply.
- **D-04:** In-game captures, screenshots and the go/no-go decision are author checkpoints. The agent prepares procedures, configs, scripts and analysis.

**MSAA premise evidence (BASE-01)**

- **D-05:** Primary method is RenderDoc on the official 3.2.1 DLL: one frame capture per AA level, reading each image's sample count.
- **D-06:** If RenderDoc cannot attach through the launcher or fails on the driver's descriptor path, the fallback order is: (1) stock DXVK debug logging for render-target sample counts; (2) RenderDoc workarounds, such as launching `swtor.exe` directly or setting `dxvk.enableDescriptorHeap = False` for the capture run only. The gate stays ahead of all fps captures. Building a DLL early to add logging is not an agreed fallback; if both fallbacks fail, stop and ask the author.
- **D-07:** Check every Anti Aliasing level the in-game menu offers, including Off. Off is the control that shows the method reads sample counts correctly. The output is a table of AA level against target and sample count.
- **D-08:** The gate passes when, at one AA level or more, the main scene colour target and its depth buffer both have more than one sample. A partial result (colour multisampled but depth not, or only a side target multisampled) is not an automatic pass or fail: present it to the author for review before any further work.

**Capture protocol (BASE-03)**

- **D-09:** The capture tool is CapFrameX. The 1%-low definition is the 1st-percentile fps (P1): the frame rate that 99% of frames beat. This tool and definition are used for every later milestone comparison too.
- **D-10:** Measurement runs are uncapped: no frame limiter in the game, the driver or DXVK. V-Sync is off everywhere. G-Sync/VRR stays in the author's normal state and is written in the environment record.
- **D-11:** Configurations B and C run at the in-game AA level that the BASE-01 table shows gives 4 samples, so B is as close to like-for-like with A's forced 4x MSAA as possible. If no level gives exactly 4 samples, use High and note the mismatch in the results.
- **D-12:** Fleet main ring and the foliage spot are fixed-pose captures: a recorded coordinate and camera heading, standing still for 60 seconds. The combat capture is a scripted rotation on an operations training dummy, not a mob pull. Fleet crowd size is noted for each run.

**Evidence and go/no-go record (BASE-02, BASE-04, BASE-05)**

- **D-13:** Small files are committed in the repo under the phase folder in `.planning/`: result summaries and tables, environment records, `client_settings.ini` copies and the go/no-go record. Large raw files (CapFrameX capture files, `.rdc` RenderDoc captures, full-size screenshots, video clips) live in a folder outside the repo and are referenced by path.
- **D-14:** The author saves CapFrameX captures into the evidence folder under an agreed naming scheme (configuration, spot, run number) and reports that they are done. An agent-written script reads the raw files and computes average fps, P1 and run-to-run noise, and writes the tables. The author does not copy numbers by hand.
- **D-15:** FORK-PLAN.md's "B's 1% lows more than about 10% worse than A's" figure is a guide, not a rule. The go/no-go record shows the A/B/C numbers against that guide and against the measured noise, plus the agent's reading of them. The author writes the decision and the reason. A result beyond the guide does not force a "no", and there is no preset hard floor.
- **D-16:** Configuration C evidence is stills at the fixed spots for UI text and foliage, plus one short clip of the reflective floor while strafing, because flicker does not show in a still. The same shots and clip are taken in configuration B for side-by-side comparison. The clip is recorded with whatever capture tool the author already has; this is evidence only and does not revive the dropped OBS requirements.

**Build and DLL swap workflow (BUILD-01 to BUILD-04)**

- **D-17:** The Windows checkout (`C:\Users\Schuldakt\Documents\dxvk-swtor`) stays the place where files are edited and committed. The build runs in a separate clone on WSL's ext4 filesystem that has the Windows repo as a git remote (through `/mnt/c`) and fetches the branch before each build. Builds therefore only ever contain committed code. No hosted remote is used.
- **D-18:** The agent runs the WSL setup and build commands itself from the session (package install, clone, submodule init, builds) and writes the procedure down as it goes, so the documented procedure is one that has worked. Steps that need the author's sudo password are handed to the author.
- **D-19:** DLL swapping is done by an agent-written script that keeps each DLL (official 3.2.1, self-built release, self-built `debugoptimized`) under a clear name with its file hash in a builds folder, copies the chosen one to `retailclient\d3d9.dll`, and prints which one is now active. The author runs the script; the agent does not write into the game folder on its own. The log check then confirms which DLL loaded.
- **D-20:** The upstream 3.2.1 commit is tagged locally as `v3.2.1`, so builds from the `swtor` branch report a version of the form `v3.2.1-N-g<hash>` and are told apart from the official DLL by the commit suffix. Milestone builds later get tags such as `swtor-m0`.

### Claude's Discretion

- Exclusive fullscreen versus windowed for the baseline. FORK-PLAN.md says to test both in Phase 0 and keep the smoother one; the author left the handling to the planner. Whichever is used must be the same across A, B and C and written in the environment record.
- GPU generation was not stated. The environment record (BASE-02) must capture it, along with the descriptor path DXVK logs, before captures are compared.
- `DXVK_HUD` use during runs (research advises HUD-off for measurement runs and HUD-on only for diagnosis), and the exact interleaving order of runs.
- Which scene to stand in for the RenderDoc premise captures, and what files are saved as the BASE-01 evidence.
- Location of the external evidence folder and the builds folder, the file naming scheme, and the layout of the result tables.
- Which foliage area is used (FORK-PLAN.md suggests Alderaan) and the exact dummy rotation, as long as both are written down so later milestones can repeat them.
- Language of the analysis script and the swap script.
- How the "unmodified" stock build is defined given that the `swtor` branch already carries planning-doc commits (the DXVK source tree must be identical to upstream 3.2.1).
- Layout and wording of the rebase checklist (BUILD-05), within the three items REQUIREMENTS.md names: range-diff, keys-unset comparison against the official DLL, Fleet capture.

### Deferred Ideas (OUT OF SCOPE)

None — discussion stayed within phase scope.

</user_constraints>

<phase_requirements>

## Phase Requirements

| ID | Description | Research Support |
| -- | ----------- | ---------------- |
| BASE-01 | Author can state, from evidence, which render targets SWTOR creates as multisampled under each in-game AA level on stock 3.2.1 (hard gate) | RenderDoc 1.47 is not installed (winget `BaldurKarlsson.RenderDoc`, needs admin). RenderDoc's layer hides `VK_EXT_descriptor_heap`, so the capture run uses a different binding model than a normal run. Sample counts are read from `TextureDescription.msSamp` or the Texture Viewer status line. Stock DXVK logs no render-target sample counts at any log level (fallback 1 is not real). AA is stored as `[Renderer] AntiAliasingLevel` (currently 0); menu-label-to-value mapping is unknown and is recorded by the sweep. |
| BASE-02 | Recorded test environment per capture set | RTX 4080 (Ada, compute capability 8.9), driver 621.47, DXVK log line `Binding model: Descriptor heap`. Field-by-field sources are in "Pattern 2". Profile Inspector 3.0.2.2 is installed; `-exportCustomized` writes a `.nip` backup. |
| BASE-03 | 60 s captures, three spots, A/B/C, at least 3 interleaved runs, one tool, one 1%-low definition | CapFrameX 1.9.3.2 is installed with default 20 s capture time and the overlay on; both need changing. P1 is the R-8 quantile of per-frame fps over `MsBetweenPresents` (source read). Latin-square session order, warm-up dwell, pooled-noise method and file naming are specified. |
| BASE-04 | Configuration C screenshots of UI text, a reflective floor and foliage | Spot cards, same shots in B, strafing clip, and a check for the four vertex shaders stock 3.2.1 already rejects (see Pitfall 14). |
| BASE-05 | Recorded go/no-go from the baseline numbers | Template for the record: A/B/C table, ratio versus the D-15 guide with the noise band, agent reading, author decision. With n=3 the P1 noise band can approach the 10% guide, so state "inconclusive" honestly and add runs rather than decide on noise. |
| BUILD-01 | Documented, repeatable WSL2 MinGW-w64 (posix) build | Exact apt line (posix packages only, not the `mingw-w64` metapackage), thread-model check, ext4 clone from `/mnt/c`, submodule init (pins verified reachable), annotated local tag, `package-release.sh v3.2.1-stock ~/dxvk-out --no-package --64-only`. LF line endings are automatic in the clone. |
| BUILD-02 | Self-built unmodified DLL within noise of B at Fleet | "Unmodified" means a build at commit `83247ae0` (tag `v3.2.1`), because the `swtor` base is 3.2.1 plus 11 upstream commits. A DLL swap changes the DXVK version string, which wipes the shared shader cache, so each session needs a warm-up dwell. Decision rule uses the pooled noise from the baseline. |
| BUILD-03 | `debugoptimized` build with symbols by manual `meson setup` | Exact `meson setup` line (build-win64.txt, `--buildtype debugoptimized`, `-Dbuild_id=true`, no `--strip`). The DXVK log header cannot tell it from the release build of the same commit; the hash-tracked swap script is the identifier. |
| BUILD-04 | Swap official and fork builds, confirm which loaded from the log | Official DLL already verified on disk (sha256 `4dfa7553...b3db`). Log lines `DXVK:` and `Build:` separate official (`3.2.1`, `gcc 16.2.0`) from self-built (`v3.2.1`..., `gcc 13.2.0`). Python swap script design and safety checks are given. |
| BUILD-05 | Written rebase checklist | Content outline with commands: upstream tag fetch and signature check, tripwire grep list, `git rebase --onto`, `git range-diff`, submodule pins, rebuild, keys-unset log comparison, Fleet capture, timing. |

</phase_requirements>

## Project Constraints (from CLAUDE.md)

These carry the same authority as the locked decisions above. Research and recommendations below respect them.

- **Build path:** WSL2 Ubuntu + MinGW-w64 cross-compile through upstream's `package-release.sh`. Debugging is by logs and profilers, not a stepping debugger.
- **Compatibility:** with no fork config keys set, behaviour must be identical to upstream. Phase 1 changes no DXVK source, so every Phase 1 build is stock.
- **Process:** Phase 0 gate. No feature code until the baseline is measured and the author makes the go/no-go call. Plan 01-02 starts only after a "go".
- **Maintainability and diff size:** new code goes in new files. Phase 1 adds only scripts and documents (new files). Do not add a `.gitattributes` or edit upstream files; see Pitfall 3.
- **Upstream etiquette (AGENTS.md):** no agent-written pull requests, issues or descriptions; commit messages brief and about why; no `Assisted-by`, `Co-authored-by` or similar trailer naming a tool or model.
- **Foundry workflow:** planning artifacts live under `.planning/`; do not hand-edit Foundry-managed blocks in `CLAUDE.md`.
- **Style:** C++ conventions do not apply to this phase. Scripts follow the repo's 2-space indentation where a language allows it and use LF line endings.
- **Timeline:** hobby pace, a few hours per session, stoppable at any milestone.

## Summary

Phase 1 is a measurement-and-toolchain phase with no C++ changes. Its outputs are procedures, small scripts, evidence records and two stock builds. The research found that most of the open questions can be settled from this machine and the source tree, and it found several facts that change how the plan should be written. The most important ones are listed below, each with its source.

**Findings that change the plan**

1. **The checked-out base is 3.2.1 plus 11 upstream commits, not 3.2.1.** The commit `83247ae0` "[meta] Release 3.2.1" is the 3.2.1 commit. The upstream annotated tag `v3.2.1` (object `d04838865f...`) peels to exactly that commit and is GPG-signed. `swtor` sits on `104cf5c7`, 11 upstream commits later (14 files under `src/`: memory and residency, HUD composition path, a pipeline-handle fix, one profile entry). Submodule pins are identical at both commits. Only a build at the tag is "unmodified 3.2.1". `.planning/` and `CLAUDE.md` are the only paths the planning commits touch. [VERIFIED: `git log`, `git diff --stat 83247ae0 104cf5c7`, `git ls-tree`, `git ls-remote --tags https://github.com/doitsujin/dxvk.git`]
2. **Fallback 1 in D-06 is not real.** Stock 3.2.1 logs no render-target or depth-stencil sample counts at any `DXVK_LOG_LEVEL`. `D3D9DeviceEx::ResetSwapChain` logs width, height, format, auto-depth-stencil format, windowed state and swap effect, but reads `MultiSampleType` about sixty lines further down (line 8965) without logging it. The word "Samples" appears in a log string only in the `D3D9: Cannot create texture` error path. `TRACE()` is defined but has no call sites in `src/d3d9`. See "BASE-01 log evidence" below. [VERIFIED: `src/d3d9/d3d9_device.cpp:8895-8904, 8954-8966`, `src/d3d9/d3d9_common_texture.cpp:59-72`, grep of `Logger::` and `TRACE(`]
3. **The GPU is an RTX 4080 (Ada Lovelace, compute capability 8.9), driver 621.47, and DXVK uses descriptor heaps.** The Blackwell heuristic in `dxvk_device_info.cpp:518-521` does not apply. The exact log line is `info:  Binding model: Descriptor heap`, followed by `Creating sampler descriptor heap (64 kB)` and `Creating resource descriptor heap (8286 kB)`. [VERIFIED: `nvidia-smi`, `swtor_d3d9.log` of 2026-12-20, `src/dxvk/dxvk_device.cpp:882-891`]
4. **RenderDoc through 1.47 does not support `VK_EXT_descriptor_heap`, and its layer hides unsupported extensions from the application.** RenderDoc keeps a static `supportedExtensions[]` list and filters `vkEnumerateDeviceExtensionProperties` to it. That list has `VK_EXT_descriptor_buffer` but no descriptor heap. DXVK will therefore pick descriptor buffer or the legacy model during a capture run, without any config change. 11 of the 50 device extensions DXVK enabled in the 2026-12-20 log are absent from RenderDoc's list. The capture run is therefore never a performance run. [VERIFIED: RenderDoc `v1.x` `vk_core.cpp` lines 1021, 2226-2310, 2659-2661, fetched 2026-12-20; v1.40 to v1.47 release notes]
5. **The official 3.2.1 `x64/d3d9.dll` is already on this machine and hash-verified.** `Downloads\dxvk-3.2.1.tar.gz` matches the GitHub asset digest `18798917...405c`. Its `x64/d3d9.dll` (7,532,544 bytes, sha256 `4dfa75535232d7197e20d03a04e4929883d0c8090338cd3d6a9d611d9bedb3db`) is byte-identical to `retailclient\d3d9.dll.bak`. The official DLL was built with GCC 16.2.0, linker 2.47, and links the UCRT (`api-ms-win-crt-*`). Ubuntu 26.04 offers GCC 13.2.0 and only the msvcrt flavour, so a self-built DLL will never be byte-identical. [VERIFIED: GitHub API, local hashes, PE header parse]
6. **The log identifies the build, and a swap wipes the shader cache.** The official DLL logs `DXVK: 3.2.1` and `Build: x86_64 gcc 16.2.0`. A self-built DLL at the tag logs `DXVK: v3.2.1` and `Build: x86_64 gcc 13.2.0`. `DXVK_VERSION` is stored in the shader-cache header; a mismatch discards the cache by reopening with `Truncate`. Every official-to-self-built swap therefore starts with a cold DXVK shader cache. [VERIFIED: `src/dxvk/dxvk_instance.cpp:26-28`, `src/dxvk/dxvk_shader_cache.cpp:201-217, 155-198`, log]
7. **The local tag must be annotated.** Meson's `vcs_tag` runs `git describe --dirty=+` with no `--tags`. A lightweight tag makes it fail with "No annotated tags can describe", and Meson silently falls back to `3.2.1`, which is the official DLL's own string. Tested in a scratch repository. [VERIFIED: `meson.build:218-222`, experiment]
8. **Ubuntu's `mingw-w64` metapackage installs both thread models, and the default is Windows threads.** Install only `gcc-mingw-w64-x86-64-posix` and `g++-mingw-w64-x86-64-posix`, then verify `Thread model: posix`. The `update-alternatives --config` step in STACK.md may not apply. [VERIFIED: `apt-cache depends`, Debian changelog; install behaviour itself is untested, so the check is mandatory]
9. **Log file and `dxvk.conf` are both working-directory relative, and the evidence says the working directory is `retailclient`.** The log is truncated on every process start, so it must be copied after each session. [VERIFIED: `src/util/log/log.cpp:124-142`, `src/util/config/config.cpp:1750-1760`, log location, `Found config file: dxvk.conf` line]
10. **The game folder is `D:\Star Wars - The Old Republic\swtor\retailclient\`.** It holds both `swtor.exe` (DX9) and `swtor_RC2.exe` (the DX12 client), no active `d3d9.dll`, and two `.bak` files left by the author. `launcher.settings` has `"directxVersion": 9`. [VERIFIED: directory listing, file reads]
11. **Implicit Vulkan layers are registered on this machine and load into every DXVK process.** These are CapFrameX's overlay layer, OBS's hook, and Wallpaper Engine's OBS hook. They only affect B and C, never A. `DISABLE_CAPFRAMEX_VULKAN_LAYER=1` and `DISABLE_VULKAN_OBS_CAPTURE=1` turn them off. [VERIFIED: registry and layer manifests]
12. **CapFrameX defaults would spoil the protocol.** Capture time is 20 s, the in-game overlay is on, and capture goes to `Documents\CapFrameX\Captures`. [VERIFIED: `AppSettings.json`]
13. **The in-game frame limiter is set.** `client_settings.ini` has `MinFrameTime = 4.9999999e-003`, a 200 fps cap, which conflicts with D-10 unless changed. `AntiAliasingLevel = 0` today. [VERIFIED: file read]
14. **Stock 3.2.1 on this machine already logs four `err: CreateShaderModule: Invalid VS float constant index 305` lines.** Some vertex shaders are rejected at creation, which could make B and C draw less than A. [VERIFIED: log and `src/d3d9/d3d9_device.cpp:7945-7951`; visual impact [ASSUMED]]
15. **The swap script is a dependency of plan 01-01, not only 01-02.** Switching between A (no `d3d9.dll`), B (official DLL, anisotropy-only conf) and C (plus sample-rate shading) between sessions needs it.

**Primary recommendation:** Run Phase 1 in this order: install RenderDoc and settle BASE-01 first; build the swap and ingest scripts and set CapFrameX before any fps capture; run nine Latin-square sessions (three rounds of A, B, C) with a warm-up dwell; write the go/no-go; then build at tag `v3.2.1` in a WSL ext4 clone with posix MinGW, and compare it with the official DLL at Fleet using the baseline's pooled noise. Treat the 3.2.1-plus-11 base as an explicit author decision before Phase 2.

## Recommendations for Claude's Discretion Items

| Item | Recommendation | Why |
| ---- | -------------- | --- |
| Fullscreen versus windowed | Use SWTOR's current borderless mode for A, B and C: `FullScreen = true`, `D3DFullScreen = false`; DXVK logs `Windowed: true`. Write both the INI values and the log line in the environment record, and report CapFrameX `PresentMode` per run. Do not run an exclusive-mode comparison in Phase 1; STUT-02 already tests "fullscreen mode" one setting at a time. An optional side probe is one Fleet run each of A and B in exclusive mode. | It is the author's daily state and the only DXVK log on disk. DXVK's exclusive-fullscreen emulation is a separate variable. Record the deviation from FORK-PLAN's "test both in Phase 0" in the go/no-go record. [VERIFIED: INI, log] |
| GPU generation | Recorded: RTX 4080, AD103 Ada, compute capability 8.9, driver 621.47, `Binding model: Descriptor heap`. Re-read all three into each environment record from `nvidia-smi` and the DXVK log. | Settles the STATE.md concern. [VERIFIED: `nvidia-smi`, log] |
| `DXVK_HUD` | Off for every measurement run: `DXVK_HUD` unset and no `dxvk.hud` line in `dxvk.conf`. Diagnosis runs with the HUD on are separate, labelled `hud=on`, and never enter the baseline tables. | The HUD is drawn by DXVK; native A has none. [CITED: README HUD section; `dxvk.hud` key in `src/dxvk/dxvk_options.cpp:21`] |
| Interleaving order | Three rounds as a Latin square, one game launch per cell: round 1 A,B,C; round 2 B,C,A; round 3 C,A,B. Inside each launch capture the three spots in one fixed order, with a 60 s dwell before each F11 press. | Balances order and drift. Detail in "Pattern 3". |
| RenderDoc scene and BASE-01 evidence | Stand at the Fleet main-ring pose of BASE-03 with the UI visible. One capture per AA level including Off. Save per level: the `.rdc`, the `msSamp` listing, a Texture Viewer screenshot of the main colour and depth targets, the `client_settings.ini` copy, and the DXVK log of that run. Commit only the summary table. | Fleet shows both scene and UI targets. |
| Evidence and builds folders, naming | Root `D:\dxvk-swtor-data\` (622 GB free on D:, outside the repo and outside the game folder). Subfolders `evidence\phase01\` and `builds\`. Capture names `<cfg>_<spot>_r<NN>__<original CapFrameX name>`. Layout in "Recommended file layout". | Large raw files stay out of git (D-13). |
| Foliage area and dummy rotation | Alderaan, as FORK-PLAN suggests. The author picks a spot that is quick to reach, with foliage over at least half the view, and writes a spot card. The dummy rotation is written as an ordered ability list repeated at a fixed cadence for 60 s with the same character and gear. Both go in `docs/swtor-capture-protocol.md`. | The author knows the game; the plan must force the write-down, not the choice. |
| Script language | Python 3 standard library only, run as `python -I script.py`, for analysis, ingest, environment record and swap. Bash for WSL build steps. | Python 3.14.6 is installed; one language avoids PowerShell execution-policy and encoding issues. |
| "Unmodified" definition | A build is unmodified 3.2.1 only if all five hold: (1) built from commit `83247ae0`; (2) `git describe --dirty=+` prints exactly `v3.2.1`; (3) `git status --porcelain` is empty; (4) `git submodule status` shows no `+`, `-` or `U`; (5) built by `package-release.sh` with no extra Meson options (release only). A build from the `swtor` tip is a separate artefact, "base build", never called stock 3.2.1. | The `swtor` tip carries 11 upstream commits. |
| Rebase checklist layout | `docs/swtor-rebase-checklist.md`: numbered steps, each with a command and an expected result, a tripwire grep list, a time-box line, and a log table to append per rebase. Outline in "Pattern 6". | Satisfies BUILD-05 and QA-05's one-hour target. |

## Architectural Responsibility Map

The web-tier map does not fit this phase; these tiers do.

| Capability | Primary tier | Secondary tier | Rationale |
| ---------- | ------------ | -------------- | --------- |
| AA sweep and RenderDoc frame captures | Author in-game | Agent Windows host | Needs the game, the GPU and the launcher. |
| Mapping AA menu label to INI value | Author in-game | Agent Windows host | Author changes one setting and exits; agent diffs the INI copies. |
| 60 s fps captures, screenshots, strafing clip | Author in-game | Evidence folder | D-04. |
| Install RenderDoc (admin once), `sudo apt install` | Author | Agent WSL2 (verification) | Elevation and sudo password. |
| Ingest, rename, hash captures; record session metadata | Agent Windows host | Evidence folder | Removes hand-copying. |
| Frame-time analysis, noise, ratio tables | Agent Windows host (Python) | Repo (committed summaries) | D-14. |
| Environment record | Agent Windows host | Author (G-Sync screenshots) | Most fields are readable by script. |
| Driver profile backup | Agent Windows host (`-exportCustomized`) | Author (UI export) | Output goes to the evidence folder. |
| Clone, tag, build, hash | Agent WSL2 | Windows repo (tag lives there) | D-17, D-18. |
| DLL storage and manifest | Builds folder | Agent Windows host | D-19. |
| DLL swap into the game folder | Author runs the script | Game folder | The agent must not write there on its own. |
| Log-based identification | Agent Windows host reads the log | Game folder (log source) | Log is written by the process in `retailclient`. |
| Go/no-go decision | Author | Agent (numbers and reading) | D-15. |
| Rebase checklist | Agent (document) | Author (runs it later) | BUILD-05. |

## Standard Stack

### Core

| Tool | Version | Purpose | Why standard |
| ---- | ------- | ------- | ------------ |
| RenderDoc | 1.47 (2026-10-31); not installed | BASE-01 sample counts | D-05. Reads `TextureDescription.msSamp`. |
| CapFrameX | 1.9.3 released 2026-12-15; 1.9.3.2 installed; bundles `CX-PresentMon-2.6.1-x64.exe` | Frame-time capture and P1 | D-09. |
| NVIDIA Profile Inspector | 3.0.2.2 installed (3.0.2.3 pre-release exists) | Configuration A, `.nip` backup | Author's current tool. |
| DXVK official release | 3.2.1, asset sha256 `18798917339c189a6b310f7f72a52fb85bbffc3b2c947b7934b5d271e522405c` | B and C, comparison DLL | Release published 2026-12-08T13:38:35Z. |
| WSL2 Ubuntu | 26.04.1 LTS "resolute", WSL 3.0.5.0, kernel 6.18.58.1, 16 CPUs, 31 GiB, 948 GB free ext4 | Build host | Already present. |
| MinGW-w64 GCC, posix | 13.2.0 (`gcc/g++-mingw-w64-x86-64-posix 13.2.0-6ubuntu1+26.1`) | Cross-compiler | README requires 10.0 or newer with threads. |
| Meson | 1.10.1 (floor 0.58 in root, 1.0 in dxbc-spirv, 0.60 in libdisplay-info) | Build system | All floors cleared. |
| Ninja, glslang-tools, hwdata, pkg-config | 1.13.2, 16.2.0, 0.394, 2.5.1 | Backend, shader compiler, PNP ids, Meson dependency lookup | Upstream CI installs the same set. |
| Python (stdlib only) | 3.14.6 on Windows, 3.14.3 in WSL | Scripts | Already installed. |
| Git | 2.54.0 Windows, 2.53.0 WSL | Clone, tag, describe | Installed. |

### Supporting

| Tool | Version | Purpose | When to use |
| ---- | ------- | ------- | ----------- |
| Vulkan SDK | 1.4.350.0 (installed) | `VK_LAYER_LUNARG_api_dump` (explicit layer, registered) | Only if both D-06 fallbacks fail and the author approves. |
| llvm-mingw (UCRT, clang) | 20260908 (used by upstream CI for arm64x) | Fallback toolchain | Only if GCC 13.2.0 cannot compile 3.2.1. |
| `nvidia-smi` | driver 621.47 | GPU, driver, compute capability | Environment record. |
| `winget` | installed | RenderDoc install, `winget list` for versions | Install and audit. |
| `tasklist` / `Get-Process` modules | Windows | Show which `d3d9.dll` and layer DLLs a running `swtor.exe` loaded | Runtime check independent of the log. |

### Alternatives Considered

| Instead of | Could use | Tradeoff |
| ---------- | --------- | -------- |
| Build at the tag only | Also build the `swtor` tip ("base build") | One extra build and hash, no extra capture sessions. Needed later for CFG-01. Recommended as optional. |
| RenderDoc | Nsight Graphics 2026.2 | Supports descriptor heaps but requires a beta Vulkan driver per NVIDIA's notes; not installed. Not recommended. |
| RenderDoc | Vulkan `api_dump` layer | Logs every call including `vkCreateImage` `samples`, but output is huge. Last resort, needs author approval (outside D-06). |
| Python scripts | PowerShell scripts | PowerShell 5.1 and 7.7.1 are present, but encoding and execution-policy friction; no benefit. |
| `package-release.sh` for release | Manual `meson setup` | The script is the documented path and matches the official packaging (strip on). Keep the script for release. |
| Ubuntu MinGW | MSYS2 UCRT64 on Windows | Closer to the official toolchain, but CLAUDE.md fixes WSL2. Mention only as a last resort. |

### Installation

```bash
# WSL (author, needs the sudo password). git and python3 are already installed.
sudo apt update
sudo apt install meson ninja-build glslang-tools hwdata pkg-config \
  gcc-mingw-w64-x86-64-posix g++-mingw-w64-x86-64-posix
# Do NOT install the mingw-w64 metapackage: it installs the win32 and posix variants of both
# architectures, and the default is Windows threads.
```

```powershell
# Windows (author; one UAC prompt, also registers the RenderDoc Vulkan layer)
winget install --id BaldurKarlsson.RenderDoc -e
```

**Version verification (done this session):** RenderDoc 1.47.0 is the winget candidate and the latest GitHub release (2026-10-31). CapFrameX 1.9.3 is the latest GitHub release (2026-12-15) and 1.9.3.2 is installed. Profile Inspector 3.0.2.2 is installed. The apt candidates above were read from the distro's package lists, last refreshed 2026-12-12 and 2026-12-13.

## Package Legitimacy Audit

The `foundry-tools query package-legitimacy` seam is not available on this install, so each item was audited by tying it to its official source. Phase 1 installs only Ubuntu archive packages inside WSL2 and well-known Windows tools. Nothing was flagged SLOP or SUS, and nothing is removed.

| Package | Registry | Age | Adoption | Source repo | Verdict | Disposition |
| ------- | -------- | --- | -------- | ----------- | ------- | ----------- |
| meson 1.10.1-1ubuntu2, ninja-build 1.13.2-1, glslang-tools 16.2.0-2, gcc/g++-mingw-w64-x86-64-posix 13.2.0-6ubuntu1+26.1, binutils-mingw-w64-x86-64, mingw-w64-x86-64-dev 13.0.0-2ubuntu1 | Ubuntu archive `resolute/universe` | Long-lived projects | Standard | mesonbuild/meson, ninja-build/ninja, KhronosGroup/glslang, mingw-w64.org | OK (manual) | Approved. apt verifies `/usr/share/keyrings/ubuntu-archive-keyring.gpg`. `universe` is community-maintained, still the official archive. |
| hwdata 0.394-1build1, pkg-config 2.5.1-4 | Ubuntu archive `resolute/main` and transitional | Long-lived | Standard | vcrhonek/hwdata, pkgconf | OK (manual) | Approved |
| git 2.53.0 (installed), python3 3.14.3 (installed) | Ubuntu archive | n/a | Standard | git/git, python/cpython | OK | Already installed |
| RenderDoc 1.47.0 | winget `BaldurKarlsson.RenderDoc`; renderdoc.org | Since 2012 | Very widely used | github.com/baldurk/renderdoc | OK (manual) | Approved. Release notes say the Windows signing key changed in v1.42 and v1.44; winget checks the installer hash. Needs one UAC prompt. |
| CapFrameX 1.9.3.2 | github.com/CXWorld/CapFrameX releases; installed | Years | Widely used | CXWorld/CapFrameX | OK (manual) | Already installed. Release notes: Certum-signed, `SHA256SUMS.txt` published. |
| NVIDIA Profile Inspector 3.0.2.2 | winget `Orbmu2k.nvidiaProfileInspector`; installed | Years | Widely used | Orbmu2k/nvidiaProfileInspector | OK (manual) | Already installed. 3.0.2.3 is flagged pre-release; do not upgrade mid-phase. |
| DXVK 3.2.1 official release | github.com/doitsujin/dxvk | Upstream | Reference implementation | doitsujin/dxvk, tag `v3.2.1` GPG-signed by Philip Rebohle (key `C8CC613427A31C99`) | OK | Approved. Tarball sha256 matches the GitHub asset digest. |
| DXVK submodules, five pinned commits | GitHub | Upstream | Required | KhronosGroup/Vulkan-Headers (`vulkan-sdk-1.4.363`), KhronosGroup/SPIRV-Headers (`vulkan-sdk-1.4.341`), doitsujin/dxbc-spirv (`main`), doitsujin/libdisplay-info (`dxvk`), Joshua-Ashton/mingw-directx-headers (`main`) | OK | Approved. All five pinned SHAs were found on named refs at those repositories. |
| llvm-mingw 20260908 | github.com/mstorsjo/llvm-mingw | Upstream CI uses it | Widely used | mstorsjo/llvm-mingw | OK (manual) | Fallback only; not installed |
| Vulkan SDK 1.4.350.0 (`api_dump`) | LunarG; installed | n/a | Standard | KhronosGroup / LunarG | OK | Last-resort tool only |

**Packages removed due to SLOP verdict:** none
**Packages flagged SUS:** none

## Architecture Patterns

### Evidence and build flow

```
AUTHOR IN-GAME (Windows, RTX 4080)           AGENT, WINDOWS HOST (Python, git)            AGENT, WSL2 (Ubuntu 26.04, ext4)
---------------------------------            --------------------------------             ---------------------------------
RenderDoc sweep: Off + each AA level         ingest_capture.py: rename + hash + sidecar   ~/dxvk-swtor-build (git clone of the
   .rdc, msSamp listing, INI copy, log  --->  base01 table (committed)                     Windows repo through /mnt/c)
                                             analyze_captures.py: avg, P1 (R-8), noise      git checkout --detach v3.2.1
CapFrameX 60 s captures (F11), 9 sessions    results.md / results.csv  --->  go-no-go.md    git submodule update --init --recursive
   A: no d3d9.dll in retailclient              (author writes the decision)                 package-release.sh -> x64/d3d9.dll
   B: official DLL + conf B   <-- swap_dll.py (author runs)                                meson setup debugoptimized
   C: official DLL + conf C                  builds folder: manifest.json + DLLs  <--------  copy out, sha256, build-info.json
         |                                                                                       
         v
  D:\Star Wars - The Old Republic\swtor\retailclient\   d3d9.dll  dxvk.conf  swtor_d3d9.log
         \__ after every session: copy log + client_settings.ini into the evidence folder (next launch truncates the log)
```

### Recommended file layout

```
Repo (committed, small files only)
  .planning/phases/01-baseline-and-stock-build/
    evidence/
      base01-msaa-premise.md          AA level x target x samples, method, verdict (D-07, D-08)
      env-<set>.md / env-<set>.json   environment records (BASE-02)
      results-<set>.md / .csv         per-run, per-group, noise and ratio tables
      client_settings/<session>.ini   INI copies (no account data in this file; verified)
      go-no-go.md                     BASE-05
      build-record.md                 commit, describe, submodule pins, compiler, hashes (BUILD-01..03)
  docs/
    swtor-capture-protocol.md         reused every milestone (QA-02)
    swtor-build.md                    the commands that actually ran (BUILD-01, BUILD-03)
    swtor-rebase-checklist.md         BUILD-05
  tools/swtor/                        new top-level folder, new files only
    analyze_captures.py  ingest_capture.py  env_record.py  swap_dll.py   (Python, stdlib)
    build_stock.sh  build_debug.sh                                         (bash, run with `bash`)

Outside the repo (D:\dxvk-swtor-data\)
  evidence\phase01\
    base01\      aa-<label>.rdc, aa-<label>_textures.txt, aa-<label>_*.png, copies of INI and log
    captures\inbox\            CapFrameX writes here; ingest moves files out
    captures\<cfg>_<spot>_r<NN>__<original name>.json   + <cfg>_<spot>_r<NN>.meta.json
    sessions\<date>_s<NN>_<cfg>\  swtor_d3d9.log, client_settings.ini, env.json, swap-status.txt, screenshots
    screenshots\ clips\ nip\
  builds\
    manifest.json
    official-3.2.1\d3d9.dll                    sha256 4dfa7553...b3db
    self-v3.2.1-release\d3d9.dll + build-info.json
    self-v3.2.1-debugoptimized\d3d9.dll + build-info.json
    conf\B.conf  C.conf  R.conf

WSL: ~/dxvk-swtor-build (clone)   ~/dxvk-out/ (build output, never inside the clone)
```

New scripts live under `tools/swtor/`, not under the phase folder, because QA-02 repeats the baseline captures at every milestone and the phase folder is archived when the milestone closes. [ASSUMED: archive behaviour taken from the `foundry:cleanup` description]

### Pattern 1: BASE-01 premise check

**What:** One RenderDoc frame capture of the official 3.2.1 DLL per AA level, at the Fleet pose, reading each image's sample count.

**BASE-01 log evidence (what stock DXVK logs).** Reading `src/d3d9` and `src/dxvk` shows:

- `info: D3D9DeviceEx::ResetSwapChain:` followed by `- Width`, `- Height`, `- Format`, `- Auto Depth Stencil`, `^ Format`, `- Windowed`, `- Swap effect`. No sample count. [VERIFIED: `d3d9_device.cpp:8895-8904`]
- `err: D3D9: Cannot create texture: ... Samples: N` appears only when image creation fails. [VERIFIED: `d3d9_common_texture.cpp:59-72`]
- `warn: D3D9DeviceEx::SetRenderState: Transparency supersampling (SSAA) is unsupported` appears only if the game sets the NVIDIA SSAA render state. That is a useful side signal, not a sample count. [VERIFIED: `d3d9_device.cpp:2673`]
- The NVIDIA alpha-to-coverage FOURCC set through `D3DRS_ADAPTIVETESS_Y` is handled silently (`d3d9_device.cpp:2649-2653`), so the log cannot show whether SWTOR already enables alpha-to-coverage; that is a Phase 3 question. [VERIFIED: source]
- The only `Logger::debug` lines in `src/d3d9` are D3D11-interop descriptor dumps, `Compiling shader <name>` and shader-validator messages. `TRACE()` has no call sites outside its own header. No HUD item shows MSAA. [VERIFIED: grep]

So fallback 1 yields nothing about sample counts. If RenderDoc fails, the agreed fallback 2 comes next, then the author is asked. Two options to put to the author at that point, neither agreed in D-06: the Vulkan SDK `api_dump` layer (`VK_INSTANCE_LAYERS=VK_LAYER_LUNARG_api_dump`, registered here, logs `vkCreateImage` `samples` but also every other call), or a temporary logging DLL after the toolchain exists.

**Attach routes, in the order to try:**

1. **Layer route (nothing injected into the launcher).** RenderDoc's Vulkan support is a registered implicit layer enabled by an environment variable; the installer registers it. The variable is `ENABLE_VULKAN_RENDERDOC_CAPTURE=1` and the layer is `VK_LAYER_RENDERDOC_Capture`. Start the launcher from a prompt with that variable set (plus the layer-disable variables in "Code Examples"), then use `File > Attach to Running Instance` in RenderDoc once `swtor.exe` is at the character screen. Needs the launcher to pass its environment to `swtor.exe` [ASSUMED]. DXVK itself also reads `ENABLE_VULKAN_RENDERDOC_CAPTURE` and turns on debug names, logging `warn: Debug Utils are enabled. May affect performance.` [CITED: renderdoc.org/docs/behind_scenes/vulkan_support.html; VERIFIED: `renderdoc/driver/vulkan/CMakeLists.txt:118-119`, `dxvk_instance.cpp:170-187`]
2. **Launch Application with Capture Child Processes.** Executable `launcher.exe`, working directory the game root, enable Capture Child Processes (off by default), then double-click the `swtor.exe` entry in the child list. The launcher is a Chromium Embedded app (`libcef.dll`, `vk_swiftshader.dll`, ANGLE libraries), so many helper processes will appear and may be disturbed [ASSUMED]. [CITED: renderdoc.org/docs/window/capture_attach.html]
3. **Direct launch of `swtor.exe`.** Read the exact command line from a normal launch with `Get-CimInstance Win32_Process -Filter "Name='swtor.exe'" | Select-Object CommandLine,ParentProcessId` and reuse it. Whether the game accepts a direct start without the launcher is unverified. [ASSUMED]
4. **Do not use RenderDoc's global process hook:** it works through `AppInit_DLLs` and requires Secure Boot to be off. [CITED: same capture-dialog page]

**What to expect in the DXVK log of a capture run:** `Binding model: Descriptor buffer` or `Legacy` instead of `Descriptor heap`, a shorter `Enabled extensions:` list, and the debug-utils warning. If the capture misbehaves, add `dxvk.enableDescriptorHeap = False` and `dxvk.enableDescriptorBuffer = False` through `conf\R.conf` (D-06 workaround; option names verified in `src/dxvk/dxvk_options.cpp:10-11`). RenderDoc already hides the heap extension, so this is belt and braces.

**Reading the sample count.** In the Texture Viewer, the status line below the image shows name, dimensions, mips, MSAA sample count and quality when applicable, and format; multisampled textures get a subresource selector for one sample or the resolved image. [CITED: renderdoc.org/docs/window/texture_viewer.html] For a repeatable table, run the snippet in "Code Examples" in `Window > Python Shell`: `TextureDescription.msSamp` (at least 1) and `creationFlags` (`TextureCategory.ColorTarget` / `DepthTarget`) are documented. [CITED: renderdoc.org/docs/python_api/renderdoc/resources.html; the snippet itself is untested]

**Telling the main scene target from side targets.** The main colour target is the 3440x1440 colour image bound for the most draws, and it is the source of the last resolve or blit before `vkQueuePresentKHR`. Its depth buffer is the 3440x1440 depth image bound with it; DXVK logs `VK_FORMAT_D16_UNORM_S8_UINT -> VK_FORMAT_D24_UNORM_S8_UINT`, so expect a D24S8 depth. Side targets are smaller or depth-only: shadow maps (the INI has `ShadowMapResolution = 2048`, `ShadowMapNumCascades = 8`), screen-space ambient occlusion, and bloom. [VERIFIED: log, INI; target identification heuristics ASSUMED]

**Table to commit** (`evidence/base01-msaa-premise.md`): menu label, INI `AntiAliasingLevel` value, main colour (format, size, samples), main depth (format, size, samples), other multisampled targets, where the resolve happens if visible, binding model of the run, verdict (pass, partial, fail per D-08). Choose B and C's level from this table by D-11.

### Pattern 2: Environment record (BASE-02), field by field

| Field | Read from | Observed 2026-12-20 |
| ----- | --------- | ------------------- |
| NVIDIA driver | `nvidia-smi --query-gpu=driver_version`; log `Driver : NVIDIA 621.47.0`; CapFrameX `Info.GPUDriverVersion` | 621.47 |
| GPU and generation | `nvidia-smi --query-gpu=name,compute_cap`; log `Found device:` | RTX 4080, 8.9 (Ada) |
| Descriptor path | log `Binding model:` | Descriptor heap |
| DXVK and build identity | log `DXVK:`, `Build:` | `3.2.1`, `x86_64 gcc 16.2.0` |
| Effective config | log `Found config file: dxvk.conf`, then `Effective configuration:` and indented `key = value` lines | earlier C run: `d3d9.forceSampleRateShading = true`, `d3d9.samplerAnisotropy = 16` |
| Present path | log `Presenter: Actual swapchain properties:` | `VK_PRESENT_MODE_IMMEDIATE_KHR`, 3440x1440, 3 images, 180.0 Hz |
| Fullscreen mode | INI `FullScreen`, `D3DFullScreen`; log `Windowed:` | `true`, `false`; `Windowed: true` |
| Client and renderer | log `Game:`; `launcher.settings` key `directxVersion` only (the file also holds the login name, never copy it) | `swtor.exe`, 9 |
| In-game settings | `%LOCALAPPDATA%\SWTOR\swtor\settings\client_settings.ini` copy, plus screenshots of the Graphics pages for settings not stored there (for example Visible Character Limit) | `AntiAliasingLevel = 0` |
| In-game limiter | INI `MinFrameTime` | `0.005` = 200 fps, must be unlimited |
| Driver profile backup | `nvidiaProfileInspector.exe -exportCustomized` (timestamped `.nip` next to the exe, all customized profiles) or UI Export of the SWTOR profile | author's profile, contents unread |
| G-Sync and VRR | NVIDIA App or Control Panel G-SYNC page (screenshot), monitor OSD, Windows `HKCU\Software\Microsoft\DirectX\UserGpuPreferences\DirectXUserGlobalSettings`, CapFrameX `PresentMode` and `AllowsTearing` | `VRROptimizeEnable=0;`; G-SYNC state not readable by script |
| HAGS, Resizable BAR, Game Mode | CapFrameX capture `Info.HAGS`, `ResizableBar`, `WinGameMode` | read at first capture |
| Implicit Vulkan layers | registry `...\Khronos\Vulkan\ImplicitLayers`; `tasklist /m` on the running `swtor.exe` | CapFrameX and OBS and Wallpaper Engine hooks (always loaded unless disabled); Steam overlay (needs `ENABLE_VK_LAYER_VALVE_steam_overlay_1`) and Steam Fossilize (manifest not read) |
| Environment variables | `DXVK_*`, `VK_*`, `ENABLE_*`, `DISABLE_*` in the shell that started the launcher | none persistent in the user or system environment (only `VULKAN_SDK` and `VK_SDK_PATH`); shell-level variables are not visible from here |
| Active DLL and conf | `swap_dll.py status` (name, sha256, size) | none active today |
| Tools | CapFrameX 1.9.3.2 with CX-PresentMon 2.6.1, Profile Inspector 3.0.2.2, RenderDoc 1.47 | |
| Windows | build 10.0.26300; a virtual display adapter ("SudoMaker Virtual Display Adapter") is also installed | note it; confirm it is not the primary display |

### Pattern 3: Capture protocol (BASE-03, BASE-04)

**Set once, verify every session.** CapFrameX settings: `CaptureTime = 60`, `CaptureDelay = 0`, hotkey `F11`, capture folder `D:\dxvk-swtor-data\evidence\phase01\captures\inbox`, overlay off (`IsOverlayActive = false`, toggle `Alt+O`), `UseDisplayChangeMetrics = false` (so metrics use `MsBetweenPresents`, which is what the script reproduces), confirm the process shown is `swtor.exe`, not `launcher.exe`. Game: same character and gear, in-game frame limiter unlimited, V-Sync off, graphics settings per the FORK-PLAN table, AA label from D-11 (B and C) or Off (A). Driver profile: no frame limiter, no forced V-Sync; verify in Profile Inspector with the "Modified only" filter and keep the `.nip`.

**Hygiene.** One capture tool only. Close OBS, the NVIDIA overlay and Instant Replay, Discord overlay and RGB software. Start the launcher from `launch-measure.cmd` for DXVK sessions so the CapFrameX and OBS Vulkan layers are off and `DXVK_HUD` is empty; confirm with `tasklist /m cfx_osd_vklayer.dll` that the layer is absent from `swtor.exe`. Same power plan throughout. If the launcher does not pass the environment on [ASSUMED], leave the layers on, say so in the record, and keep the overlay off.

**Session plan (Latin square, one game launch per cell):**

| Round | Order | Spots per launch |
| ----- | ----- | ---------------- |
| 1 | A, B, C | Fleet ring, combat dummy, foliage (fix the order once, keep it) |
| 2 | B, C, A | same |
| 3 | C, A, B | same |

Nine launches give three runs per configuration and spot. In each launch: log in; stand at the spot; wait 60 s (this absorbs streaming and first-use compilation, which is the cold-versus-warm confound); press F11; stand still (or run the written rotation) for 60 s; note the visible crowd at Fleet; take the reference screenshot; move on. After the last spot, exit the game, run `ingest_capture.py` for each new JSON, then copy `swtor_d3d9.log` and `client_settings.ini` into `sessions\`. Discard and repeat any capture shorter than 59.5 s or with a crash, hitch from outside the game, or wrong process. Estimated in-game time is three to four hours across two evenings [ASSUMED].

**BASE-04 stills.** In C and in B at the same poses: UI text, reflective floor, foliage; plus one clip strafing across the reflective floor in each. Look in the stills for missing geometry in B and C compared with A, because of the four rejected vertex shaders in Pitfall 14.

**Noise and decisions.** Metric per run: average fps (frames x 1000 / sum of ms) and P1 (R-8 quantile of 1000/ms at tau 0.01). Per group (configuration, spot): mean, SD, range, relative SD. Pooled relative SD per metric: `s_p = sqrt( sum((n_g - 1) * cv_g^2) / sum(n_g - 1) )` over all groups, with `df = sum(n_g - 1)`. Two-sided 95% band for a difference of two group means with `n1` and `n2` runs: `t(df) * s_p * sqrt(1/n1 + 1/n2)`. "Within noise" means the ratio of means differs from 1 by no more than that band. Report A versus B and B versus C against the D-15 guide (P1 ratio 0.90) and say "inconclusive" when the band straddles it. Worked estimate: with nine groups of three runs, `df = 18`, `t = 2.10`; a P1 relative SD of 4% gives a band of about 6.9%, close to the 10% guide, so add runs at the spot that is inconclusive. Also print per-round ratios so drift is visible, and the dominant `PresentMode` per run so native D3D9 and Vulkan are not silently mixed. [t table in "Code Examples"; the 4% relative SD is an assumption until measured]

**Smoke test before the nine launches.** One 20 s capture each on A and on the official DLL. Accept only if `Runs[0].CaptureData.MsBetweenPresents` has thousands of entries, the process is `swtor.exe`, and `PresentMon` reports a sensible present mode. Compare the script's average and P1 with CapFrameX's Analysis tab for one file; they must agree to the displayed decimal (CapFrameX rounds half away from zero to `FpsValuesRoundingDigits = 1`). [PresentMon tracks Vulkan applications, but with less instrumentation when the runtime is "Other": CITED github.com/GameTechDev/PresentMon; capture of SWTOR itself unverified]

### Pattern 4: Build and swap workflow (BUILD-01 to BUILD-04)

1. **Author, once:** the apt line above. **Agent, then:** verify with `x86_64-w64-mingw32-g++ -v` that it reports `Thread model: posix` and `gcc version 13.2.0`. If it says `win32`, run `update-alternatives --display x86_64-w64-mingw32-g++`, and if alternatives exist set the posix one; if they do not, install only the `-posix` packages. Mandatory because the thread-model behaviour was read from changelogs, not run.
2. **Tag, in the Windows repo (a repository change, so the plan names it as a step the author approves):** `git tag -a v3.2.1 83247ae0 -m "DXVK 3.2.1 release commit, local marker"`. Annotated, because of finding 7. The signed upstream tag will replace it later when upstream is fetched (same commit).
3. **Clone in WSL ext4:** `git clone /mnt/c/Users/<user>/Documents/dxvk-swtor ~/dxvk-swtor-build`. Tested: `git ls-remote` on that path works from WSL without a `safe.directory` entry; add one only if git complains. Then `git checkout --detach v3.2.1` and `git submodule update --init --recursive` (network to GitHub is reachable from WSL).
4. **Pre-build checks, all must pass:** `git describe --dirty=+` prints `v3.2.1`; `git status --porcelain` empty; `git submodule status` has no `+`, `-` or `U`; `grep -c $'\r' package-release.sh` prints 0 (the Windows checkout has CRLF in `.sh` files, the clone does not, because the index stores LF; no `.gitattributes` is needed).
5. **Release build:** `bash ./package-release.sh v3.2.1-stock ~/dxvk-out --no-package --64-only`. Output: `~/dxvk-out/dxvk-v3.2.1-stock/x64/d3d9.dll`. `--no-package` keeps `--strip` on, matching the official packaging; `--dev-build` would skip the strip and is for iteration only. The script refuses to run if the output folder exists, so each build needs a new version name.
6. **debugoptimized build** (the script hard-codes `--buildtype release`): the `meson setup` line in "Code Examples", then `meson install --skip-subprojects`. DWARF-4 symbols stay in the PE (`meson.build:83-87`, long section names kept for debug builds, `-Dbuild_id=true`).
7. **Record** `build-info.json` next to each DLL: commit, describe output, submodule SHAs, `x86_64-w64-mingw32-g++ -dumpversion`, `meson --version`, exact command, sha256, size, UTC time. Copy DLLs to the Windows builds folder and update `manifest.json`.
8. **Optional base build:** the same steps from `origin/swtor`, named `self-base-release`, labelled "upstream master 104cf5c7, not 3.2.1". No capture sessions in Phase 1; it feeds CFG-01 in Phase 2.

**What "matches the official release" can mean.** Same source commit and same Meson options; same exports (17 named: `Direct3DCreate9`, `Direct3DCreate9Ex`, `Direct3DCreate9On12`, `D3DPERF_*`, `DebugSetLevel`, ...); same log header apart from the `DXVK:` and `Build:` lines; same `Binding model` and extension list on this GPU; Fleet performance within the pooled noise. It cannot mean identical bytes: the official file has GCC 16.2.0, linker 2.47, a build time of 2026-12-08T13:36:43Z and imports the UCRT (`api-ms-win-crt-*`), whereas Ubuntu's GCC 13.2.0 links `msvcrt.dll` and no UCRT compiler is in the archive. Size and section sizes will differ somewhat. [VERIFIED: PE header parse of the official DLL, `apt-cache`; the msvcrt import of the self-built DLL is an expectation]

**Which DLL loaded, from the log.**

| DLL | `DXVK:` line | `Build:` line | Note |
| --- | ------------ | ------------- | ---- |
| Official 3.2.1 | `3.2.1` | `x86_64 gcc 16.2.0` | seen in the 2026-12-20 log |
| Self-built at tag, release | `v3.2.1` | `x86_64 gcc 13.2.0` | expected from apt candidate |
| Self-built at tag, debugoptimized | `v3.2.1` | `x86_64 gcc 13.2.0` | not distinguishable from release by the log |
| Self-built from `swtor` tip | `v3.2.1-N-g<hash>` (N is 19 today and grows with every commit) | `x86_64 gcc 13.2.0` | distinguishable by suffix |

Release versus debugoptimized of the same commit is therefore identified by the swap script's hash record, and the build is confirmed by the log. State this plainly in the written procedure so BUILD-04's "the log shows which one loaded" is read as official versus self-built, and by commit. An optional runtime check that does not depend on the log lists the `d3d9.dll` path loaded by the running `swtor.exe` (`Get-Process swtor | ForEach-Object Modules`).

**Swap script (`tools/swtor/swap_dll.py`), safety checks.** Subcommands `status`, `use <name>`, `native`, `conf <B|C|R|none>`, `--dry-run`. It must: resolve the game folder from `launcher.settings` `gameDirectory` plus `swtor\retailclient` and require `swtor.exe` there; refuse while `swtor.exe`, `swtor_RC2.exe` or `launcher.exe` is running (a loaded DLL cannot be replaced); copy only from the builds folder and only if the source's sha256 equals the manifest entry; verify the copy by hashing the destination; refuse to overwrite a `d3d9.dll` whose hash is not in the manifest unless told to adopt it into the builds folder first; never touch `d3d9.dll.bak`, `dxvk.conf.bak` or any other file; `native` removes only a managed `d3d9.dll`; append every action to a swap log in the evidence folder; print the active DLL name, hash and size, the active conf name and its lines, and the two log lines to expect at the next launch. It never launches the game. Writing `dxvk.conf` is an extension of D-19 that is needed to switch between B and C safely.

**dxvk.conf variants.** `B`: `d3d9.samplerAnisotropy = 16`. `C`: B plus `d3d9.forceSampleRateShading = True` (the author's `dxvk.conf.bak` is this C file; booleans are parsed case-insensitively, `src/util/config/config.cpp:1587-1592, 1711`). `R`: `dxvk.enableDescriptorHeap = False` and `dxvk.enableDescriptorBuffer = False` for RenderDoc runs. If `dxvk.conf` and a user config disagree with a built-in profile, the user value wins because `Config::merge` does not overwrite (`config.cpp:1557-1560`). A `[swtor.exe]` section header is also honoured (`config.cpp:1508-1518`).

**Shader-cache effect of swapping (finding 6).** The cache file name hashes the last two path components of the exe, so both DLLs share `%LOCALAPPDATA%\dxvk\<hash>.dxvk.bin`. A version-string mismatch truncates it. Therefore: warm up after every swap, record `Cache: N shaders` from the log (zero or `Created cache file` means cold, a large N means warm), and never compare a cold run with a warm one. Optional isolation: `DXVK_SHADER_CACHE_PATH` per DLL through `launch-measure.cmd`.

### Pattern 5: Fleet verification (BUILD-02)

Three paired launches, Fleet only, alternating order: B then Bs, Bs then B, B then Bs, where Bs is the self-built stock DLL with conf B. Each launch: warm-up dwell of at least 120 s, then F11. Use the pooled `s_p` from the nine baseline sessions. Pass when the Bs/B ratio of means for average fps and for P1 each lies inside the band. The author confirms the reading; the decision is not automatic.

### Pattern 6: Rebase checklist outline (BUILD-05, `docs/swtor-rebase-checklist.md`)

1. Record current fork tip, base tag and submodule pins. `git remote add upstream https://github.com/doitsujin/dxvk.git` the first time; there is currently only `origin` pointing at the author's own GitHub repository.
2. `git fetch upstream --tags --force` (replaces the local marker tag with upstream's signed tag at the same commit). Optionally `git verify-tag vX.Y.Z` after importing the maintainer's key.
3. Read the upstream diff before rebasing: `git diff v3.2.1..vX.Y.Z --stat -- src/d3d9 src/util/config src/dxvk/dxvk_graphics.* src/dxvk/dxvk_shader*.* src/dxvk/dxvk_context.cpp src/dxvk/dxvk_device_info.cpp`, then grep the upstream diff for the tripwire names: `UpdateAlphaToCoverangeAndAlphaTest`, `D3D9ShaderOptions`, `InitShaderOptions`, `DxvkShaderHash`, `g_profiles`, `enableDescriptorHeap`, `m_hasMeshShaderDerivatives`, `samplerLodBias`. [names from PITFALLS.md, Pitfall 18]
4. `git config rerere.enabled true`; `git rebase --onto vX.Y.Z v3.2.1 swtor`; then `git range-diff v3.2.1..swtor@{1} vX.Y.Z..swtor` and confirm every fork commit maps with `=` or an understood `!`.
5. `git submodule update --init --recursive`; compare pins; if the dxbc-spirv pin or the shader-hash code changed, regenerate any shader lists (Phase 4 onwards).
6. Rebuild with the written procedure (release and debugoptimized); `git describe` must show the new tag plus suffix.
7. **Keys-unset comparison against the official DLL of the new release:** download it, verify the tarball against the GitHub asset digest, then compare the two startup logs line by line. Expected differences are only `DXVK:` and `Build:`. `Effective configuration:` must be absent, `Binding model` and the extension list must match.
8. **Fleet capture:** three interleaved pairs, fork versus official, through `analyze_captures.py`, inside the pooled noise from the current baseline.
9. Tag the build (`swtor-mN`, annotated), update the builds manifest, append a row to the rebase log table: date, from tag, to tag, elapsed time, outcome. QA-05's target is under one hour.

### Anti-Patterns to Avoid

- **Building from `/mnt/c`:** CRLF scripts and slow 9p I/O. Build in the ext4 clone.
- **Installing the `mingw-w64` metapackage and trusting the default:** it brings Windows-thread compilers.
- **A lightweight tag:** `git describe` fails silently and the version string equals the official one.
- **Comparing a RenderDoc, layer-loaded or cold-cache run with a normal run.**
- **Reading numbers off the CapFrameX window by hand** instead of through the script.
- **Writing into the game folder outside the swap script** or leaving a stray `d3d9.dll` there between sessions.
- **Committing `launcher.settings`, per-character `*_PlayerGUIState.ini` files or raw logs with the Windows user path.** Commit extracts.

## Don't Hand-Roll

| Problem | Don't build | Use instead | Why |
| ------- | ----------- | ----------- | --- |
| Frame-time capture | A PresentMon wrapper or custom ETW code | CapFrameX hotkey capture | D-09; it already writes the JSON with all present timings. |
| Percentile maths | A new definition of "1% low" | The same R-8 quantile CapFrameX uses (MathNet `Quantile`) | The script's number must equal the tool's. |
| Sample-count inspection | A Vulkan hook or logging patch | RenderDoc Texture Viewer or `TextureDescription.msSamp` | D-05, D-06 forbids an early logging build. |
| Version stamping | Editing `version.h` or `RELEASE` | An annotated tag and Meson's `vcs_tag` | Documented path, and CLAUDE.md forbids upstream edits. |
| Release packaging | Hand-written `meson setup` for release | `package-release.sh` | It is the documented, repeatable path. |
| File hashing | Custom checksums | `hashlib.sha256` and `sha256sum` | |
| Profile backup | Screenshots only | Profile Inspector `.nip` export | Machine-readable and restorable. |
| Statistical tests | A stats package | The pooled-SD band above with a small t table | No dependency and enough for hobby decisions. |

**Key insight:** every number in the go/no-go must come from raw CapFrameX files through one script, and every DLL that reaches the game folder must come from the hash-tracked builds folder.

## Common Pitfalls

### Pitfall 1: Lightweight tag defeats DLL identification
**What goes wrong:** `git describe --dirty=+` fails, Meson falls back to `3.2.1`, and the self-built DLL logs the same version as the official one.
**Why:** `vcs_tag` has no `--tags`, so only annotated tags count. **Avoid:** `git tag -a`, and check `git describe --dirty=+` before every build. **Warning sign:** `DXVK: 3.2.1` in a self-built log.

### Pitfall 2: The base is 3.2.1 plus 11 commits
**What goes wrong:** a build from `swtor` is called "stock 3.2.1" and later keys-unset comparisons differ for reasons that are not the fork. **Avoid:** build Phase 1's stock DLLs at the tag; name the tip build "base"; put the decision "rebase the doc-only commits onto the tag, or keep the base" to the author before Phase 2 code. **Warning sign:** `git diff v3.2.1 HEAD -- src` is not empty.

### Pitfall 3: Adding a `.gitattributes` or editing upstream files
**What goes wrong:** a new top-level file can conflict on a later rebase, and CRLF is already solved by the ext4 clone. **Avoid:** do not add one; guard with the CR count check. **Warning sign:** `\r` errors from `package-release.sh`.

### Pitfall 4: Wrong MinGW thread model
**What goes wrong:** the `mingw-w64` metapackage installs both models with Windows threads as the default; the README describes build errors for that case. **Avoid:** install the `-posix` packages only and run the thread-model check. **Warning sign:** `Thread model: win32`.

### Pitfall 5: A first-build failure from the older, msvcrt-flavoured GCC 13.2.0
**What goes wrong:** upstream builds with GCC 16.2.0 and UCRT; GCC 13.2.0 may reject something in 3.2.1 or dxbc-spirv [ASSUMED]. **Avoid:** keep the compiler error text in the build record; fallback is llvm-mingw (UCRT, clang), which upstream CI already uses for arm64x, put ahead of `/usr/bin` on `PATH`; such a DLL is for diagnosis, not for performance numbers. **Warning sign:** a compile error in `src/` rather than in Meson setup.

### Pitfall 6: Swapping DLLs wipes the DXVK shader cache
**What goes wrong:** the first session after a swap is cold, inflates P1 and breaks the official-versus-self-built comparison. **Avoid:** the 60 s dwell (120 s for BUILD-02), the `Cache:` log line in the sidecar, and never mixing cold and warm in one table. [VERIFIED: `dxvk_shader_cache.cpp`]

### Pitfall 7: Log is truncated and relative to the working directory
**What goes wrong:** the next launch overwrites `swtor_d3d9.log`, and a different working directory would put both log and `dxvk.conf` elsewhere. **Avoid:** copy the log and INI after every session; confirm `Found config file: dxvk.conf` appears in the first launch; if it does not, set `DXVK_CONFIG_FILE` and `DXVK_LOG_PATH` in `launch-measure.cmd`. One file can hold several `Game:`/`DXVK:`/`Build:` header blocks because the game creates the D3D9 interface more than once; that is not several launches. [VERIFIED: log]

### Pitfall 8: RenderDoc changes the descriptor path and hides extensions
**What goes wrong:** the capture shows `Descriptor buffer` or `Legacy`, which is not the normal path, and numbers from such a run are meaningless. **Avoid:** use the capture only for structure, keep the capture-run log, and never time it. RenderDoc is also not installed and needs admin once for layer registration.

### Pitfall 9: Implicit Vulkan layers only load for DXVK
**What goes wrong:** the CapFrameX overlay layer (always loaded, only an off switch exists), OBS's hook and Wallpaper Engine's hook add cost to B and C but not to A. **Avoid:** `DISABLE_CAPFRAMEX_VULKAN_LAYER=1` and `DISABLE_VULKAN_OBS_CAPTURE=1` for measurement launches, overlay off, OBS closed. **Warning sign:** `cfx_osd_vklayer.dll` in `tasklist /m` for `swtor.exe`.

### Pitfall 10: CapFrameX defaults
**What goes wrong:** 20 s captures, overlay on, files in `Documents`. **Avoid:** the settings in Pattern 3 and a smoke test. File names are `CapFrameX-swtor.exe-<yyyy-MM-ddTHHmmss>.json` [VERIFIED: `CaptureServiceConfiguration.GetCaptureFilename`; exact `swtor` stem to confirm on the first file].

### Pitfall 11: Native and Vulkan present measured at different points
**What goes wrong:** native D3D9 windowed borderless is probably presented through DWM's copy path and DXVK through a flip path, so `MsBetweenPresents` is not the same stage. **Avoid:** report the dominant `PresentMode` per run; treat large A-versus-B gaps with a different present mode as a measurement caveat. [PresentMode encoding unverified; read it from a real capture]

### Pitfall 12: The in-game limiter is set
**What goes wrong:** `MinFrameTime = 0.005` caps at 200 fps and breaks D-10, mostly in the foliage spot. **Avoid:** set the menu to unlimited and read the INI copy each session. The V-Sync key is not in the INI; record the menu state by screenshot.

### Pitfall 13: Two settings files
**What goes wrong:** `client_settings_DX12.ini` is read-only and belongs to the experimental client; the DX9 client uses `client_settings.ini`. **Avoid:** copy `client_settings.ini`, check `launcher.settings` `directxVersion` is 9, and check the log `Game:` line says `swtor.exe`, not `swtor_RC2.exe`.

### Pitfall 14: Stock 3.2.1 already rejects four vertex shaders on this machine
**What goes wrong:** the log has four `err: CreateShaderModule: Invalid VS float constant index 305` lines. Hardware-vertex-processing devices are validated against 256 float constants, so shaders that use more fail to create (`d3d9_device.cpp:7945-7951`). If those draws matter, B and C render less than A and the fps comparison flatters DXVK. **Avoid:** compare Fleet stills of A and B for missing characters or objects, count these lines per session, and log the result in the go/no-go. This is a stock behaviour, not a fork regression. [effect on the image ASSUMED]

### Pitfall 15: Game-folder leftovers
**What goes wrong:** `d3d9.dll.bak` and `dxvk.conf.bak` look like active files to a careless script. **Avoid:** the script manages only `d3d9.dll` and `dxvk.conf` and leaves `.bak` files alone. A game patch or repair might remove a dropped-in DLL [ASSUMED]; `status` is run at every session start.

### Pitfall 16: WSL one-liners from Git Bash lose variables
**What goes wrong:** `wsl.exe -d Ubuntu -- bash -lc 'for p in ...; do ... $p ...'` printed empty variables in testing. **Avoid:** feed scripts on standard input: `wsl.exe -d Ubuntu -- bash -s <<'EOF' ... EOF`, which worked for every probe in this research.

### Pitfall 17: `package-release.sh` output folder collisions and `sh`
**What goes wrong:** it exits if `<destdir>/dxvk-<version>` exists, and it needs bash features (`extglob`). **Avoid:** unique version names and `bash ./package-release.sh`. New scripts committed from Windows have mode 100644 because `core.filemode=false`, so call them with `bash`.

### Pitfall 18: Too few runs for P1
**What goes wrong:** with three runs the P1 noise band can reach the size of the 10% guide and the author cannot decide. **Avoid:** report the band, add runs at the inconclusive spot, and say "inconclusive" rather than guessing.

## Code Examples

### WSL toolchain check (agent, after the author's apt install)

```bash
# Source: README "Build troubleshooting" (posix threads); thread-model output must say posix
x86_64-w64-mingw32-g++ -v 2>&1 | grep -E '^(Thread model|gcc version)'
x86_64-w64-mingw32-gcc -v 2>&1 | grep -E '^Thread model'
meson --version && ninja --version && glslang --version | head -1
test -f /usr/share/hwdata/pnp.ids && echo "pnp.ids present"
```

Run WSL commands from Git Bash with a script on standard input:

```bash
wsl.exe -d Ubuntu -- bash -s <<'EOF'
cd ~/dxvk-swtor-build && git describe --dirty=+
EOF
```

### Tag, clone and release build

```bash
# Windows repo, once (changes only .git refs; the author approves this step)
git tag -a v3.2.1 83247ae0 -m "DXVK 3.2.1 release commit, local marker"

# WSL
git clone /mnt/c/Users/<user>/Documents/dxvk-swtor ~/dxvk-swtor-build
cd ~/dxvk-swtor-build
git checkout --detach v3.2.1
git submodule update --init --recursive
git describe --dirty=+                  # must print exactly: v3.2.1
git status --porcelain                  # must print nothing
git submodule status                    # no leading + - U
grep -c $'\r' package-release.sh        # must print 0
bash ./package-release.sh v3.2.1-stock ~/dxvk-out --no-package --64-only
sha256sum ~/dxvk-out/dxvk-v3.2.1-stock/x64/d3d9.dll
# Source: package-release.sh usage "version destdir [--no-package] [--dev-build]"; output x64/d3d9.dll
```

### debugoptimized build (symbols for diagnosis)

```bash
cd ~/dxvk-swtor-build
meson setup --cross-file build-win64.txt --buildtype debugoptimized \
  --prefix ~/dxvk-out/dxvk-v3.2.1-dbg --bindir x64 --libdir x64 \
  -Db_ndebug=if-release -Dbuild_id=true ~/dxvk-out/build.dbg
cd ~/dxvk-out/build.dbg && meson install --skip-subprojects
sha256sum ~/dxvk-out/dxvk-v3.2.1-dbg/x64/d3d9.dll
# Source: package-release.sh lines 77-88 with --buildtype changed and --strip removed
```

### Official artefact (already verified on this machine)

```bash
curl -sSL -o dxvk-3.2.1.tar.gz https://github.com/doitsujin/dxvk/releases/download/v3.2.1/dxvk-3.2.1.tar.gz
sha256sum dxvk-3.2.1.tar.gz        # 18798917339c189a6b310f7f72a52fb85bbffc3b2c947b7934b5d271e522405c
tar -xzf dxvk-3.2.1.tar.gz dxvk-3.2.1/x64/d3d9.dll
sha256sum dxvk-3.2.1/x64/d3d9.dll  # 4dfa75535232d7197e20d03a04e4929883d0c8090338cd3d6a9d611d9bedb3db
# The same digest is published by the GitHub release API for asset dxvk-3.2.1.tar.gz.
```

### dxvk.conf variants (kept in `builds\conf\`, copied by the swap script)

```ini
# B.conf
d3d9.samplerAnisotropy = 16

# C.conf
d3d9.samplerAnisotropy = 16
d3d9.forceSampleRateShading = True

# R.conf  (RenderDoc runs only)
d3d9.samplerAnisotropy = 16
dxvk.enableDescriptorHeap = False
dxvk.enableDescriptorBuffer = False
```

### launch-measure.cmd (author runs it after fully closing the launcher)

```bat
@echo off
set DISABLE_CAPFRAMEX_VULKAN_LAYER=1
set DISABLE_VULKAN_OBS_CAPTURE=1
set DXVK_HUD=
set DXVK_DEBUG=
set DXVK_LOG_LEVEL=info
rem RenderDoc layer route only:  set ENABLE_VULKAN_RENDERDOC_CAPTURE=1
start "" "D:\Star Wars - The Old Republic\launcher.exe"
```

Check that the layers are off and which `d3d9.dll` is loaded:

```powershell
tasklist /m cfx_osd_vklayer.dll /fi "imagename eq swtor.exe"
Get-Process swtor | ForEach-Object { $_.Modules } | Where-Object ModuleName -match 'd3d9|cfx_osd|graphics-hook|renderdoc' | Select-Object ModuleName, FileName
```

### Log lines to read after every launch

```powershell
Select-String -Path 'D:\Star Wars - The Old Republic\swtor\retailclient\swtor_d3d9.log' `
  -Pattern 'Game:|DXVK:|Build:|Found config|Effective configuration|Binding model|Cache:|Created cache|Present mode|Windowed:|^err:|^warn:' |
  ForEach-Object { $_.Line }
```

### Average fps and P1 exactly as CapFrameX computes them

```python
# Source: CapFrameX FrametimeStatisticProvider.GetFpsMetricValue and SessionExtensions.GetFrametimeTimeWindow
# (frametimes = MsBetweenPresents, valid when > 0 and finite, optional time window); quantile = MathNet
# SortedArrayStatistics.Quantile, definition R-8.
import json, math
def r8(xs, tau):
    xs = sorted(xs); n = len(xs)
    if n == 0: return float('nan')
    if tau <= 0 or n == 1: return xs[0]
    if tau >= 1: return xs[-1]
    h = (n + 1/3) * tau + 1/3; hf = int(h)
    if hf < 1: return xs[0]
    if hf >= n: return xs[-1]
    return xs[hf - 1] + (h - hf) * (xs[hf] - xs[hf - 1])
def metrics(path, window=None):
    d = json.load(open(path, encoding='utf-8-sig'))
    t, ms = [], []
    for run in d['Runs']:
        t += run['CaptureData']['TimeInSeconds']; ms += run['CaptureData']['MsBetweenPresents']
    v = [m for ti, m in zip(t, ms) if m > 0 and math.isfinite(m) and (window is None or window[0] <= ti <= window[1])]
    fps = [1000.0 / m for m in v]
    return {'frames': len(v), 'avg': len(v) * 1000.0 / sum(v), 'p1': r8(fps, 0.01),
            'duration_s': sum(v) / 1000.0}
```

### Pooled noise and band

```python
T95 = {1:12.706,2:4.303,3:3.182,4:2.776,5:2.571,6:2.447,7:2.365,8:2.306,9:2.262,10:2.228,
       12:2.179,14:2.145,16:2.120,18:2.101,20:2.086,24:2.064,30:2.042}   # two-sided 95%
def t95(df):
    ks = [k for k in sorted(T95) if k <= df]
    return T95[ks[-1]] if ks else 12.706          # step down: conservative
def pooled(groups):                                 # {(cfg, spot): [metric per run]}
    num = den = 0.0
    for vals in groups.values():
        n = len(vals)
        if n < 2: continue
        m = sum(vals) / n; s2 = sum((x - m) ** 2 for x in vals) / (n - 1)
        num += (n - 1) * s2 / (m * m); den += n - 1
    return (num / den) ** 0.5, int(den)             # relative SD, degrees of freedom
def band(sp, df, n1, n2): return t95(df) * sp * (1 / n1 + 1 / n2) ** 0.5
```

### RenderDoc: list render-target candidates with sample counts (Window > Python Shell, capture open)

```python
# Field names from renderdoc.org/docs/python_api/renderdoc/resources.html. Untested here.
import renderdoc as rd
rows = []
for tex in pyrenderdoc.GetTextures():
    flags = int(tex.creationFlags)
    is_rt = bool(flags & int(rd.TextureCategory.ColorTarget)) or bool(flags & int(rd.TextureCategory.DepthTarget))
    if is_rt or tex.msSamp > 1:
        rows.append((tex.width * tex.height, pyrenderdoc.GetResourceName(tex.resourceId),
                     tex.width, tex.height, tex.format.Name(), tex.msSamp, flags))
for r in sorted(rows, reverse=True):
    print("%-30s %5dx%-5d %-26s samples=%d flags=0x%x" % (r[1], r[2], r[3], r[4], r[5], r[6]))
```

### Profile Inspector backup and GPU facts

```powershell
$npi = "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Orbmu2k.nvidiaProfileInspector_Microsoft.Winget.Source_8wekyb3d8bbwe\nvidiaProfileInspector.exe"
& $npi -exportCustomized        # timestamped .nip next to the exe, all customized profiles; move it to evidence\phase01\nip\
nvidia-smi --query-gpu=name,driver_version,compute_cap --format=csv
# Source: Profile Inspector README "Command Line"
```

### Swap script status output (design target)

```
d3d9.dll   : official-3.2.1   sha256 4dfa7553...b3db   7,532,544 bytes   managed
dxvk.conf  : B                sha256 <...>              d3d9.samplerAnisotropy = 16
next launch: log should show   DXVK: 3.2.1   |   Build: x86_64 gcc 16.2.0
```

### Go/no-go record skeleton (`evidence/go-no-go.md`)

```markdown
## Numbers (analyze_captures.py output, link to results CSV)
## Against the D-15 guide (P1 ratio B/A vs 0.90) and the measured band; per spot
## Premise (BASE-01 verdict, AA label used for B and C, binding model)
## Visual check (stills, clip, missing-geometry check from Pitfall 14)
## Agent reading (facts only)
## Decision (author): GO | NO-GO | GO WITH CONDITIONS
## Reason (author):
## Date:
```

## State of the Art

| Old approach | Current approach | When changed | Impact |
| ------------ | ---------------- | ------------ | ------ |
| FORK-PLAN assumes DXVK 3.0 with descriptor heaps for driver 595.84 or newer | DXVK 3.2.1 enables heaps on NVIDIA 595.84 or newer except Blackwell; here `Binding model: Descriptor heap` on Ada | 3.0 and 3.2.1 | The record must name the path; RenderDoc cannot show it. |
| RenderDoc 1.45 assumed in STACK.md | RenderDoc 1.47 (2026-10-31) is current; no `VK_EXT_descriptor_heap` support through 1.47 | 1.46 and 1.47 | Capture runs use the buffer or legacy model. |
| CapFrameX 1.9.1 assumed | 1.9.3 (2026-12-15), .NET 11 runtime; hook-free overlay not for benchmarks | 1.9.2 beta, 1.9.3 | Overlay off. |
| Profile Inspector 2.4 UI | 3.0.2.x with `.nip` import and export and CLI flags | 3.0.2.1 | `-exportCustomized` scripts the backup. |
| `update-alternatives --config` for MinGW thread model (STACK.md) | Debian dropped alternatives in 25 and restored parallel install in 25.2; the metapackage pulls both; install posix only and verify | 2022-2023 | Verify, do not assume. |
| Official DLL assumed to match a self-built DLL | Official DLL: GCC 16.2.0, UCRT; Ubuntu 26.04: GCC 13.2.0, msvcrt only | 2026 | Structural match, not byte match. |
| Nsight Graphics as a capture alternative | 2026.2 supports descriptor heaps but only with the beta Vulkan driver | 2026.2 | Not a practical fallback today. |

**Deprecated or outdated:** the 3.0 references in FORK-PLAN.md (read as 3.2.1); `d3d9.cachedDynamicBuffers` (gone); the claim in STACK.md that the log appears "beside the exe" (it appears in the working directory, which is `retailclient` here).

## Assumptions Log

| # | Claim | Section | Risk if wrong |
| - | ----- | ------- | ------------- |
| A1 | The in-game AA menu offers Off plus levels, and each maps to an integer in `AntiAliasingLevel`; the mapping is unknown and older guides treated the value as the sample count | Pattern 1 | The sweep produces the real mapping; no plan change. |
| A2 | The launcher passes its environment to `swtor.exe` | Pattern 1, 3 | Layer route and `launch-measure.cmd` do nothing; fall back to child capture and leave the layers on, recorded. |
| A3 | Installing only the posix MinGW packages makes `x86_64-w64-mingw32-g++` resolve to posix | Pattern 4 | Wrong thread model; the mandatory check catches it. |
| A4 | GCC 13.2.0 with msvcrt compiles DXVK 3.2.1 | Pitfall 5 | First build fails; llvm-mingw fallback. |
| A5 | PresentMon and CapFrameX capture SWTOR on both native D3D9 and DXVK with usable `PresentMode` | Pattern 3 | The smoke test catches it; fall back to `DXVK_HUD=frametimes` for DXVK only, stating the measurement point. |
| A6 | CapFrameX `PresentMode` integer codes follow PresentMon's | Pitfall 11 | Mislabelled present modes; read mapping from a real file. |
| A7 | The RenderDoc layer route attaches on Windows without hooking the launcher | Pattern 1 | Use child capture. |
| A8 | The launcher's Chromium helper processes are disturbed by child capture | Pattern 1 | Child capture works cleanly; no loss. |
| A9 | Whether SWTOR can start via `swtor.exe` directly | Pattern 1 | Route 3 unavailable. |
| A10 | Profile Inspector 3.x setting names match 2.x | Pattern 2 | Only labels in the record differ. |
| A11 | The four rejected vertex shaders cause visible missing geometry | Pitfall 14 | If invisible, only a note is needed. |
| A12 | A game patch or repair may remove `d3d9.dll` | Pitfall 15 | Wasted runs; `status` check at session start. |
| A13 | Nine sessions take three to four hours of in-game time | Pattern 3 | Schedule slips. |
| A14 | The relative SD of P1 is about 4% | Pattern 3 | Band size changes; the script prints the measured value. |
| A15 | SWTOR use of a DX9 `d3d9.dll` is acceptable under the game's terms; no official statement found | Security | Account risk is the author's call. |
| A16 | The RenderDoc Python snippet's flag arithmetic works | Code Examples | Adjust in the shell. |
| A17 | Archive behaviour of the phase folder (reason for `tools/swtor/`) | Recommended file layout | Scripts could live in the phase folder instead. |

## Open Questions (RESOLVED)

Each question is settled by the plan or checkpoint named in its **RESOLVED** line. Nothing here is answered in advance of that checkpoint.

1. **Does the fork stay on 3.2.1 plus 11, or move to the tag?**
   - Known: `swtor` is on `104cf5c7`, 11 upstream commits past `83247ae0`; the eight planning commits touch only `.planning/` and `CLAUDE.md`; the source differences are in `src/dxvk`, `src/util/config` and the HUD.
   - Unclear: whether the author meant "3.2.1 exactly" (PROJECT.md says "the checked-out DXVK 3.2.1 tree").
   - Recommendation: build all Phase 1 stock DLLs at the tag; add the optional base build; put the choice to the author at the go/no-go. Moving the base is `git rebase --onto 83247ae0 104cf5c7 swtor`, a history rewrite of doc-only commits, not to be done in the middle of the captures.
   - **RESOLVED:** settled at 01-05 Task 3 (the author's `Base choice (author):` line in go-no-go.md). Plan 01-06 builds at the tag either way.
2. **Which AA menu levels exist and what do they write?** Unknown until the sweep; the table answers it. If no level gives exactly 4 samples, D-11 says use High and note it.
   - **RESOLVED:** settled by 01-03 (Task 1 sweep reports the menu labels, Task 2 table records the INI `AntiAliasingLevel` per label, Task 3 gate call confirms the label for B and C); 01-04 Task 3 copies that label into the protocol settings table.
3. **Which attach route works with the launcher?** Try layer route, child capture, direct launch, in that order; if all fail, stop and ask, offering the `api_dump` layer or a temporary logging DLL.
   - **RESOLVED:** the fallback order after the routes is settled at 01-01 Task 3 (D-06 as written unless the author signs off a deviation); the route that worked is recorded in 01-03 Task 1 and in the Method section written by 01-03 Task 2. The `api_dump` layer and a logging DLL are only raised at the D-06 stop point, never pre-approved.
4. **Does the launcher pass the environment and the working directory?** Evidence for the working directory is the log and conf location. The environment is untested; `tasklist /m` after the first `launch-measure.cmd` run answers it.
   - **RESOLVED:** settled by the 01-04 smoke test (Task 3 checks 4 and 5: layer modules absent from swtor.exe, `Found config file: dxvk.conf` in the smoke-b log).
5. **What does the author's Profile Inspector profile contain?** Not read (read-only research). Export it and look for a frame-rate limiter, V-Sync override or low-latency mode, which D-10 forbids.
   - **RESOLVED:** settled by 01-04 Task 3 step 6 (`.nip` export, search for limiter, V-Sync and low-latency settings, recorded in env-smoke.md).
6. **Which vertex shaders fail, and does it matter visually?** See Pitfall 14.
   - **RESOLVED:** counts recorded in 01-03 Task 2 (`## Side observations`) and the env records from 01-04; the visual effect is checked in 01-05 Task 2 (A versus B versus C Fleet still in base04-visual.md).
7. **Where should the evidence and builds root live?** Recommended `D:\dxvk-swtor-data\`; the author may prefer another path, and the scripts read it from one setting.
   - **RESOLVED:** settled at 01-01 Task 3 (author replies "data root ok" or names another path).
8. **Foliage spot, Fleet pose, dummy location and rotation.** Author picks; the plan forces the write-down.
   - **RESOLVED:** settled by 01-04 Task 3 (spot cards filled from the author's smoke-test report). The BASE-01 premise scene is separate: any stable Fleet main-ring pose, recorded in base01-msaa-premise.md by 01-03.
9. **How to note Fleet crowd size?** Recommended: a screenshot at the capture pose plus an approximate count in the run sheet. No in-game readout was found. In-game coordinates are also unconfirmed [ASSUMED]; if the game shows none, the reference screenshot and the zoom-out-to-limit camera are the repeatable pose.
   - **RESOLVED:** settled by 01-04 Task 3 (spot cards: coordinates or reference screenshot) and the `--note "fleet crowd ~N"` field on every `ingest_capture.py session` run; 01-03 records whether coordinates are shown when it writes the premise scene.
10. **Does a game patch remove a dropped-in `d3d9.dll`?** Unknown; keep the hash manifest and check `status` at every session start.
   - **RESOLVED:** handled by the hash manifest and `swap_dll.py status` (01-01 Task 1) and the session-start rule in protocol section 2 (01-01 Task 2); a missing DLL shows as `absent (native)` before any run.
11. **Terms of service.** No official statement found; the fork changes rendering only.
   - **RESOLVED:** settled at the 01-01 Task 3 checkpoint, where the author writes their own acknowledgement (or declines) before any DLL is swapped into the game folder. The agent records the author's words only; it does not accept the risk on the author's behalf.

## Environment Availability

Audit done read-only on 2026-12-20. Nothing was installed, written to the game folder, started, tagged or branched.

| Dependency | Required by | Available | Version | Fallback |
| ---------- | ----------- | --------- | ------- | -------- |
| NVIDIA GPU and driver | everything | yes | RTX 4080 (Ada, 8.9), driver 621.47 | none needed |
| SWTOR DX9 client | all captures | yes | 6.1.1.12, `D:\Star Wars - The Old Republic\swtor\retailclient\swtor.exe` (30,703,104 bytes); launcher `directxVersion` 9 | none |
| Active `d3d9.dll` in `retailclient` | B, C | no (native state) | `d3d9.dll.bak` equals the official DLL | swap script restores |
| Official 3.2.1 artefact | B, C, comparison | yes | `Downloads\dxvk-3.2.1.tar.gz` and `d3d9.dll`, both hash-verified | re-download |
| `client_settings.ini` | BASE-02 | yes | `%LOCALAPPDATA%\SWTOR\swtor\settings\client_settings.ini` | n/a |
| CapFrameX | BASE-03 | yes, defaults only | 1.9.3.2, CX-PresentMon 2.6.1, captures dir empty | PresentMon CLI (not installed) |
| NVIDIA Profile Inspector | BASE-02 | yes | 3.0.2.2 via winget | NVIDIA Control Panel screenshots |
| RenderDoc | BASE-01 | no | winget candidate 1.47.0 | none agreed; see Pattern 1 |
| Vulkan SDK | fallback only | yes | 1.4.350.0; `api_dump`, validation and others registered as explicit layers | none |
| Python (Windows) | scripts | yes | 3.14.6 (`python`, `py`) | PowerShell |
| Git (Windows, WSL) | clone, tag, describe | yes | 2.54.0, 2.53.0 | none |
| PowerShell | one-liners | yes | 5.1.26100 and 7.7.1 | Git Bash |
| WSL2 distro | build | yes | Ubuntu 26.04.1 LTS, running, 16 CPUs, 31 GiB, 948 GB free ext4 | none |
| meson, ninja, glslang, hwdata, pkg-config | build | no | candidates 1.10.1, 1.13.2, 16.2.0, 0.394, 2.5.1 | none |
| MinGW-w64 posix GCC | build | no | candidate 13.2.0 | llvm-mingw 20260908 |
| sudo without a password in WSL | package install | no | interactive authentication required | the author runs the apt line |
| Network from WSL to GitHub | submodules | yes | `ls-remote` succeeded for all submodule repositories | none |
| WSL access to the Windows repo | clone | yes | `git ls-remote /mnt/c/...` works without `safe.directory` | add a `safe.directory` entry if git complains |
| Disk for evidence | captures, `.rdc` | yes | D: 622 GB free, C: 410 GB | n/a |
| OBS Studio 33.0.1 | not used | present | its Vulkan hook layer is registered | close it; disable the layer by variable |

**Missing dependencies with no fallback:** RenderDoc (blocks BASE-01); the WSL toolchain packages (block 01-02, need the author's sudo password).
**Missing with a fallback:** the MinGW posix compiler (llvm-mingw if GCC 13.2.0 cannot build 3.2.1).

## Security Domain

`security_enforcement` is not set, so this section applies. The phase has no network service, authentication or user data. The relevant risks are supply-chain integrity, a script that writes into a game folder, and the game's terms.

### Applicable ASVS categories

| ASVS category | Applies | Standard control |
| ------------- | ------- | ---------------- |
| V10 Malicious code | yes | Verify the official tarball against the GitHub asset digest and the signed tag; apt packages from the signed Ubuntu archive; submodule commits pinned and checked; a hash allowlist (the manifest) for any DLL that reaches the game folder; disable third-party implicit Vulkan layers during measurement. |
| V12 Files and resources | yes | The swap script resolves and validates the game path, refuses while the game runs, writes only managed files, hashes before and after, never deletes unmanaged files, and logs every action. |
| V14 Configuration | yes | Pinned submodules, recorded build environment (`build-info.json`), no network access at build time beyond submodule fetch. |
| V8 Data protection | yes | Do not commit `launcher.settings` (contains the login name) or `*_PlayerGUIState.ini` (character names in file names). `client_settings.ini` was read and holds no account data. Redact the Windows user path in committed log extracts. |
| V7 Error handling and logging | partly | Swap log and session records as audit trail. |
| V5 Input validation | partly | Scripts read CapFrameX JSON and DXVK logs the author produced; parse defensively (missing keys, empty arrays) and fail with a clear message. |
| V2, V3, V4, V6, V9, V11, V13 | no | No authentication, sessions, access control, cryptography, communications, business logic or API in this phase. |

### Known threat patterns

| Pattern | STRIDE | Mitigation |
| ------- | ------ | ---------- |
| A substituted or stale `d3d9.dll` in the game folder runs inside the game process | Tampering | Hash manifest, `status` at every session start, DLLs only from the builds folder. |
| Tampered official release | Tampering | Compare to the GitHub digest; cross-check with the author's earlier download; tag signature. |
| Script overwrites or deletes the wrong file | Tampering, Denial of service | Path allowlist, managed-file hashes, `--dry-run`, never touches `.bak` files. |
| Personal data copied into a repository with a GitHub remote | Information disclosure | Commit extracts only; never the launcher settings. |
| Third-party implicit Vulkan layers alter present timing | Tampering with results | Disable by environment variable and record. |
| RenderDoc global hook and `AppInit_DLLs` | Elevation of privilege | Not used. |
| Game terms or anti-tamper treat a custom `d3d9.dll` as a violation | Policy, not technical | Unverified; the fork only translates rendering and reads no game memory. The author accepts the risk. |

## Sources

### Primary (HIGH confidence: read this session from the tree, this machine or an upstream repository)

- Tree: `meson.build:1-239`, `package-release.sh`, `build-win64.txt`, `meson_options.txt`, `version.h.in`, `buildenv.h.in`, `.gitmodules`, `dxvk.conf`, `.github/workflows/artifacts.yml`
- `src/dxvk/dxvk_device.cpp:39-42, 882-891`, `src/dxvk/dxvk_device_info.cpp:504-558`, `src/dxvk/dxvk_instance.cpp:25-33, 166-199`, `src/dxvk/dxvk_options.cpp`, `src/dxvk/dxvk_shader_cache.cpp:100-250, 612-668`
- `src/util/config/config.cpp:1431-1449, 1501-1560, 1587-1592, 1724-1804`, `src/util/log/log.cpp:124-163`, `src/util/util_env.cpp:68-100`
- `src/d3d9/d3d9_device.cpp:2673, 7936-7963, 8895-8904, 8954-8966`, `src/d3d9/d3d9_common_texture.cpp:59-72`, `src/d3d9/d3d9_options.cpp`
- Git: `git log`, `git show --stat 83247ae0`, `git diff --stat 83247ae0 104cf5c7`, `git ls-tree`, `git ls-files --eol`, `git ls-remote --tags https://github.com/doitsujin/dxvk.git`, scratch-repo `git describe` experiment
- This machine: `nvidia-smi`, `wsl.exe -l -v` and `--version`, `apt-cache` and `apt-get -s` inside WSL, registry uninstall keys, Vulkan layer registry keys and manifests, `D:\Star Wars - The Old Republic\...\swtor_d3d9.log`, `swtor_RC2_d3d9.log`, `dxvk.conf.bak`, `client_defaults.ini`, `launcher.settings` (`directxVersion` only used), `client_settings.ini`, `CapFrameX\Configuration\AppSettings.json`, installed tool folders
- DXVK release v3.2.1 via `api.github.com/repos/doitsujin/dxvk/releases/tags/v3.2.1` and the release page; official tarball downloaded and hashed; PE header parse of `x64/d3d9.dll`
- RenderDoc source on GitHub `v1.x`: `renderdoc/driver/vulkan/vk_core.cpp`, `renderdoc.json`, `CMakeLists.txt`; release notes v1.28 to v1.47 via the GitHub API
- CapFrameX source on GitHub `master`: `FrametimeStatisticProvider.cs`, `SessionExtensions.cs`, `SessionCaptureData.cs`, `SessionInfo.cs`, `SessionRun.cs`, `CaptureServiceConfiguration.cs`; release notes v1.8.6 to v1.9.3
- MathNet.Numerics `SortedArrayStatistics.Quantile` and `Statistics.Quantile` on `master`
- Pinned submodule repositories via `git ls-remote`; `dxbc-spirv` and `libdisplay-info` `meson.build` at the pinned commits

### Secondary (MEDIUM confidence: official documentation, not independently run)

- renderdoc.org docs: `window/capture_attach.html`, `window/texture_viewer.html`, `behind_scenes/vulkan_support.html`, `python_api/renderdoc/resources.html`, `python_api/python_module.html`
- Profile Inspector README (Command Line, Profile Backups) and release 3.0.2.1 notes
- CapFrameX blog post "Explanation of different performance metrics"
- PresentMon README, release statement on Vulkan and runtime "Other"
- NVIDIA Nsight Graphics 2026.2 release notes (descriptor heap capture needs the beta driver)

### Tertiary (LOW confidence)

- Debian `gcc-mingw-w64` changelog (versions 25, 25.2, 26.7, 29) and `README.Debian`; they describe packaging history, not what Ubuntu 26.04 does after install
- Old SWTOR guides naming `AntiAliasingLevel` (2011 era); they say nothing about the current menu labels

## Metadata

**Confidence breakdown:**

- Standard stack: HIGH for versions and hashes (read or downloaded this session); MEDIUM for how the tools behave with SWTOR.
- Architecture: MEDIUM-HIGH. The build and swap design follows read code; the RenderDoc attach route and launcher environment are unproven.
- Pitfalls: HIGH for the ones reproduced here (annotated tag, cache wipe, base divergence, log location, layers, defaults); MEDIUM for the SWTOR-specific ones.

**Research date:** 2026-12-20
**Valid until:** 2026-12-27 for tool versions (CapFrameX, RenderDoc and Profile Inspector are fast-moving); the source-tree facts hold until the next rebase.

**Not included by design:** Validation Architecture (`workflow.nyquist_validation` is false) and Runtime State Inventory (this is not a rename or migration phase). The `foundry-tools` research-plan, research-store, classify-confidence and package-legitimacy operations are not available on this install, so confidence tiers and legitimacy verdicts were assigned manually.

