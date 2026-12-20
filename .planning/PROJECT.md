# SWTOR DXVK Fork

## What This Is

A personal fork of DXVK that adds three image-quality features to the Direct3D 9 path for Star Wars: The Old Republic: alpha-to-coverage on foliage, supersampling limited to the 3D scene, and a texture LOD bias limited to world textures. Together they aim to match the look of driver-forced SGSSAA without the blurry text, the flicker on reflective surfaces, or the frame-rate cost, and the fork also targets the intermittent stutter seen under stock DXVK. The features are built as general DXVK options switched on by a SWTOR profile, not as hard-coded game hacks.

It is for one user (the author) on one machine: 3440x1440 at 180 Hz, NVIDIA GPU, 8-core 9800X3D.

## Core Value

The combined result must beat the current setup (native DX9 with 4x MSAA forced through NVIDIA Profile Inspector, about 140 fps at 3440x1440) overall: better-looking 3D scene, untouched UI text, and frame times no worse. No single feature justifies the fork on its own.

## Requirements

### Validated

<!-- Inferred from the existing DXVK 3.2.1 tree (see .planning/codebase/). -->

- ✓ D3D9-to-Vulkan translation that runs D3D9 titles through `d3d9.dll` — existing
- ✓ Config system: `dxvk.conf` keys read once at device creation (`src/d3d9/d3d9_options.cpp`) plus a per-executable profile table (`src/util/config/config.cpp`) — existing
- ✓ Global sample-rate shading on every multisampled draw (`d3d9.forceSampleRateShading`) — existing
- ✓ Global sampler LOD bias, clamped to [-2.0, 1.0] (`d3d9.samplerLodBias`) and forced anisotropy (`d3d9.samplerAnisotropy`) — existing
- ✓ Alpha-to-coverage, enabled only through the vendor-specific D3D9 switches (NVIDIA `ATOC`, AMD `A2M1`) and only on multisampled targets (`src/d3d9/d3d9_device.cpp`) — existing
- ✓ Frame pacing options (`d3d9.maxFrameLatency`, `d3d9.maxFrameRate` / `dxvk.maxFrameRate`) and compiler thread count (`dxvk.numCompilerThreads`) — existing
- ✓ Buffer-mapping option `d3d9.allowDirectBufferMapping` (note: `d3d9.cachedDynamicBuffers` named in the plan is not present in 3.2.1) — existing
- ✓ Diagnostics: `DXVK_HUD` (fps, frametimes, compiler), `DXVK_LOG_LEVEL`, `DXVK_SHADER_DUMP_PATH` — existing
- ✓ Meson build with MinGW-w64 cross-compilation and `package-release.sh` — existing

### Active

**Baseline and go/no-go (Phase 0, no code)**

- [ ] Capture 60 seconds at three fixed spots (Fleet main ring, an open-world foliage area such as Alderaan, one combat pull) in three configurations: A native DX9 + Profile Inspector 4x MSAA + 16x AF; B stock DXVK + in-game AA + `d3d9.samplerAnisotropy = 16`; C = B + `d3d9.forceSampleRateShading = True`
- [ ] Record average fps, 1% lows, and frame-time graphs (PresentMon or CapFrameX); screenshot UI text, a reflective floor, and foliage in configuration C
- [ ] Make an explicit go/no-go call from those numbers — a user decision checkpoint, not an automatic rule

**Toolchain and stock build (Phase 1)**

- [ ] WSL2 Ubuntu + MinGW-w64 build environment producing `x64/d3d9.dll` via `package-release.sh`
- [ ] Self-built, unmodified `d3d9.dll` runs SWTOR identically to the official release of the same version (Fleet capture within noise of configuration B)
- [ ] Second `debugoptimized` build that writes `swtor_d3d9.log`, for diagnosis and development

**Stutter diagnosis and fixes (M0)**

- [ ] Diagnosis table: stutter types, their share of spikes, and their cause, from a fixed two-pass route on DXVK and one pass on native DX9
- [ ] DXVK-side causes addressed in order of share (candidates: pipeline pre-warming, compiler thread tuning, frame pacing defaults, buffer-mapping tuning)
- [ ] Done when: on the second pass of the route, DXVK shows no frame-time spikes that native DX9 lacks, and first-pass spikes are cut by at least half

**Frame map (Phase 2)**

- [ ] `docs/swtor-frame-map.md` answering all six frame-map questions (multisampled targets and resolve point; UI pass boundary and its marking state; alpha-tested draws and reference values; reflective/specular pixel shader hashes; mipmapped textures including any UI ones; whether post-process passes are full-screen draws on resolved targets), with shader hashes listed per category

**Draw classifier (architecture)**

