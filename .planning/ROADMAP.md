# Roadmap: SWTOR DXVK Fork

## Overview

The work runs from measurement to a finished fork in five gated phases. Phase 1 checks that SWTOR's in-game AA actually creates multisampled targets under stock DXVK 3.2.1, records the baseline, and ends with the author's go/no-go call and a stock build that matches the official DLL. Phase 2 removes DXVK-side stutter and adds the fork's plumbing with every key off, ending in a tagged M0 build. Phase 3 maps SWTOR's frame and uses that map to ship forced alpha-to-coverage (M1). Phase 4 adds the draw classifier and scene-only sample-rate shading (M2). Phase 5 adds the LOD bias (M3, scene-only only if needed), the `swtor.exe` profile and README (M4), and the final correctness and rebase checks. Each milestone ends in a tagged build that is playable on its own, so the project can stop at any phase boundary without loss.

**Naming note:** FORK-PLAN.md and the research files use their own phase numbers ("Phase 0", "Phase 2: frame map", "Phase 0a/0b"). The numbers below are roadmap phases. Mapping: roadmap Phase 1 = plan Phase 0 + Phase 1; Phase 2 = stutter diagnosis + M0 + fork plumbing; Phase 3 = plan Phase 2 (frame map) + M1; Phase 4 = classifier + M2; Phase 5 = M3 + M4 + final validation.

## Phases

**Phase Numbering:**

- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Baseline and Stock Build** - Confirm the MSAA premise, measure A/B/C, make the go/no-go call, and build a stock 3.2.1 DLL that matches the official one (completed 2026-12-20 with four accepted overrides: baseline, Fleet comparison and debug-build launch deferred by the author)
- [ ] **Phase 2: Smooth Keys-Off Base (M0)** - Diagnose and fix DXVK-side stutter, add fork plumbing that behaves like upstream with keys unset, tag M0
- [ ] **Phase 3: Frame Map and Alpha-to-Coverage (M1)** - Map how SWTOR builds a frame, then force alpha-to-coverage on alpha-tested foliage, tag M1
- [ ] **Phase 4: Scene-Only Supersampling (M2)** - Add the draw classifier, then per-sample shading on scene draws only, tag M2
- [ ] **Phase 5: LOD Bias, Profile, and Release (M3 + M4)** - Sharpen world textures, ship the `swtor.exe` profile and README, pass final checks, tag M4

## Phase Details

### Phase 1: Baseline and Stock Build

**Goal**: The author knows from measured evidence that the fork is viable (multisampled scene targets exist, baseline numbers recorded, go decision made) and has a self-built, unmodified DXVK 3.2.1 DLL that matches the official release.
**Mode:** mvp
**Depends on**: Nothing (first phase)
**Requirements**: BASE-01, BASE-02, BASE-03, BASE-04, BASE-05, BUILD-01, BUILD-02, BUILD-03, BUILD-04, BUILD-05
**Success Criteria** (what must be TRUE):

1. The author can state which render targets SWTOR creates as multisampled at each in-game Anti Aliasing level on the official 3.2.1 DLL, with the evidence saved. If none are multisampled, work stops here and Phases 3 and 4 are re-planned before anything else.
2. A capture set exists for configurations A, B and C at the three fixed spots (Fleet main ring, an open-world foliage area, one combat pull), at least three interleaved runs each with one tool and one 1%-low definition, plus configuration C screenshots of UI text, a reflective floor and foliage. Every set has its environment record (driver version, GPU generation, logged descriptor path, Profile Inspector backup, `client_settings.ini`).
3. A written go/no-go decision, citing those numbers, exists before any fork code is written.
4. Following a written procedure, the author builds `x64/d3d9.dll` (release and `debugoptimized`) from this tree in WSL2 with MinGW-w64 posix, swaps it with the official DLL in the game folder, and the log shows which one loaded.
5. A Fleet capture on the self-built unmodified DLL falls within measured noise of configuration B, and a written rebase checklist exists.

**Plans**: 7 plans, 7/7 closed (measurement half 01-01 to 01-05, build half 01-06 to 01-07 after a "go"); 01-05 and 01-07 closed as deferred by the author

