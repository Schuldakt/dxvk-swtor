# Project Research Summary

**Project:** SWTOR DXVK fork (DXVK 3.2.1 tree, D3D9 front end)
**Domain:** Personal DXVK fork adding per-title image-quality options and stutter fixes for the 64-bit SWTOR DX9 client
**Researched:** 2026-12-20
**Confidence:** MEDIUM (HIGH for facts read from this tree; MEDIUM or LOW for external and runtime behaviour, which is unmeasured)

## Executive Summary

This is a single-user fork of DXVK 3.2.1's D3D9 front end for Star Wars: The Old Republic, targeting 3440x1440 at 180 Hz on an NVIDIA GPU with a 9800X3D and OBS. The aim is the look of driver-forced supersampling (4x MSAA plus transparency AA, configured through Profile Inspector) without its blurred UI text, reflective-surface flicker, or frame-rate cost, plus fixes for intermittent stutter. Stock 3.2.1 already absorbs most shader-compile stutter through graphics pipeline libraries and an on-disk shader IR cache. Per-title image-quality changes are normally made in the driver, not in a DXVK fork. No existing wrapper offers scene-only sample-rate shading, so that part is the genuinely new work.

The recommended approach is measure first, then build small. Run the Phase 0 baseline on the official 3.2.1 DLL and make the go/no-go call before any fork code exists. Build stock 3.2.1 from a WSL ext4 clone and confirm it matches the official DLL. Fix stutter with config and diagnosis before any feature code. Then add each image-quality feature behind its own key, in this order: forced alpha-to-coverage (M1) with render-state gating; a debug-only D3D9 state trace and frame map; the draw classifier; scene-only sample-rate shading (M2); and scene-only LOD bias (M3) only if the stock global bias fails. With every key unset, the build must behave like upstream. Every milestone ends in a tagged, playable build.

The main risk is that FORK-PLAN.md is wrong about the DXVK internals in several places that matter for the build order. Sample-rate shading is a per-shader compile flag, so "scene only" means two shader variants per pixel shader, and a naive cache key collides. Forced alpha-to-coverage removes the game's alpha test rather than adding to it. Shader hashes are not stable across settings changes. RenderDoc cannot see D3D9 render states. The most important unknown is whether SWTOR creates multisampled render targets under its in-game AA at all. If it does not, M1 and M2 have nothing to act on, so that check is the first gate. The build also has two blockers: the submodules are empty, and the shell scripts have CRLF line endings. See "Where FORK-PLAN.md Does Not Hold" below.

## Key Findings

### Recommended Stack

The build runs in WSL2 Ubuntu 26.04 with MinGW-w64 in its posix thread model, which is what upstream releases use. Build from an ext4 clone, not from `/mnt/c`, because 9p I/O is slow and the CRLF problem disappears. The four submodules (`include/vulkan`, `include/spirv`, `subprojects/dxbc-spirv`, `subprojects/libdisplay-info`) must be initialised before `meson setup` will run. The plan's package list omits `hwdata`, which is needed for libdisplay-info's PNP IDs.

Measurement uses PresentMon 2.5.1 or later and CapFrameX 1.9.x for frame times and percentile lows, with one tool and one percentile definition for every run. `DXVK_HUD` and `DXVK_LOG_LEVEL` are built in. Windows Performance Toolkit is already installed for CPU sampling. Because the tree emits DWARF-4 in the PE rather than PDB, symbolising profiles needs `addr2line` on the debug DLL, or `cv2pdb` (unverified on this DLL), or an llvm-mingw build for attribution only. Never take performance numbers from an llvm-mingw or debug build.

**Core technologies:**

