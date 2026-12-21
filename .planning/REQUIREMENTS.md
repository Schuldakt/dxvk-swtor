# Requirements: SWTOR DXVK Fork

**Defined:** 2026-12-20
**Core Value:** The combined result must beat the current setup (native DX9 with 4x MSAA forced through NVIDIA Profile Inspector) overall: better-looking 3D scene, untouched UI text, and frame times no worse.

"Author" below means the person who owns and plays on the fork. Requirements marked _(author capture)_ need hands-on in-game work; the agent prepares procedures and analyses results. Requirements marked _(conditional)_ are built only if the stated test triggers them; if it does not, they are closed as "not needed" with the evidence recorded.

## v1 Requirements

### Baseline (BASE)

- [x] **BASE-01**: Author can state, from evidence, which render targets SWTOR creates as multisampled under each in-game Anti Aliasing level on stock DXVK 3.2.1 _(author capture; hard gate — if none are multisampled, M1 and M2 are re-planned)_
- [ ] **BASE-02** _(deferred by the author 2026-12-20, 01-05)_: Author has a recorded test environment for every capture set: NVIDIA driver version, GPU generation, the descriptor path DXVK logs, a backup of the Profile Inspector profile, and a copy of `client_settings.ini`
- [ ] **BASE-03** _(deferred by the author 2026-12-20, 01-05)_: Author has 60-second frame-time captures at three fixed spots (Fleet main ring, an open-world foliage area, one combat pull) in configurations A (native DX9 + forced 4x MSAA), B (stock DXVK 3.2.1 + in-game AA + 16x AF) and C (B + `d3d9.forceSampleRateShading`), with at least three interleaved runs each, one capture tool and one 1%-low definition _(author capture)_
- [ ] **BASE-04** _(deferred by the author 2026-12-20, 01-05)_: Author has configuration C screenshots of UI text, a reflective floor, and foliage _(author capture)_
- [x] **BASE-05**: Author makes a recorded go/no-go decision from the baseline numbers before any feature code is written _(author decision checkpoint, not an automatic rule)_

### Toolchain (BUILD)

- [x] **BUILD-01**: Author can build `x64/d3d9.dll` from this tree in WSL2 Ubuntu with MinGW-w64 (posix variant) using a documented, repeatable procedure that covers submodule init, line endings, the `hwdata` package, and a local version tag
- [ ] **BUILD-02**: A self-built, unmodified `d3d9.dll` runs SWTOR with a Fleet capture within measured noise of configuration B _(author capture; deferred 2026-12-20)_
- [x] **BUILD-03**: Author can produce a `debugoptimized` build with symbols for diagnosis, by a documented manual `meson setup` procedure
- [ ] **BUILD-04**: Author can swap between the official 3.2.1 DLL and any fork build in the game directory and confirm which one is loaded from the log
- [x] **BUILD-05**: Author has a written rebase checklist (range-diff, keys-unset comparison against the official DLL, Fleet capture) to run after each upstream release

### Stutter (STUT)

- [ ] **STUT-01**: Author has a diagnosis table of stutter types, their share of spikes, and their cause, from a fixed two-pass route on DXVK and one pass on native DX9, with every capture labelled cold-cache or warm-cache _(author capture)_
- [ ] **STUT-02**: Author has a tested set of stock config values (frame latency, present interval, single frame limiter, fullscreen mode, compiler threads, buffer options) that gives the smoothest frame times, each tested one at a time _(author capture)_
- [ ] **STUT-03**: On a warm-cache second pass of the route, the fork shows no frame-time spikes that native DX9 lacks, and first-pass spikes are cut by at least half versus stock DXVK _(author capture; spikes that also occur on native DX9 are excluded)_
- [ ] **STUT-04**: Pipeline pre-warming compiles recorded shader/state combinations at startup and during loading screens _(conditional: only if STUT-01 shows first-pass spikes that persist with a warm shader cache and graphics pipeline libraries active)_

### Fork plumbing (CFG)