- [ ] One classifier in new files (`src/d3d9/d3d9_draw_filter.h/.cpp`) labelling the current draw as scene, UI, post-process, or excluded from bound render target, render states, and pixel shader hash
- [ ] Classification runs only on relevant state changes and is cached; no per-draw hashing or allocation
- [ ] Shader hash lists loaded from `dxvk.conf`, not compiled in; an unknown hash is treated as a normal scene draw

**M1: forced alpha-to-coverage**

- [ ] `d3d9.forceAlphaToCoverage` forces the existing alpha-to-coverage path on when alpha test is enabled and the target is multisampled
- [ ] Coverage re-centred on the game's alpha reference if distant foliage looks thin
- [ ] Done when: foliage edges at in-game AA High look comparable to 4x transparency supersampling at under 5% frame-rate cost

**M2: scene-only sample-rate shading**

- [ ] `d3d9.sampleRateShadingMode = off | all | scene` with `d3d9.sampleRateShadingExclude = <hash>,...`; scene mode applies per-sample shading to scene draws only
- [ ] Done when: text is pixel-identical to supersampling off, the Phase 2 reflective floor does not flicker, and Fleet 1% lows stay above 100 fps

**M3: scene-only LOD bias**

- [ ] Test stock global `d3d9.samplerLodBias` first; build the scene-only version only if the global one harms UI or atlased textures
- [ ] `d3d9.sceneLodBias` with `d3d9.lodBiasExclude = <hash>,...`, tuned between -0.5 and -1.0 with M2 active
- [ ] Done when: ground and wall textures are visibly sharper at mid distance with no shimmer while moving

**M4: profile and polish**

- [ ] `swtor.exe` profile so the fork needs no `dxvk.conf` for default behaviour
- [ ] README covering install, config keys, and how to update the hash lists
- [ ] Alt-tab, resolution changes, and loading-screen transitions verified

**Cross-cutting**

- [ ] Every feature is off unless its config key is set; with no keys set the fork behaves exactly like upstream
- [ ] Each milestone ends with a tagged build that is playable on its own
- [ ] Each milestone build passes the performance, image-quality, and correctness checks in FORK-PLAN.md before replacing the previous build
- [ ] Diff small enough to rebase onto a new DXVK release in under an hour

### Out of Scope

- Ray tracing, DLSS, or frame generation — the game supplies no scene geometry or motion vectors for them
- Rewriting DXVK's binding or pipeline model — DXVK 3.x already uses descriptor heaps, dynamic rendering, and graphics pipeline libraries
- Reducing SWTOR's own CPU cost — the main-thread draw-call load belongs to the game; a translation layer cannot remove it
- Supporting the DX12 Experimental client — it does not go through DXVK
- Stutter that also occurs on native DX9 — it comes from the game's asset streaming and main thread
- Upstream pull requests or issues written by the agent — `AGENTS.md` reserves upstream communication for humans; offering M1 upstream is optional later work the author would do by hand
- OBS capture, recording, and streaming — not part of this project; FORK-PLAN.md's OBS and streaming items (OBS headroom goal, the 20-minute recording check, the streaming frame-cap preset) do not apply
- Optional later work (higher scene MSAA count than the game offers) — deferred until M4 is done

## Context

**Source plan.** `FORK-PLAN.md` at the repo root (dated 2026-12-20) is the source of truth for goals, test procedures, the in-game settings table, risks, and maintenance. This document summarises it; where they differ, the decisions below win.

**Known differences from FORK-PLAN.md.**

- The plan's Architecture section says the Vulkan backend in `src/dxvk` stays untouched. That rule is dropped.
- The plan mentions OBS capture and streaming in its goals, testing, M4, and optional work. None of that applies to this project; the research files repeat some of it and should be read the same way.
- The plan says to branch from the `v3.0` tag. The repo is DXVK 3.2.1 and the fork builds on that. Every "3.0" in the plan should be read as "3.2.1", including the official DLL used for comparison.
- The plan notes its file names and function boundaries follow the 2.x layout and need confirming. Checked so far against 3.2.1: `src/d3d9/d3d9_options.cpp` and `src/util/config/config.cpp` exist as described; the alpha-to-coverage logic sits in `src/d3d9/d3d9_device.cpp` around the multisample state preparation; `d3d9.cachedDynamicBuffers` no longer exists.
- No `swtor.exe` profile exists in the tree yet. Nothing from the plan has been implemented.

**Current state.** Phase 0 has not been run. No captures exist and the go/no-go decision is open. The plan's "next steps" checklist is entirely unchecked, starting with confirming the NVIDIA driver is 595.84 or newer.