- **MinGW-w64 GCC 13 (posix), via `package-release.sh`:** produces `x64/d3d9.dll`; matches the upstream release path, so it is the build used for performance numbers.
- **Meson 1.10.1 and Ninja, glslang 16.x, `hwdata`:** meet the tree's floors; the subproject floors cannot be checked until submodules are initialised.
- **DXVK diagnostics (`DXVK_HUD=compiler`, `DXVK_SHADER_CACHE_PATH`, `DXVK_CONFIG`):** cover compile-stutter attribution, cold and warm cache control, and per-run overrides without editing `dxvk.conf`.
- **RenderDoc 1.45 (with "Capture Child Processes"):** captures pass structure and GPU timing through DXVK's Vulkan output, but has no D3D9 state view.

### Expected Features

**Must have (table stakes):**

- Phase 0 numbers on the three configurations (A native with Profile Inspector MSAA, B stock with in-game AA, C = B plus global sample-rate shading), with repeated interleaved runs and a noise estimate.
- A self-built unmodified DLL that matches the official 3.2.1 release within noise, so later regressions can be isolated.
- Stutter diagnosis from a fixed two-pass route, with cold and warm cache states labelled, and config-only fixes tried before code.
- Forced alpha-to-coverage on alpha-tested foliage, restricted to GREATER and GREATEREQUAL, with alpha blend off and a multisampled RT0.
- Scene-only sample-rate shading that leaves UI text pixel-identical, with a per-hash exclusion list.
- Every feature off by default, with the classifier doing no work when all keys are unset.

**Should have (differentiators):**

- Shader-side alpha re-centring for A2C (`a' = (a - ref) / fwidth(a) + 0.5`), built only if foliage thins at distance.
- Auto LOD bias from sample count (about -0.5 x log2(samples)), applied only to draws that are actually supersampled.
- Per-key HUD or log line showing active options and classification counts.

**Defer (v2+):**

- Pipeline pre-warming (high cost; needs a `src/dxvk` seam; decide only after diagnosis).
- Fractional `minSampleShading` (hard-wired to 1.0 in `src/dxvk/dxvk_graphics.cpp`; a backend change).
- Hot-reload of hash lists, hotkeys, higher-than-game MSAA, streaming frame-cap preset.
- Anti-features to avoid: post-process AA or sharpening inside DXVK, async draw-skipping, hard-coded SWTOR checks in feature code, per-draw hashing, and changes to `src/dxvk` for image-quality work.

### Architecture Approach

The design keeps the image-quality logic in the D3D9 front end. A new `D3D9DrawFilter` (in `src/d3d9/d3d9_draw_filter.{h,cpp}`) classifies draws into scene, UI, post or excluded. It runs lazily in `PrepareDraw` when a new `D3D9DeviceDirtyFlag::DrawFilter` is set by existing state setters, and the result is cached as a plain value. Classification runs on the app thread. The CS lambdas receive the decision by value and never read classifier state. Per-shader exclusion bits are computed once when the shader is created, so no hashing or string work happens at draw or bind time. Configuration keys are added to `D3D9Options`. Hash lists are read once from `dxvk.conf` as comma-separated strings, because the config system has no list type. The `swtor.exe` profile is one entry in `g_profiles`. User `dxvk.conf` keys override profile values, because `Config::merge` does not overwrite existing keys.

**Major components:**

1. **`D3D9Options` additions and the SWTOR profile entry:** parse keys once; enable features for `swtor.exe` only.
2. **`D3D9DrawFilter` (new files):** a pure function from state inputs to a draw class and two feature bits; owns the exclusion sets.
3. **Shader variant selector:** holds the sample-rate-shading twin of each pixel shader and the fixed-function ubershader, and selects one at bind time.
4. **Device hooks (single lines in upstream files):** the dirty-flag sets, the `UpdateAlphaToCoverangeAndAlphaTest` call that already runs on RT0 and alpha-test changes, and the sampler bias read in `BindSampler`.

### Critical Pitfalls

1. **In-game AA may not create multisampled targets.** M1 and M2 only act on multisampled targets. Old forum reports conflict on whether SWTOR's AA uses MSAA or an INTZ depth path that cannot be multisampled. **Prevention:** establish which render targets are multisampled, and at which in-game AA levels, before any fps capture. Treat "A versus B" as driver AA versus the game's own AA, not a like-for-like comparison.