- [ ] **CFG-01**: With no fork config keys set, the fork renders and performs the same as upstream 3.2.1 within measured noise
- [ ] **CFG-02**: Author can set every fork option through `dxvk.conf` keys read once at device creation, including comma-separated shader-hash lists
- [ ] **CFG-03**: Author can see in the log, at startup, which fork options are active and their values
- [ ] **CFG-04**: Author can enable a debug-only, config-gated trace of D3D9 state per draw (alpha-test enable/function/reference, blend state, render-target sample count, bound pixel-shader identifier, texture mip counts) for use in the frame map
- [ ] **CFG-05**: Each pixel shader has a stable identifier, computed once at shader creation, that the fork's hash lists use and that is logged in a form the author can copy into `dxvk.conf`

### Frame map (FMAP)

- [ ] **FMAP-01**: Author has captures of four scenes (Fleet with UI, dense foliage outdoors, interior with a reflective floor, combat with effects) from RenderDoc and from the fork's state trace _(author capture)_
- [ ] **FMAP-02**: `docs/swtor-frame-map.md` answers all six frame-map questions (multisampled targets and resolve point; UI pass boundary and the state that marks it; alpha-tested draws with function and reference; reflective/specular pixel-shader identifiers; mipmapped textures including any UI ones; whether post-process passes are full-screen draws on resolved targets), with shader identifiers listed per category
- [ ] **FMAP-03**: The frame map records whether SWTOR already enables alpha-to-coverage itself and whether foliage is alpha-blended as well as alpha-tested
- [ ] **FMAP-04**: Author has a recorded test of stock `d3d9.samplerLodBias` against UI text and atlased character textures _(author capture; decides whether LOD-01 is needed)_

### Alpha-to-coverage — M1 (A2C)

- [ ] **A2C-01**: Author can turn on `d3d9.forceAlphaToCoverage` and alpha-tested geometry (foliage, fences, grates) on multisampled targets is drawn with alpha-to-coverage
- [ ] **A2C-02**: Forced alpha-to-coverage applies only to draws with a greater or greater-equal alpha test and blending off, so UI, decals, and particles are unchanged
- [ ] **A2C-03**: Author can exclude individual pixel shaders from forced alpha-to-coverage through a `dxvk.conf` list
- [ ] **A2C-04**: Foliage edges at in-game AA High look comparable to native 4x transparency supersampling at under 5% frame-rate cost _(author capture)_
- [ ] **A2C-05**: Coverage is re-centred on the game's alpha reference so distant foliage does not thin out _(conditional: only if A2C-04 screenshots show thin or sparse foliage)_

### Draw classifier (CLSF)

- [ ] **CLSF-01**: The fork labels each draw as scene, UI, post-process, or excluded from the bound render target, render states, and pixel-shader identifier
- [ ] **CLSF-02**: Classification is recomputed only when relevant state changes and is cached; it adds no per-draw hashing or allocation
- [ ] **CLSF-03**: A pixel shader not on any list is treated as a normal scene draw, so a game patch cannot break rendering
- [ ] **CLSF-04**: Author can enable a log of per-frame draw counts per label, and the labels match the frame map on its captured scenes _(author capture)_
- [ ] **CLSF-05**: With the classifier compiled in and every feature off, 1% lows are within 10% of stock DXVK 3.2.1 _(author capture)_

### Scene-only supersampling — M2 (SSAA)

- [ ] **SSAA-01**: A written M2 design note settles where the shader-variant code lives (`src/d3d9` only or with `src/dxvk` changes), how variants are keyed and created, and how pipeline-library support is confirmed, before M2 code is written
- [ ] **SSAA-02**: Author can set `d3d9.sampleRateShadingMode` to `off`, `all`, or `scene`; in `scene` mode only scene-labelled draws are shaded per sample
- [ ] **SSAA-03**: Author can exclude individual pixel shaders from per-sample shading through `d3d9.sampleRateShadingExclude`
- [ ] **SSAA-04**: In `scene` mode, UI text is pixel-identical to supersampling off _(author capture)_
- [ ] **SSAA-05**: In `scene` mode, the frame-map reflective floor does not flicker in motion _(author capture)_
- [ ] **SSAA-06**: In `scene` mode, Fleet 1% lows stay above 100 fps and enabling the mode adds no new compile stutter visible on the compiler HUD after the first warm run _(author capture)_