**Who does what.** Several phases are hands-on work only the author can do: in-game captures, RenderDoc frame captures, screenshots, play-testing. The roadmap covers the whole plan, with those phases as checkpoints where the author performs the capture and reports results back. The agent can prepare procedures, configs, scripts, and analysis, and writes the code.

**Test conditions.** 3440x1440 at 180 Hz for every capture. In-game settings are fixed per the table in FORK-PLAN.md and a copy of `client_settings.ini` is kept with each capture set. In-game V-Sync off; one frame limiter only.

**Hardware.** NVIDIA GPU, 8-core Ryzen 9800X3D. Note from the codebase map: descriptor heaps are currently force-disabled on NVIDIA Blackwell in this tree (`src/dxvk/dxvk_device_info.cpp`), which matters if the GPU is a 50-series card.

**Game engine facts.** SWTOR issues thousands of draws per frame on one thread, starts through a launcher (relevant to RenderDoc attach), and has a 64-bit client, so only `x64/d3d9.dll` is needed.

**End of life.** Broadsword is moving the game to DirectX 12. The fork is useful for as long as the DX9 client is offered and remains the better-looking option.

**Codebase map.** `.planning/codebase/` holds ARCHITECTURE, STACK, STRUCTURE, CONVENTIONS, TESTING, INTEGRATIONS, and CONCERNS for the 3.2.1 tree.

## Constraints

- **Tech stack**: C++ in DXVK, mostly the D3D9 front end (`src/d3d9`, `src/util/config`) — `src/dxvk` may be changed where a feature needs it; the limit on such changes is the rebase-time constraint below, not a ban
- **Build**: WSL2 Ubuntu + MinGW-w64 cross-compile via upstream's `package-release.sh` — the best-tested path; debugging is through logs and profilers, not a stepping debugger
- **Compatibility**: with no fork config keys set, behaviour must be identical to upstream — every regression can then be isolated to a key
- **Performance**: the classifier must not add per-draw hashing or allocation — SWTOR's main thread is the bottleneck; a milestone fails if 1% lows drop more than 10% with its feature switched off
- **Diff size**: new code in new files, hook sites as single lines in upstream files — rebase onto a new DXVK release in under an hour
- **Maintainability**: shader hashes live in `dxvk.conf` only — a game patch needs a config edit, not a rebuild
- **Fail-safe**: an unknown shader hash is a normal scene draw — a game patch can bring back flicker on a few materials but cannot break rendering
- **Process**: Phase 0 gate — no feature code until the baseline is measured and the author makes the go/no-go call
- **Upstream etiquette**: `AGENTS.md` — no agent-written PRs, issues, or their descriptions; brief why-focused commit messages; no tool or model attribution trailers
- **Timeline**: hobby pace, a few hours per session — scope stays stoppable at any milestone without loss

## Key Decisions

| Decision | Rationale | Outcome |
| -------- | --------- | ------- |
| FORK-PLAN.md is the source of truth, taken as written | Author confirmed it is current | — Pending |
| Base the fork on the checked-out DXVK 3.2.1 tree, not the `v3.0` tag | It is what the repo holds; the plan's v3.0 references are stale | — Pending |
| Build with WSL2 + MinGW-w64 | Upstream's release path and the best tested; resolves the plan's open MSVC question | — Pending |
| Work on a `swtor` branch with feature branches off it; `master` stays an upstream mirror | A broken experiment never blocks a working build, and rebases stay clean | — Pending |
| Roadmap covers the whole plan, with manual capture phases as author checkpoints | Measurement and frame-map results drive the code phases | — Pending |
| If Phase 0 shows DXVK choppier than DX9, the author decides with numbers in hand | Preferred over an automatic stop/continue rule | — Pending |
| Success is judged on the combined look versus the current Profile Inspector 4x MSAA setup | No single feature is worth the fork alone | — Pending |
| Features are general config-gated DXVK options enabled by a SWTOR profile | Small diff against upstream; each feature testable in isolation | — Pending |
| No rule that `src/dxvk` stays untouched (FORK-PLAN.md's "backend untouched" rule is dropped) | Author's decision after research showed scene-only supersampling and pre-warming may need backend changes; the M2 design step decides where the code goes | — Pending |
| No OBS, recording, or streaming requirements | Author: those came from unrelated work and do not pertain to this project | — Pending |
| Pipeline pre-warming, scene-only LOD bias, and alpha re-centring are conditional | Each is built only if its test shows the simpler stock path falls short | — Pending |
| Stutter fixes (M0) come before image-quality features | The features are not worth having on a choppy base | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/foundry-transition`):

1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/foundry:complete-milestone`):

1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---

_Last updated: 2026-12-20 after requirements scoping_