2. **Sample-rate shading is baked into the compiled fragment shader, not draw state.** `forceSampleRateShading` sets a compile flag once in `InitShaderOptions` (`src/d3d9/d3d9_device.cpp:7867`). That flag drives sample interpolation in the IR and the pipeline's `sampleShadingEnable`. **Prevention:** a per-draw "scene only" mode needs two compiled variants per pixel shader, created lazily for scene shaders only. The D3D9 module key (`d3d9_device.cpp:8008-8014`) hashes bytecode and `D3D9ShaderOptions` but not `m_dxvkShaderOptions`, so two variants would collide. The variant needs a salted key, and the base key must stay byte-identical.

3. **Forced alpha-to-coverage removes the game's alpha test.** The existing path sets `alphaTestEnabled = ALPHATESTENABLE && !m_atocEnabled` (`d3d9_device.cpp:6922`). Coverage then comes from raw output alpha, not alpha against the game's reference. **Prevention:** restrict forced mode to GREATER and GREATEREQUAL, blend off, multisampled RT0, and an exclusion list. Re-centring needs a new IR rewrite in `D3D9ShaderLowerLegacyInputPass`. It is not a config hook.

4. **Shader hashes are unstable identities.** The hash covers `D3D9ShaderOptions` as raw struct bytes. It changes with `d3d9.floatEmulation` (auto-selected from the driver), SWVP mode, and the samplers-as-spec-constants setting. It also changes with any upstream edit to that struct, and with game patches or the "Shader Complexity" setting. Unknown hashes fall back to "scene", so drift fails silently. **Prevention:** pin the settings, record them with every list, log a match count at startup, and regenerate lists with the same code that consumes them.

5. **Classifier threading and per-draw cost.** The main thread is the bottleneck, and the CS thread runs behind it. **Prevention:** classify only on state change; pass results by value; keep exclusion sets immutable after creation. Measure 1% lows with all keys unset. A milestone fails if they drop more than 10%.

6. **Phase 0 compares uncontrolled variables.** Descriptor-heap selection depends on driver version and on the tree's Blackwell heuristic (`dxvk_device_info.cpp:518-521`). Driver profile settings for presentation, overlays and OBS all affect the result. **Prevention:** back up the Profile Inspector profile, use one overlay setup for every config, log the descriptor path and driver version with every capture, and separate HUD-on diagnosis runs from HUD-off measurement runs.

7. **RenderDoc cannot show D3D9 state.** It captures the Vulkan stream, where `ALPHATESTENABLE`, `ALPHAFUNC`, `ALPHAREF` and `ADAPTIVETESS_Y` do not appear. Attaching through the launcher also needs child-process capture. **Prevention:** add a debug-build, config-gated D3D9 state trace in the fork, and use RenderDoc for pass structure and GPU timing.

8. **Build traps.** The `.sh` files are CRLF under `core.autocrlf=true`, so `package-release.sh` fails under WSL. The submodules are empty. `package-release.sh` hard-codes `--buildtype release`, so the debug build needs a manual `meson setup`. The tree is 3.2.1 with no tags, so `git describe` fails. **Prevention:** build from a WSL ext4 clone, add a `.gitattributes` forcing LF on `*.sh`, initialise submodules, tag locally, and select the posix compiler variant.

## Implications for Roadmap

### Where FORK-PLAN.md Does Not Hold

These corrections affect the build order and should be read before the phase list. Each one is supported by at least two research files unless marked otherwise.

