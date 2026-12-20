# Phase 1: Baseline and Stock Build - Context

**Gathered:** 2026-12-20
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 1 proves, on the official DXVK 3.2.1 DLL and with no fork code, that the fork is viable: it confirms which SWTOR render targets are multisampled at each in-game Anti Aliasing level (BASE-01, hard gate), records the A/B/C baseline with its environment (BASE-02 to BASE-04), and ends the measurement half with the author's written go/no-go decision (BASE-05). After a "go", it sets up the WSL2 + MinGW-w64 toolchain, builds an unmodified 3.2.1 `x64/d3d9.dll` in release and `debugoptimized` variants, gives the author a way to swap and identify DLLs, verifies the self-built DLL against configuration B at Fleet, and writes the rebase checklist (BUILD-01 to BUILD-05).

Not in this phase: any change to DXVK source, stutter diagnosis, the config matrix, fork config keys, the state trace, or the frame map. Those belong to Phases 2 and 3.

</domain>

<decisions>
## Implementation Decisions

### Already locked by PROJECT.md, REQUIREMENTS.md and ROADMAP.md (not re-discussed)

- **D-01:** Order within the phase is fixed: BASE-01 premise check, then fps captures, then go/no-go, then toolchain work (plan 01-02 starts only after a "go").
- **D-02:** Configurations are A (native DX9, Profile Inspector 4x MSAA, 16x AF, in-game AA off), B (official DXVK 3.2.1, in-game AA on, `d3d9.samplerAnisotropy = 16`) and C (B plus `d3d9.forceSampleRateShading = True`). Captures are 60 seconds at three spots, at least three interleaved runs each, at 3440x1440 and 180 Hz.
- **D-03:** Every "3.0" in FORK-PLAN.md reads as "3.2.1". OBS, recording and streaming requirements do not apply.
- **D-04:** In-game captures, screenshots and the go/no-go decision are author checkpoints. The agent prepares procedures, configs, scripts and analysis.

### MSAA premise evidence (BASE-01)

- **D-05:** Primary method is RenderDoc on the official 3.2.1 DLL: one frame capture per AA level, reading each image's sample count.
- **D-06:** If RenderDoc cannot attach through the launcher or fails on the driver's descriptor path, the fallback order is: (1) stock DXVK debug logging for render-target sample counts; (2) RenderDoc workarounds, such as launching `swtor.exe` directly or setting `dxvk.enableDescriptorHeap = False` for the capture run only. The gate stays ahead of all fps captures. Building a DLL early to add logging is not an agreed fallback; if both fallbacks fail, stop and ask the author.
- **D-07:** Check every Anti Aliasing level the in-game menu offers, including Off. Off is the control that shows the method reads sample counts correctly. The output is a table of AA level against target and sample count.
- **D-08:** The gate passes when, at one AA level or more, the main scene colour target and its depth buffer both have more than one sample. A partial result (colour multisampled but depth not, or only a side target multisampled) is not an automatic pass or fail: present it to the author for review before any further work.

### Capture protocol (BASE-03)

- **D-09:** The capture tool is CapFrameX. The 1%-low definition is the 1st-percentile fps (P1): the frame rate that 99% of frames beat. This tool and definition are used for every later milestone comparison too.
- **D-10:** Measurement runs are uncapped: no frame limiter in the game, the driver or DXVK. V-Sync is off everywhere. G-Sync/VRR stays in the author's normal state and is written in the environment record.
- **D-11:** Configurations B and C run at the in-game AA level that the BASE-01 table shows gives 4 samples, so B is as close to like-for-like with A's forced 4x MSAA as possible. If no level gives exactly 4 samples, use High and note the mismatch in the results.
- **D-12:** Fleet main ring and the foliage spot are fixed-pose captures: a recorded coordinate and camera heading, standing still for 60 seconds. The combat capture is a scripted rotation on an operations training dummy, not a mob pull. Fleet crowd size is noted for each run.

### Evidence and go/no-go record (BASE-02, BASE-04, BASE-05)

- **D-13:** Small files are committed in the repo under the phase folder in `.planning/`: result summaries and tables, environment records, `client_settings.ini` copies and the go/no-go record. Large raw files (CapFrameX capture files, `.rdc` RenderDoc captures, full-size screenshots, video clips) live in a folder outside the repo and are referenced by path.
- **D-14:** The author saves CapFrameX captures into the evidence folder under an agreed naming scheme (configuration, spot, run number) and reports that they are done. An agent-written script reads the raw files and computes average fps, P1 and run-to-run noise, and writes the tables. The author does not copy numbers by hand.
- **D-15:** FORK-PLAN.md's "B's 1% lows more than about 10% worse than A's" figure is a guide, not a rule. The go/no-go record shows the A/B/C numbers against that guide and against the measured noise, plus the agent's reading of them. The author writes the decision and the reason. A result beyond the guide does not force a "no", and there is no preset hard floor.
- **D-16:** Configuration C evidence is stills at the fixed spots for UI text and foliage, plus one short clip of the reflective floor while strafing, because flicker does not show in a still. The same shots and clip are taken in configuration B for side-by-side comparison. The clip is recorded with whatever capture tool the author already has; this is evidence only and does not revive the dropped OBS requirements.