### LOD bias — M3 (LOD)

- [ ] **LOD-01**: Author can set `d3d9.sceneLodBias` so a negative bias applies only to scene-labelled, supersampled draws, with depth-compare samplers and listed exclusions left alone _(conditional: only if FMAP-04 shows the stock global bias harms UI or atlased textures)_
- [ ] **LOD-02**: With the chosen bias (stock or scene-only, tuned between -0.5 and -1.0 with M2 active), ground and wall textures are visibly sharper at mid distance with no shimmer while moving _(author capture)_

### Profile and polish — M4 (PROF)

- [ ] **PROF-01**: A `swtor.exe` profile turns on the fork's tested defaults, so the fork needs no `dxvk.conf` for default behaviour, and a user `dxvk.conf` still overrides it
- [ ] **PROF-02**: The profile entry is placed so that rebasing onto a new DXVK release does not conflict with upstream's profile table edits
- [ ] **PROF-03**: A README covers install, every fork config key, and how to update the shader lists after a game patch
- [ ] **PROF-04**: Alt-tab, resolution changes, and loading-screen transitions work with the profile active _(author capture)_

### Validation and maintenance (QA)

- [ ] **QA-01**: Each milestone (M0, M1, M2, M3 if built, M4) ends with a tagged build that is playable on its own
- [ ] **QA-02**: Each milestone build repeats the three baseline captures and is compared against stock DXVK 3.2.1 before replacing the previous build _(author capture)_
- [ ] **QA-03**: Each image-quality milestone is compared at fixed screenshot positions and in a strafing clip against native DX9 4x MSAA and native DX9 4x SGSSAA _(author capture)_
- [ ] **QA-04**: The final build passes a correctness play-through: one flashpoint, one warzone or Fleet crowd, one cutscene conversation, one space mission, and one newer zone such as Ruhnuk _(author capture)_
- [ ] **QA-05**: The fork's diff is small enough that a rebase onto a new DXVK release takes under an hour, checked by a trial rebase or range-diff review before M4 is tagged

## v2 Requirements

Deferred. Tracked but not in the current roadmap.

### Anti-aliasing

- **AAX-01**: Author can force a higher MSAA sample count on the scene targets than the in-game setting offers
- **AAX-02**: Author can set a fractional sample-shading rate instead of full per-sample shading
- **AAX-03**: LOD bias can be derived automatically from the active sample count
- **AAX-04**: Alpha-to-coverage uses a dither pattern to hide banding between coverage levels

### Upstream

- **UPS-01**: Author offers forced alpha-to-coverage upstream as a general option, by hand, if it proves robust

## Out of Scope

| Feature | Reason |
| ------- | ------ |
| Ray tracing, DLSS, frame generation | The game supplies no scene geometry or motion vectors for them |
| Rewriting DXVK's binding or pipeline model | DXVK 3.x already uses descriptor heaps, dynamic rendering, and graphics pipeline libraries |
| Reducing SWTOR's own CPU cost | The main-thread draw-call load belongs to the game |
| Fixing stutter that also occurs on native DX9 | It comes from the game's asset streaming and main thread |
| Supporting the DX12 Experimental client | It does not go through DXVK |
| Async draw-skipping (dxvk-async style) | Trades stutter for missing geometry; graphics pipeline libraries already cover the case |
| Shader hashes compiled into the DLL | A game patch must need only a config edit, not a rebuild |
| Reading or patching game memory | Keeps the fork a pure rendering translation change |
| Agent-written upstream PRs or issues | `AGENTS.md` reserves upstream communication for humans |
| OBS capture, recording, and streaming checks or presets | Not part of this project; FORK-PLAN.md's OBS and streaming items do not apply |
| Native MSVC build | WSL2 + MinGW-w64 chosen; it is upstream's tested release path |