1. **Sample-rate shading is a shader variant problem, not a hook.** A per-draw scene-only mode means a second compiled variant of each pixel shader and of the fixed-function ubershader (`d3d9_fixed_function.cpp:121`), selected at bind time with the classifier's cached result. The variant needs a salted module key. Variants are a distinct pipeline family, so the extra pipelines need GPL active to avoid inline compile stalls. Confirm this in the log line "Graphics pipeline libraries supported" before relying on it.
   - **Open disagreement:** ARCHITECTURE.md and FEATURES.md treat the variant as front-end only (`src/d3d9/d3d9_shader.*`, `d3d9_fixed_function.*`, `d3d9_device.cpp`). PITFALLS.md says the variant "may need a small, isolated change in `src/dxvk`". Resolve this in the M2 design note before implementation. If a `src/dxvk` change is needed, PROJECT.md's "Vulkan backend untouched" decision must be amended explicitly.

2. **Forced A2C removes the game's alpha test rather than adding to it.** The coverage is the raw alpha, so there is no reference to re-centre against without a new shader rewrite. Forced mode must be gated by alpha function, blend state and target sample count, and that gating needs frame-map data. It cannot be done blind.

3. **M1 needs render-state gating, not the classifier.** The base force is one condition in `UpdateAlphaToCoverangeAndAlphaTest` (`d3d9_device.cpp:6893-6927`) plus a key. The plan's order, which puts M1 after the classifier, is wrong: FEATURES.md notes M1 can ship first. PITFALLS.md still requires the alpha-function and blend gates, which should come from the frame map.

4. **Shader hashes are not a stable identity.** The hash depends on float emulation, SWVP mode and the struct layout (see Pitfall 4). ARCHITECTURE.md suggests retaining the existing `DxvkShaderHash` on `D3D9CommonShader` and recording the settings beside it. PITFALLS.md suggests a separate bytecode-only hash computed at creation. Both avoid per-draw hashing. Choose one in the classifier design. Whichever is chosen, the lists must be regenerated with the same code.

5. **Stock LOD bias already skips single-mip textures, so M3 may not be needed.** The bias applies only where the texture has several mips and a mip filter (`d3d9_device.cpp:7231-7250`). Single-mip UI textures are untouched. Test the stock `d3d9.samplerLodBias` first. PITFALLS.md adds that multi-mip depth-compare samplers may also receive the bias. Check this during the frame map. A scene-only version depends on M2's labels, and it rebinds samplers on every label flip.

6. **Pipeline pre-warming is mostly already done.** Shader-level compile is already queued at creation (`d3d9_shader.cpp:1188-1199`, `dxvk_pipemanager.cpp:302-309`). Replaying state vectors needs an unexported path into `src/dxvk`. Build it only if the diagnosis shows first-pass spikes that persist with a warm shader cache and GPL active.

7. **The in-game AA and MSAA premise is unverified.** Phase 0a must check this first. If SWTOR does not create multisampled targets, M1 and M2 are void, and the roadmap must stop and re-plan.

8. **The 3.2.1 tree differs from the plan's "3.0" references.** The plan's `v3.0` branch point, its MSVC question (closed in favour of MinGW), its `cachedDynamicBuffers` option (removed; `allowDirectBufferMapping` and related options remain), and its `D3D9DeviceFlag` name (actually `D3D9DeviceDirtyFlag`) are all superseded. The comparison DLL must be the 3.2.1 release.

9. **The build needs more setup than the plan lists.** Initialise submodules. Select the posix compiler variant. Install `hwdata`. Use `--dev-build` and a manual debugoptimized `meson setup`. Tag locally. Fix line endings.

10. **Stutter fixes come before features.** PROJECT.md already requires this. Diagnosis with cold and warm cache labels must come first. Two cache traps apply: `DXVK_SHADER_DUMP_PATH` disables the shader cache, so dump runs cannot be used for timing; and any fork change alters the cache key, so the first run after a rebuild is cold.

### Suggested Build Order

Each step ships independently and is gated. Gates marked **author** are manual captures or decisions the author performs.

**Phase 0a: Verify the MSAA premise (author, no fork code).**
- Establish which render targets are multisampled under each in-game AA level. Options: RenderDoc on the official DLL, reading Vulkan image sample counts (a MEDIUM-confidence inference that this works), or a temporary logging build later.
- Gate: if no multisampled scene targets exist under any game setting, stop and re-plan M1 and M2.