Plans:
**Wave 1**
- [x] 01-01-PLAN.md — DLL/conf swap tool with the official DLL adopted, BASE-01 RenderDoc procedure, author's D-06 fallback decision and terms-of-service acknowledgement
- [x] 01-02-PLAN.md — Capture ingest, CapFrameX-identical analysis with pooled noise, environment-record scripts (parallel with 01-01)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 01-03-PLAN.md — Author's RenderDoc AA sweep, premise table and D-08 verdict, BASE-01 gate decision

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 01-04-PLAN.md — Capture protocol (settings, spot cards, Latin-square sessions, BASE-04 shot list) and smoke test

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 01-05-PLAN.md — Nine baseline sessions and stills, analysis and environment records, go/no-go and branch-base decision *(closed as deferred by the author 2026-12-20: go call and move-to-tag recorded, baseline not run)*

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 01-06-PLAN.md — WSL2 posix MinGW toolchain, annotated v3.2.1 tag, release and debugoptimized builds, build procedure, rebase checklist

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 01-07-PLAN.md — Swap and log identification of all three DLLs, Fleet verification against baseline noise, author confirmation *(closed as deferred by the author 2026-12-20: self-built release identified by its log; Fleet comparison and debugoptimized launch not run)*

**Gates**: BASE-01 is a hard gate and runs before any fps capture. BASE-05 is an author decision checkpoint, not an automatic rule. Toolchain work (01-06, 01-07) starts after a "go"; 01-02 is pre-go measurement tooling (D-01's "plan 01-02" refers to the toolchain half, now 01-06 and 01-07).
**Author checkpoints**: BASE-01, BASE-03, BASE-04, BASE-05, BUILD-02 are in-game captures or decisions the author performs and reports back. The agent prepares procedures, configs and analysis.

### Phase 2: Smooth Keys-Off Base (M0)

**Goal**: The author plays SWTOR on a tagged M0 fork build that has no DXVK-only stutter beyond what native DX9 shows, and that with no fork keys set behaves like upstream 3.2.1 while exposing the options, logging, state trace and shader identifiers later phases depend on.
**Mode:** mvp
**Depends on**: Phase 1 (go decision, stock build, debug build, baseline numbers)
**Requirements**: STUT-01, STUT-02, STUT-03, STUT-04, CFG-01, CFG-02, CFG-03, CFG-04, CFG-05, QA-01, QA-02
**Success Criteria** (what must be TRUE):

1. A diagnosis table exists listing stutter types, their share of spikes and their cause, from a fixed two-pass route on DXVK and one pass on native DX9, with every capture labelled cold-cache or warm-cache, and a set of stock config values (frame latency, present interval, single frame limiter, fullscreen mode, compiler threads, buffer options) tested one at a time.
2. On the M0 build, a warm-cache second pass of the route shows no frame-time spikes that native DX9 lacks, and first-pass spikes are at least halved compared with stock DXVK. Spikes that also occur on native DX9 are excluded.
3. With no fork keys set, the fork renders and performs like the official 3.2.1 DLL within measured noise at the three baseline spots, and the startup log lists which fork options are active and their values, including comma-separated lists read from `dxvk.conf`.
4. The author can turn on a debug-only, config-gated trace that records per draw the alpha-test enable, function and reference, blend state, render-target sample count, pixel-shader identifier and texture mip counts, and can copy shader identifiers from the log straight into a `dxvk.conf` list.
5. The M0 build carries a tag, is playable on its own, and its repeat of the three baseline captures has been compared against stock 3.2.1 before it replaces the previous build.

**Plans**: 3 plans

Plans:

- [ ] 02-01: Stutter diagnosis route and one-at-a-time config matrix (author captures, agent analysis)
- [ ] 02-02: Fork plumbing with all keys off: option and list parsing, startup option log, stable pixel-shader identifier, debug state trace
- [ ] 02-03: Pipeline pre-warming (only if triggered), M0 verification against STUT-03, M0 tag and milestone comparison

**Conditional**: STUT-04 (pipeline pre-warming) is built only if the STUT-01 diagnosis shows first-pass spikes that persist with a warm shader cache and graphics pipeline libraries active (confirmed by the "Graphics pipeline libraries supported" log line). Otherwise it is closed as "not needed", citing the diagnosis table. If triggered, the `src/dxvk` seam it needs is recorded in PROJECT.md Key Decisions with a rebase-cost estimate. If it turns out too large for this phase, the author may move it to an inserted Phase 2.1.
**Design decision in this phase**: CFG-05 picks the shader identity scheme (retained `DxvkShaderHash` with its settings recorded, or a bytecode-only hash computed at creation). Every later list is generated with the same code that consumes it.
**Author checkpoints**: STUT-01, STUT-02, STUT-03 captures, and the QA-02 milestone comparison.
**Cross-cutting**: QA-01 (tagged playable build per milestone) and QA-02 (repeat the baseline captures and compare against stock before replacing a build) are first set up here with M0. Both recur at the end of Phases 3, 4 and 5.

### Phase 3: Frame Map and Alpha-to-Coverage (M1)

**Goal**: The author has a frame map that explains how SWTOR builds a frame from D3D9 state, and plays on a tagged M1 build where alpha-tested foliage, fences and grates get alpha-to-coverage edges at under 5% frame-rate cost.
**Mode:** mvp
**Depends on**: Phase 2 (state trace and shader identifiers for the frame map; M0 base)
**Requirements**: FMAP-01, FMAP-02, FMAP-03, FMAP-04, A2C-01, A2C-02, A2C-03, A2C-04, A2C-05, QA-03
**Success Criteria** (what must be TRUE):

1. `docs/swtor-frame-map.md` answers all six frame-map questions with shader identifiers per category, from RenderDoc and fork state-trace captures of four scenes (Fleet with UI, dense foliage outdoors, an interior with a reflective floor, combat with effects). It also records whether SWTOR already enables alpha-to-coverage itself and whether foliage is alpha-blended as well as alpha-tested.
2. A recorded test of stock `d3d9.samplerLodBias` against UI text and atlased character textures gives a verdict on whether the scene-only LOD bias (LOD-01, Phase 5) is needed.
3. With `d3d9.forceAlphaToCoverage` on, alpha-tested geometry on multisampled targets is drawn with alpha-to-coverage, but only for greater or greater-equal alpha tests with blending off. UI, decals, particles and shaders on the exclusion list look unchanged.
4. At in-game AA High, foliage edges look comparable to native 4x transparency supersampling at under 5% frame-rate cost, judged at fixed screenshot positions and in a strafing clip against native DX9 4x MSAA and native DX9 4x SGSSAA.
5. Alpha re-centring is either built because the screenshots showed thin distant foliage, or closed as "not needed" with those screenshots. The M1 build is then tagged and passes the milestone capture comparison.

**Plans**: 3 plans

Plans:

- [ ] 03-01: Frame-map captures (author) and `docs/swtor-frame-map.md` (agent), stock LOD bias test
- [ ] 03-02: `d3d9.forceAlphaToCoverage` with render-state gating (alpha function, blend, multisampled RT0) and exclusion list
- [ ] 03-03: M1 image-quality and cost verification, conditional re-centring, M1 tag

**Conditional**: A2C-05 (coverage re-centring on the game's alpha reference) is built only if the A2C-04 screenshots show thin or sparse distant foliage. It needs a shader rewrite in the alpha-test lowering, not a config hook. Otherwise it is closed as "not needed" with the screenshots as evidence.
**Design note**: M1 uses render-state gating only and does not need the classifier. The gating comes from frame-map data, so 03-01 comes before 03-02.
**Author checkpoints**: FMAP-01, FMAP-04, A2C-04 and the QA-03 comparison.
**Cross-cutting**: QA-03 (comparison against native DX9 4x MSAA and 4x SGSSAA at fixed positions and in a strafing clip) is first set up here with M1, the first image-quality milestone. It recurs in Phases 4 and 5. QA-01 and QA-02 recur here for the M1 tag.

### Phase 4: Scene-Only Supersampling (M2)

**Goal**: The author plays on a tagged M2 build where per-sample shading applies only to the 3D scene: UI text is pixel-identical to supersampling off, the reflective floor does not flicker, and Fleet 1% lows stay above 100 fps.
**Mode:** mvp
**Depends on**: Phase 3 (frame map for classifier labels and exclusion lists; M1 base)
**Requirements**: CLSF-01, CLSF-02, CLSF-03, CLSF-04, CLSF-05, SSAA-01, SSAA-02, SSAA-03, SSAA-04, SSAA-05, SSAA-06
**Success Criteria** (what must be TRUE):

1. With the classifier's count log on, per-frame draw counts for scene, UI, post-process and excluded match the frame map on its captured scenes, and a pixel shader on no list is labelled scene.
2. With the classifier compiled in and every feature off, 1% lows are within 10% of stock DXVK 3.2.1. Classification is recomputed only on relevant state changes, with no per-draw hashing or allocation.
3. A written M2 design note, finished before M2 code is written, settles where the shader-variant code lives (`src/d3d9` only or with `src/dxvk` changes), how variants are keyed and created, and how pipeline-library support is confirmed.
4. The author can set `d3d9.sampleRateShadingMode` to `off`, `all` or `scene` and exclude shaders through `d3d9.sampleRateShadingExclude`. In `scene` mode, UI text is pixel-identical to supersampling off and the frame-map reflective floor does not flicker in motion.
5. In `scene` mode, Fleet 1% lows stay above 100 fps, the compiler HUD shows no new compile stutter after the first warm run, and the tagged M2 build passes the milestone capture comparison.

**Plans**: 3 plans

Plans:

- [ ] 04-01: `D3D9DrawFilter` with logging only (no behaviour change), label check against the frame map, keys-off cost check
- [ ] 04-02: M2 design note, then shader variants, mode and exclusion keys
- [ ] 04-03: M2 verification (text, reflective floor, Fleet lows, compiler HUD) and M2 tag

**Design note**: Sample-rate shading is a per-shader compile flag, so `scene` mode needs a second compiled variant per pixel shader and for the fixed-function shader, with a salted module key that leaves the base key byte-identical. SSAA-01 decides whether that lives in `src/d3d9` alone or touches `src/dxvk`. Backend changes are allowed. The only limit is the QA-05 rebase target.
**Author checkpoints**: CLSF-04, CLSF-05, SSAA-04, SSAA-05, SSAA-06 and the milestone comparisons.
**Cross-cutting**: QA-01, QA-02 and QA-03 recur here for the M2 tag.

### Phase 5: LOD Bias, Profile, and Release (M3 + M4)

**Goal**: The author installs the fork's `d3d9.dll` with no `dxvk.conf` and gets the tested combined look (alpha-to-coverage, scene-only supersampling, sharper world textures) that beats the Profile Inspector 4x MSAA setup. The final build is verified across SWTOR's render paths and can be rebased in under an hour.
**Mode:** mvp
**Depends on**: Phase 4 (M2 active for LOD tuning; classifier labels for scene-only bias)
**Requirements**: LOD-01, LOD-02, PROF-01, PROF-02, PROF-03, PROF-04, QA-04, QA-05
**Success Criteria** (what must be TRUE):

1. With the chosen bias (stock global, or `d3d9.sceneLodBias` if Phase 3's test showed the stock bias harms UI or atlased textures), tuned between -0.5 and -1.0 with M2 active, ground and wall textures are visibly sharper at mid distance with no shimmer while moving.
2. With only the fork's DLL in the game folder and no `dxvk.conf`, the `swtor.exe` profile turns on the tested defaults. A user `dxvk.conf` still overrides any of them, and the profile entry sits where upstream profile-table edits do not conflict on rebase.
3. Following the README, the author can install the fork, set every fork config key, and update the shader lists after a game patch.
4. With the profile active, alt-tab, resolution changes and loading-screen transitions work, and the final build passes a correctness play-through: one flashpoint, one warzone or Fleet crowd, one cutscene conversation, one space mission, and one newer zone such as Ruhnuk.
5. A trial rebase or range-diff review shows the fork's diff rebases onto a new DXVK release in under an hour, and only then is the M4 build tagged.

**Plans**: 3 plans

Plans:

- [ ] 05-01: LOD bias tuning with stock option, scene-only `d3d9.sceneLodBias` only if triggered, M3 tag if built
- [ ] 05-02: `swtor.exe` profile at a rebase-safe anchor, README
- [ ] 05-03: Transitions and correctness play-through, trial rebase or range-diff review, M4 tag

**Conditional**: LOD-01 (scene-only LOD bias) is built only if the FMAP-04 test in Phase 3 showed the stock global `d3d9.samplerLodBias` harms UI or atlased textures. If built, it applies only to scene-labelled, supersampled draws and leaves depth-compare samplers and listed exclusions alone. Otherwise it is closed as "not needed" citing FMAP-04, LOD-02 is met with the stock option, and no separate M3 tag is cut.
**Author checkpoints**: LOD-02, PROF-04, QA-04 and the final milestone comparisons.
**Cross-cutting**: QA-04 and QA-05 are verified here, at the end of the project. QA-01, QA-02 and QA-03 recur for the M3 tag (if M3 is built) and the M4 tag. QA-05's rebase-time limit also constrains every earlier phase that touches upstream files, including any `src/dxvk` change from STUT-04 or SSAA-01.

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5

| Phase                                   | Plans Complete | Status      | Completed |
| --------------------------------------- | -------------- | ----------- | --------- |
| 1. Baseline and Stock Build             | 7/7            | Complete    | 2026-12-20 |
| 2. Smooth Keys-Off Base (M0)            | 0/3            | Not started | -         |
| 3. Frame Map and Alpha-to-Coverage (M1) | 0/3            | Not started | -         |
| 4. Scene-Only Supersampling (M2)        | 0/3            | Not started | -         |
| 5. LOD Bias, Profile, and Release (M3 + M4) | 0/3        | Not started | -         |