## Traceability

Which phases cover which requirements. Filled in during roadmap creation.

| Requirement | Phase   | Status  |
| ----------- | ------- | ------- |
| BASE-01     | Phase 1 | Complete (met on the probe build, 01-03) |
| BASE-02     | Phase 1 | Deferred 2026-12-20 (author) |
| BASE-03     | Phase 1 | Deferred 2026-12-20 (author) |
| BASE-04     | Phase 1 | Deferred 2026-12-20 (author) |
| BASE-05     | Phase 1 | Complete (go recorded with the baseline deferred, 01-05) |
| BUILD-01    | Phase 1 | Complete |
| BUILD-02    | Phase 1 | Deferred 2026-12-20 (author; needs the baseline noise) |
| BUILD-03    | Phase 1 | Complete |
| BUILD-04    | Phase 1 | Partial (official, probe and self-built release identified by log, 01-07; debugoptimized never loaded) |
| BUILD-05    | Phase 1 | Complete |
| STUT-01     | Phase 2 | Pending |
| STUT-02     | Phase 2 | Pending |
| STUT-03     | Phase 2 | Pending |
| STUT-04     | Phase 2 | Pending |
| CFG-01      | Phase 2 | Pending |
| CFG-02      | Phase 2 | Pending |
| CFG-03      | Phase 2 | Pending |
| CFG-04      | Phase 2 | Pending |
| CFG-05      | Phase 2 | Pending |
| QA-01       | Phase 2 | Pending |
| QA-02       | Phase 2 | Pending |
| FMAP-01     | Phase 3 | Pending |
| FMAP-02     | Phase 3 | Pending |
| FMAP-03     | Phase 3 | Pending |
| FMAP-04     | Phase 3 | Pending |
| A2C-01      | Phase 3 | Pending |
| A2C-02      | Phase 3 | Pending |
| A2C-03      | Phase 3 | Pending |
| A2C-04      | Phase 3 | Pending |
| A2C-05      | Phase 3 | Pending |
| QA-03       | Phase 3 | Pending |
| CLSF-01     | Phase 4 | Pending |
| CLSF-02     | Phase 4 | Pending |
| CLSF-03     | Phase 4 | Pending |
| CLSF-04     | Phase 4 | Pending |
| CLSF-05     | Phase 4 | Pending |
| SSAA-01     | Phase 4 | Pending |
| SSAA-02     | Phase 4 | Pending |
| SSAA-03     | Phase 4 | Pending |
| SSAA-04     | Phase 4 | Pending |
| SSAA-05     | Phase 4 | Pending |
| SSAA-06     | Phase 4 | Pending |
| LOD-01      | Phase 5 | Pending |
| LOD-02      | Phase 5 | Pending |
| PROF-01     | Phase 5 | Pending |
| PROF-02     | Phase 5 | Pending |
| PROF-03     | Phase 5 | Pending |
| PROF-04     | Phase 5 | Pending |
| QA-04       | Phase 5 | Pending |
| QA-05       | Phase 5 | Pending |

**Mapping notes:**

- Each cross-cutting QA requirement is mapped to the phase where it is first set up or finally checked. QA-01 and QA-02 are set up in Phase 2 (M0) and recur at the M1, M2, M3 (if built) and M4 tags. QA-03 is set up in Phase 3 (M1, the first image-quality milestone) and recurs in Phases 4 and 5. QA-04 and QA-05 are checked in Phase 5. QA-05's rebase limit also constrains any upstream-file change in earlier phases.
- Conditional requirements and their triggers: STUT-04 (Phase 2) depends on the STUT-01 diagnosis, A2C-05 (Phase 3) on the A2C-04 screenshots, and LOD-01 (Phase 5) on the FMAP-04 test. If the trigger does not fire, the requirement is closed as "not needed" with that evidence.

**Coverage:**

- v1 requirements: 50 total
- Mapped to phases: 50
- Unmapped: 0

---

_Requirements defined: 2026-12-20_
_Last updated: 2026-12-20 after roadmap creation_