**Phase 0b: Baseline and go/no-go (author, official DLL).**
- Record the NVIDIA driver version and GPU generation. Check the descriptor path in the log. Back up the Profile Inspector profile.
- Run A, B and C at the three fixed spots, interleaved, at least three runs each. Measure A's spread to estimate noise. Use one frame-time tool and one percentile definition. Take screenshots of UI text, the reflective floor and foliage under C.
- Gate: author go/no-go. This is a decision checkpoint, not an automatic rule.

**Phase 1: Toolchain and stock build (author plus agent).**
- Create the WSL ext4 clone. Install packages and select the posix compiler. Initialise submodules. Tag locally. Build with `package-release.sh ... --dev-build`. Build the debugoptimized variant manually.
- Log the DLL hash at each session start. Confirm that the `logBindingModel` line matches the official DLL.
- Gate: a Fleet capture within noise of configuration B. Define the rebase checklist here.

**Phase 2: Stutter diagnosis and config-only M0 (author, no code).**
- Run the two-pass route on DXVK and one pass on native DX9. Label every capture cold or warm. Use `DXVK_HUD=compiler` to attribute compile activity.
- Test the config matrix: `maxFrameLatency`, `presentInterval`, a single frame limiter, FSE versus windowed, `numCompilerThreads`, the buffer options, `enableGraphicsPipelineLibrary`, Reflex, `tearFree`. Remove `forceSampleRateShading` and `maxFrameLatency=1` first, then add them back one at a time.
- Gate: the diagnosis table. Pre-warming is considered only if first-pass spikes persist with a warm cache and GPL active.

**Phase 3: Fork plumbing with all keys off (agent).**
- Add the new `D3D9Options` keys, a list splitter helper, and the `swtor.exe` profile entry. Place the profile entry at a stable anchor in a fork-only location, not in the middle of the upstream table.
- Retain the shader hash on `D3D9CommonShader` and add a debug-level log line when a pixel shader binds. Add the debug-only, config-gated D3D9 state trace.
- Gate: a keys-unset run matches stock within noise. Confirm the profile is applied at startup from the log.

**Phase 4: Frame map (author captures, agent analysis).**
- RenderDoc for pass structure and GPU timing, with the shader dump in a dedicated run. The fork's state trace for alpha-test tuples, blend state, RT sample counts, `ADAPTIVETESS_Y` writes, mip counts, and pass identification.
- Test the stock `samplerLodBias` against UI and atlas textures here. This is a config-only test.
- Gate: `docs/swtor-frame-map.md` answers all six questions, with shader hashes listed per category.

**Phase 5: M1 forced alpha-to-coverage (agent, author test).**
- Add `forceAlphaToCoverage` as one OR term in `UpdateAlphaToCoverangeAndAlphaTest`. Gate it on GREATER or GREATEREQUAL, blend off, multisampled RT0, and an optional per-hash disable list.
- Check whether SWTOR already writes the NVIDIA ATOC state. If it does, the forced mode is partly redundant for those draws.
- Re-centring (a shader rewrite using `fwidth`) is a separate, optional sub-step, built only if thinning is visible.
- Gate: foliage at in-game AA High compared with native 4x transparency AA, at under 5% cost. Expect 4x MSAA's five coverage levels and visible banding.

**Phase 6: Draw classifier, logging only (agent).**
- Add `D3D9DrawFilter`, the `DrawFilter` dirty flag (five spare bits), and evaluation in `PrepareDraw`. Stage (a) classifies by RT0 multisampling, depth and alpha state. Stage (b) adds precomputed per-shader exclusion bits from config.
- Behaviour does not change. The classifier logs counts per frame at info level.
- Gate: the labels match the RenderDoc captures on the six frame-map spots.