### Build and DLL swap workflow (BUILD-01 to BUILD-04)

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

</decisions>

<canonical_refs>

## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Source plan and scope

- `FORK-PLAN.md` §"In-game graphics settings" — the fixed settings table for every capture, including the Anti Aliasing, V-Sync, Frame Rate and Full Screen Exclusive rows
- `FORK-PLAN.md` §"Phase 0: baseline and go/no-go" — configurations A/B/C, measurements, and the decision guide referred to in D-15
- `FORK-PLAN.md` §"Phase 1: toolchain and a stock build" — build, install and verify steps (read "3.0" as "3.2.1")
- `.planning/PROJECT.md` — "Known differences from FORK-PLAN.md", constraints and key decisions; where it and FORK-PLAN.md differ, PROJECT.md wins
- `.planning/REQUIREMENTS.md` — BASE-01 to BASE-05 and BUILD-01 to BUILD-05
- `.planning/ROADMAP.md` §"Phase 1: Baseline and Stock Build" — success criteria, gates and author checkpoints
- `AGENTS.md` — commit-message rules and the ban on agent-written upstream PRs or issues

### Research

- `.planning/research/SUMMARY.md` — pitfalls 1, 6 and 8 (MSAA premise, uncontrolled baseline variables, build traps); "Phase 0a", "Phase 0b" and "Phase 1" in the suggested build order; the "Gaps to Address" list
- `.planning/research/PITFALLS.md` — detail behind those pitfalls, including RenderDoc limits and the descriptor-heap heuristic
- `.planning/research/STACK.md` — WSL2 package list, posix compiler selection, `hwdata`, measurement and profiling tools

### Codebase map

- `.planning/codebase/STACK.md` — toolchain, Meson options and cross files
- `.planning/codebase/INTEGRATIONS.md` — submodule list, runtime environment variables, log and shader-cache locations

</canonical_refs>

<code_context>

## Existing Code Insights

### Reusable Assets

- `package-release.sh`: upstream's release build script. It hard-codes `--buildtype release`, so it covers the release DLL only; the `debugoptimized` build needs a manual `meson setup`.
- `build-win64.txt`: the MinGW-w64 cross file for the 64-bit build. SWTOR's client is 64-bit, so only `x64/d3d9.dll` is needed.
- `dxvk.conf` (repo root): reference for the stock keys used in B and C (`d3d9.samplerAnisotropy`, `d3d9.forceSampleRateShading`) and for `dxvk.enableDescriptorHeap`.
- Stock diagnostics: `DXVK_LOG_LEVEL`, `DXVK_LOG_PATH`, `DXVK_HUD`, `DXVK_CONFIG_FILE`, `DXVK_CONFIG`. The log file for the game is `swtor_d3d9.log`.

### Established Patterns

- The build version string comes from `git describe --dirty=+` through `version.h.in`. The tree has no tags, so a local tag is needed (D-20) and the resulting string is what identifies a DLL in the log.
- The phase adds no DXVK source changes. Scripts and procedure documents are the only new files.

### Integration Points

- `.gitmodules`: five submodules, all empty in this checkout. `meson setup` fails until they are initialised.
- Shell scripts are checked out with CRLF line endings on Windows. Building from a WSL ext4 clone (D-17) avoids this; the planner should confirm whether a `.gitattributes` rule is still wanted.
- Game folder: the DLL goes beside `swtor.exe` in `retailclient\`. Whether the launcher sets that as the working directory (which decides where `dxvk.conf` is looked up) is unverified.
- `src/dxvk/dxvk_device_info.cpp`: descriptor heaps are force-disabled on NVIDIA Blackwell in this tree, which is why GPU generation and the logged descriptor path belong in the environment record.

</code_context>

<specifics>
## Specific Ideas

- Off is deliberately part of the AA-level sweep as a control, not only as a data point.
- B's AA level is chosen from the BASE-01 result, so the premise table must exist before the capture procedure is finalised.
- The written build procedure should be the record of commands that actually ran, not a draft written in advance.
- The swap script should make it obvious at a glance which DLL is active, using names and file hashes.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

_Phase: 1-Baseline and Stock Build_
_Context gathered: 2026-12-20_