**Phase 7: M2 scene-only sample-rate shading (agent, author test).**
- Write the design note first. It must settle: front-end variant versus a `src/dxvk` change (see the open disagreement above); the salted key; lazy variant creation; and the GPL check.
- Implement the salted second variant per pixel shader, the fixed-function second ubershader, bind-time selection on class change, and the exclusion list.
- Gate: text pixel-identical to supersampling off; the reflective floor does not flicker in motion; Fleet 1% lows above 100 fps. Count variants and compile time with M2 on and off.

**Phase 8: M3 scene-only LOD bias (conditional).**
- Build only if Phase 4 shows the stock bias harms UI or atlas textures. Depends on Phase 7's labels, so the bias applies only to scene and supersampled draws.
- Rebinds samplers on class flips. Exclude depth-compare samplers. Key atlas exclusion on texture properties, not pixel-shader hash, because a hash excludes every texture the shader samples.
- Gate: sharper ground and walls at mid distance with no shimmer while moving.

**Phase 9: M0 pre-warming (conditional decision gate).**
- Only if Phase 2's diagnosis demands it. Requires an explicit decision to add a seam in `src/dxvk`, recorded in PROJECT.md Key Decisions, with a rebase-cost estimate.

**Phase 10: M4 profile, README and capture checks.**
- Finalise the profile values. Write the README covering install, keys and hash-list updates. Verify OBS game capture, alt-tab, resolution changes and loading-screen transitions. Tag the playable build.

### Phase Ordering Rationale

- Phase 0a precedes everything because the M1 and M2 premise depends on it. Phase 0b precedes all fork code because the go/no-go decision depends on it.
- Phase 1 precedes any fork code because it provides the stock comparison build that isolates later regressions.
- Phases 2 and 3 precede M1 because stutter fixes are required first (PROJECT.md), and the plumbing must be byte-identical to upstream before any feature is enabled.
- M1 precedes the classifier because it needs only render-state gating. Its gates still depend on frame-map data (Phase 4).
- The classifier (Phase 6) precedes M2 and M3 because both use its labels. M3 follows M2 because the scene-coupled bias depends on supersampled draws.
- Pre-warming is last and conditional, because it is the largest item and the one most likely to leak into `src/dxvk`.

### Research Flags

**Needs deeper research or a design note during planning:**

- **Phase 7 (M2):** The largest unknown. The front-end-only versus `src/dxvk` question is unresolved. Needs the design note, plus the `InitShaderOptions` and `CreateFixedFunctionFS` paths checked against the variant plan.
- **Phase 4 (frame map):** Tooling unknowns. RenderDoc with the launcher and with `VK_EXT_descriptor_heap` (RenderDoc 1.45 is unverified on this). PresentMon's visibility of DXVK's Vulkan present path. Whether the launcher starts the game from `retailclient`, which affects `dxvk.conf` lookup.
- **Phase 5 (M1):** Whether SWTOR already writes the ATOC state, and whether foliage is alpha-blended as well as alpha-tested. Re-centring needs the `dxbc-spirv` lowering code, which is not checked out.
- **Phase 1:** Subproject `meson_version` and the glslang floor cannot be checked until submodules are initialised.
- **Phase 9 (pre-warm), if triggered:** Needs the pipeline key, the `DxvkDevice` seam design, and a cv2pdb or llvm-mingw test if profiling is used.

**Standard patterns (skip research-phase):**

- **Phase 2 (config matrix):** No code. Existing options are documented in `dxvk.conf`.
- **Phase 3 (plumbing):** Follows existing patterns in `d3d9_options.cpp`, and the profile table pattern in `config.cpp`.
- **Phase 6 (classifier skeleton):** Follows the existing dirty-flag pattern used by `MultiSampleState` and `AlphaTestState`. Its inputs are the frame map, not research.
- **Phase 1 (build):** Well-documented path, once the line-ending and submodule traps are handled.

## Confidence Assessment

| Area         | Confidence | Notes |
| ------------ | ---------- | ----- |
| Stack        | MEDIUM     | Build facts are HIGH (read from `meson.build`, `package-release.sh`, `.gitmodules` and `apt-cache` output). Measurement and profiling tool behaviour with DXVK and DWARF is MEDIUM or LOW (cv2pdb on this DLL, PresentMon on Vulkan present, RenderDoc 1.45 coverage). |
| Features     | MEDIUM     | Tree facts are HIGH. Technique literature is MEDIUM (Golus and Wyman via search snippets, not full text). The SSAA LOD rule comes from 2010-2012 community sources (LOW-MEDIUM). SWTOR's own frame behaviour is unknown until Phase 4. |
| Architecture | HIGH for tree facts, MEDIUM for designs | Line-level claims were read directly. The alpha re-centring and pre-warm conclusions depend on the empty `dxbc-spirv` submodule. The front-end versus `src/dxvk` question for M2 is unresolved between the files. |
| Pitfalls     | MEDIUM     | Most code-based pitfalls are HIGH. The MSAA-under-in-game-AA premise, the stability of hashes across game patches, and the launcher and patcher behaviour are all unverified. Several community sources are old or conflicting. |

**Overall confidence:** MEDIUM. The code-level plan is well grounded. The go/no-go and feature viability depend on runtime facts nobody has measured yet.

### Gaps to Address

- **Whether SWTOR creates multisampled targets under its in-game AA:** Phase 0a. Blocks M1 and M2. If the answer is no, re-plan before writing any code.
- **Which in-game AA levels produce which sample counts:** Phase 0a, recorded against the done-criterion for M1 ("in-game AA High").
- **Whether the UI draws to a non-multisampled target:** Phase 4. If it does, the M2 classifier mostly reduces to a formality. Expected to be true, but unverified.
- **Whether SWTOR already writes ATOC or `A2M1`, and whether foliage is also alpha-blended:** Phase 4 trace. Determines whether M1's force is redundant and whether the blend gate matters.
- **The `dxbc-spirv` alpha-test lowering and the front-end versus `src/dxvk` question for M2:** Phase 1 (initialise submodules) and the M2 design note. Required before the re-centring and SRS designs can be finalised.
- **Hash identity scheme:** Phase 3 design decision. Choose between retained `DxvkShaderHash` and a bytecode-only hash. Regenerate lists with the same code.
- **Profile precedence:** ARCHITECTURE.md reads the code as user `dxvk.conf` overriding the profile (`dxvk_instance.cpp:32-33`, `config.cpp:1557-1560`). FEATURES.md left this open. Confirm from the startup log in Phase 3.
- **Whether PresentMon and CapFrameX track DXVK's Vulkan swapchain on this OS build, and what present mode they report:** Phase 0b. If not, fall back to `DXVK_HUD=frametimes` and state the measurement point explicitly.
- **GPU generation and descriptor path:** Phase 0b. If the card is a 50-series Blackwell, the descriptor model changes CPU cost, and the baseline must record it. Forcing `enableDescriptorHeap=True` is an experiment, not a default.
- **Launcher behaviour:** whether a repair or patch removes or replaces `d3d9.dll`; whether the launcher sets the working directory (which decides `dxvk.conf` lookup); whether direct launch works. Keep a copy of the DLL and log its hash each session. Use `DXVK_CONFIG_FILE` if the working directory is unreliable.
- **Terms of service and anti-tamper:** No official statement found. The fork changes rendering only. Avoid any option that makes distant or hidden objects more visible than the stock client, because that could be read as an unfair advantage.
- **Interaction of A2C and sample-rate shading on the same draw:** Phase 7 verification (A2C on a per-sample-shaded draw).
- **cv2pdb on the large debug info:** Only needed if profiling must resolve symbols. Test once; fall back to `addr2line` or an llvm-mingw attribution build.
- **Driver-level SRS and ATOC behaviour under DXVK:** Not researched. Covered by the Phase 0b and Phase 7 measurements.

## Sources

### Primary (HIGH confidence: read directly from this tree or this repo's docs)

- `meson.build`, `meson_options.txt`, `package-release.sh`, `build-win64.txt`, `README.md`, `dxvk.conf`, `.gitmodules`, `git ls-files --eol`
- `src/d3d9/d3d9_device.cpp` (alpha-to-coverage about 6893-6944; sampler bind 7188-7266; `InitShaderOptions` 7863-7868; module key 8008-8014; `SetRenderTarget` 1755-1821; `PrepareDraw` 7354)
- `src/d3d9/d3d9_options.cpp`, `src/d3d9/d3d9_options.h`, `src/d3d9/d3d9_shader.{h,cpp}` (1178-1222), `src/d3d9/d3d9_fixed_function.cpp:121`, `src/d3d9/d3d9_device.h` (`D3D9DeviceDirtyFlag` 58-88)
- `src/dxvk/dxvk_graphics.cpp` (381-397, 487-535, 1109-1139), `src/dxvk/dxvk_shader_ir.cpp` (190-191, 2093-2096), `src/dxvk/dxvk_context.cpp` (6850-6855, 9142-9150), `src/dxvk/dxvk_device.cpp` (39-40, 113-120, 524-541), `src/dxvk/dxvk_shader_cache.{h,cpp}`, `src/dxvk/dxvk_pipemanager.cpp` (180-181, 302-327), `src/dxvk/dxvk_device_info.cpp` (504-527)
- `src/util/config/config.cpp` (`g_profiles` 19-22; `findProfile` 1431-1449; `parseUserConfigLine` 1501-1546; `merge` 1557-1560)
- `.planning/PROJECT.md`, `.planning/codebase/ARCHITECTURE.md`, `.planning/codebase/CONCERNS.md`, `FORK-PLAN.md`, `AGENTS.md`

### Secondary (MEDIUM confidence)

- DXVK 3.0 release notes (newreleases.io and Phoronix), point releases 3.0.1 and 3.0.2 (Phoronix)
- RenderDoc capture dialog and Vulkan support docs (renderdoc.org); RenderDoc 1.45 date from a SourceForge mirror
- PresentMon releases (GameTechDev/PresentMon); CapFrameX releases (CXWorld/CapFrameX)
- llvm-mingw releases and README; cv2pdb releases (rainers/cv2pdb)
- Ben Golus, "Anti-Aliased Alpha Test: The Esoteric Alpha To Coverage" (read via search snippets only)
- Wyman, "Improved Alpha Testing Using Hashed Sampling" (NVIDIA Research)
- Valve Developer Community, "Alpha to coverage"
- lisyarus, "Exploring ways to mipmap alpha-tested textures"
- gamegpu, DXVK 2.7.1 D3D9 MSAA fix note (cited for the MSAA-regression possibility; weak source)

### Tertiary (LOW confidence: needs validation before relying on it)

- 3DCenter, Profileditor supersampling article (2010-era source for the -0.5 x log2(N) LOD rule)
- PC Games Hardware, GeForce driver 310.33 SGSSAA LOD note (2010-2012)
- DXVK-GPLALL release notes (fork-authored; upstream rationale for the state-cache removal unconfirmed)
- Intel community thread on VTune and MinGW DWARF (dated)
- SWTOR forum threads and guides on lag, stutter, AA and `d3d9.dll` placement (EA forums, ReShade forum, PCGamer, PCGH, gamerblurb). Conflicting and uncited. Used only to flag questions, not as facts.
- General DXVK and driver knowledge (dgVoodoo2, ReShade and vkBasalt capability statements; MSAA and Vulkan details marked MEM in the pitfalls file)

---

_Research completed: 2026-12-20_
_Ready for roadmap: yes, with Phase 0a as a hard gate. The roadmap must keep Phase 0a and 0b ahead of any fork code, and must not schedule M1 or M2 until the MSAA premise is confirmed._
