# Domain Pitfalls

**Domain:** Private DXVK 3.2.1 fork (D3D9 front end) adding SWTOR-specific image quality (forced alpha-to-coverage, scene-only sample-rate shading, scene-only LOD bias), stutter fixes and a `swtor.exe` profile. Target: 3440x1440@180, NVIDIA, OBS capture.
**Researched:** 2026-12-20

## How to read confidence tags

- **[CODE]** read directly in this tree (file and line given). Treat as HIGH, but re-check after every rebase.
- **[WEB-M]** web source, MEDIUM. **[WEB-L]** forum or guide of unknown quality, LOW.
- **[MEM]** from general knowledge of DXVK or drivers and not verified here, LOW to MEDIUM. Verify before relying on it.
- **[UNVERIFIED]** plausible, no source found. These are test hypotheses, not facts.

Phase names used below: **P0** baseline, **P1** toolchain, **M0** stutter diagnosis and fixes, **P2** frame map, **CLS** classifier, **M1** alpha-to-coverage, **M2** scene sample-rate shading, **M3** LOD bias, **M4** profile and polish, **ALL** every phase and every rebase.

---

## Critical Pitfalls

Mistakes that cause a wasted milestone, a rewrite, or a wrong go/no-go.

### Pitfall 1: Assuming SWTOR's in-game AA creates MSAA render targets

**What goes wrong:** M1 and M2 both only act on multisampled targets. FORK-PLAN.md states that in-game AA "sets the MSAA sample count on the scene targets". Nothing in the repo or the sources found confirms this. If in-game AA is a post-process filter, or MSAA is only used when no depth texture is read, then configuration B and C have no multisampled targets. Alpha-to-coverage and sample-rate shading then do nothing, and Phase 0 would compare driver-forced MSAA (A) against no MSAA (B).
**Why it happens:** D3D9 cannot sample multisampled textures, and engines that read depth through an INTZ-style texture often cannot also use MSAA depth. A ReShade forum report ties SWTOR missing AA to the "replacement with INTZ format" setting [WEB-L: https://www.reshade.me/forum/troubleshooting/6044-solved-problem-with-swtor]. A PC Gamer guide says live TOR does not allow AA forced from the NVIDIA control panel, and a PCGH guide says Inspector-forced SGSSAA works [WEB-L]. These conflict and are old. DXVK 2.7.1 notes mention an MSAA fix that made AA effective again in several D3D9 games, so earlier DXVK builds may have silently lost MSAA [WEB-M: gamegpu DXVK 2.7.1 article].
**Consequences:** Phase 0 conclusions are invalid. Months of M1/M2 work could target a state that never occurs in this game.
**Prevention:**
- Make "which render targets are multisampled, and on which in-game AA level" the first fact established. In P0, before any fps capture, run B with `DXVK_LOG_LEVEL=info` (or a one-line temporary log in `CreateRenderTarget`/`CreateTexture` on `Desc.MultiSample`) and record every MSAA surface with format and size.
- Record the in-game AA levels (Low/Medium/High) against the sample counts they produce. M1's "in-game AA High" done-criterion depends on this.
- Treat A vs B as "driver AA vs the game's own AA", not a like-for-like. State this in the P0 write-up.
**Detection:** HUD or log shows no `MultiSample >= 2` surfaces; config C looks identical to B (no change in GPU time or image).
**Phase:** P0 (first), P2 (confirm).

### Pitfall 2: Sample-rate shading is a shader compile flag here, not draw state

**What goes wrong:** The plan imagines a per-draw switch consulted from `d3d9_device.cpp`. In this tree it is not one [CODE]:
- `forceSampleRateShading` sets `DxvkShaderCompileFlag::EnableSampleRateShading` once in `InitShaderOptions()` (`src/d3d9/d3d9_device.cpp:7867-7868`).
- That flag makes the IR pass call `enableSampleInterpolation()` on fragment inputs (`src/dxvk/dxvk_shader_ir.cpp:2093-2096`) and sets `DxvkShaderFlag::HasSampleRateShading` on the shader (`dxvk_shader_ir.cpp:190-191`).
- The pipeline then sets `sampleShadingEnable = VK_TRUE, minSampleShading = 1.0` from that shader flag (`src/dxvk/dxvk_graphics.cpp:381-384`).

So per-sample behaviour is baked into the compiled fragment shader and the pipeline. A "scene only" mode needs two compiled variants of every pixel shader (per-pixel and per-sample), selected per draw. Doing that touches `src/dxvk` (shader flags, pipeline key), which breaks the "Vulkan backend untouched" rule, or needs a D3D9-side second shader module per PS.
**Why it happens:** The D3D11 front end uses the same flag at device level (`d3d11_device.cpp:2778`). There is no existing per-draw hook.
**Consequences:**
- Doubled shader conversion and pipeline compilation for scene pixel shaders. In 3.x, conversion is slow enough that upstream added an on-disk shader cache [WEB-M: v3.0 release notes via newreleases.io; CODE: `dxvk_device.cpp:39-40`, `dxvk_shader_cache.cpp`]. A new variant means first-use stutter on every pixel shader the player meets.
- **Cache-key collision (the dangerous part):** the D3D9 in-memory shader key is `md5(bytecode || raw bytes of D3D9ShaderOptions)` (`d3d9_device.cpp:8008-8014`). It does not include `m_dxvkShaderOptions`, where the sample-rate flag lives. Two variants of the same PS would share a key, and `m_shaderModules->GetShaderModule` would return whichever was built first. The on-disk cache is keyed by name plus `createInfo` and would distinguish them, so the two caches would disagree.
- Wrong variants are silent. Text could be supersampled while the log shows nothing.
**Prevention:**
- Before writing M2, write a one-page design note choosing between (a) a per-variant shader key that includes the flag, with variants created lazily on first scene use, or (b) a pipeline-state route (`sampleShadingEnable` without sample-interpolated inputs) and a check of what Vulkan then does to input interpolation. Do not assume (b) is equivalent to HLSL `sample` interpolation [UNVERIFIED].
- Accept that M2 may need a small, isolated change in `src/dxvk` and amend the "backend untouched" constraint explicitly rather than quietly. Record it in PROJECT.md Key Decisions.
- Create the second variant lazily, only for pixel shaders first used in a scene draw, so UI and post-process shaders never get one.
- Add a log line (debug build) per created variant, with the key, so duplicates and collisions are visible.
**Detection:** Compile HUD busy after enabling `scene` mode; two shader-dump files that differ but share a name; text blurry even though excluded.
**Phase:** CLS and M2. Resolve in the M2 design step, not mid-implementation.

### Pitfall 3: Forced alpha-to-coverage removes the game's alpha test, it does not add to it

**What goes wrong:** The existing path turns ATOC on and turns the shader alpha test off in the same step [CODE `d3d9_device.cpp:6893-6927`]: `alphaTestEnabled = ALPHATESTENABLE && !m_atocEnabled`. With ATOC forced, the game's alpha reference and compare function (`D3DRS_ALPHAREF`, `D3DRS_ALPHAFUNC`) stop being applied. Coverage comes only from the output alpha.
**Consequences:**
- Texels below the game's reference no longer discard. Instead they receive partial coverage. Foliage and fence cut-outs get faint fringes and halos.
- Alpha test is also used for things that are not cut-outs. Inverse compares (`D3DCMP_LESS`, `D3DCMP_EQUAL`) used for masks and dissolve effects, particles and decals that combine alpha test with alpha blend, and UI elements. ATOC on those draws gives wrong coverage, and with blending on it applies alpha twice (coverage and blend). The plan's "forced on when alpha test is enabled and the target is multisampled" is too broad.
- Thinning at distance: mip-filtered alpha drops below the reference, so the cut-out shrinks. The plan's "re-centre coverage on the game's alpha reference" requires re-introducing the reference as a shader-side scale of alpha. That conflicts with the existing path, which disables the alpha test code entirely. It also needs the reference as a constant, because the compare is currently a shader-side value, not a compile-time one [CODE: `AlphaTestState` dirty flag].
- ATOC is skipped when the pixel shader exports a sample mask (`dxvk_graphics.cpp:393`), so some shaders silently get no ATOC.
- Render target 0 without a usable alpha output (e.g. an X8 format, or a shader that writes alpha 1) gives all-or-nothing coverage. This is invisible at the point of the hook.
- The check is on RT0 only and the vendor test is `isAMD` for the AMD-specific switch (`d3d9_device.cpp:6901-6905`). On this NVIDIA setup only the `ATOC` render-state route is currently reachable. The hook must not depend on the vendor branches.
**Prevention:**
- Classify before forcing. Restrict forced ATOC to: alpha test enabled, `ALPHAFUNC` in {GREATER, GREATEREQUAL}, target multisampled, blend disabled (or an explicit allow-list), and exclude hashes. Make each condition a logged reason code in the debug build so misclassifications can be counted.
- In P2, log distinct `(ALPHAFUNC, ALPHAREF, blend enable, shader hash)` tuples per capture. That answers the plan's alpha-test question and also shows which non-foliage draws use alpha test.
- Keep the alpha reference path: apply `alpha' = (alpha - ref) * k + 0.5`-style re-centring in a clearly separated step. Test it on the thinning case before adding more heuristics.
- If the game already sets the NVIDIA ATOC render state itself, forced mode would be redundant for those draws. Check for `D3DRS_ADAPTIVETESS_Y` writes in the log [UNVERIFIED whether SWTOR does this].
**Detection:** Halos around leaf edges; sparse distant foliage; dissolve/particle effects missing or doubled; UI element edges eroded.
**Phase:** M1 (design and test), P2 (data).

### Pitfall 4: Shader hashes are not a stable identity across DXVK versions or game patches

**What goes wrong:** The plan treats the dumped shader hashes as "stable identifiers for materials" held in `dxvk.conf`.
**What the code does** [CODE `d3d9_device.cpp:8008-8014`]: the key is `md5(bytecode)` then `md5.update(&m_shaderOptions, sizeof(m_shaderOptions))`, wrapped in a `DxvkShaderHash` with stage and length.
- The raw struct bytes are hashed. Adding or reordering a field in `D3D9ShaderOptions` (`d3d9_shader.h:20`) in any upstream release changes every hash. Struct padding is included, and whether it is zeroed is not guaranteed [UNVERIFIED but a real risk for a hand-written hashing of a struct].
- The hash depends on config: `d3d9.d3d9FloatEmulation`, `isSWVP`, `forceSamplerTypeSpecConstants`. Changing any of those in the profile renames every shader.
- The 3.x hash is MD5 from `dxbc_spv::util::md5`. DXVK 2.x used a SHA-1 based key [MEM], so lists built on a 2.x dump are useless on 3.x.
- A game patch that recompiles shaders with a different compiler version changes the bytecode, and hashes with it. SWTOR's "Shader Complexity" option selects different variants, so it also changes the set [FORK-PLAN table].
**Consequences:** Exclusion lists silently stop matching. Per FORK-PLAN's fail-safe, unknown hash means "scene draw", so the failure shows up as the old flicker or blurry text, with no error. It looks like a bug in the classifier.
**Prevention:**
- The classifier computes its own identity: a hash of the bytecode only (not options), computed once when the shader is created, and stored as a field on the shader object. Do not reuse `DxvkShaderHash`. Put the same function in a small dump tool so the list is generated by the same code that consumes it.
- Store, with every list in `docs/swtor-frame-map.md`: DXVK version, fork commit, game build number, Shader Complexity value, and the hash function name.
- Add a startup self-check in the debug build: log how many configured hashes matched a live shader after N seconds of play. Zero matches should be a loud warning. This turns silent drift into a visible event.
- Prefer structural classification (target, state) over hashes wherever possible. Hash lists should only refine, never be the primary signal.
- Rule for rebases: if `D3D9ShaderOptions` or the hashing lines changed upstream, regenerate lists.
**Detection:** Match count falls to zero after a rebase or game patch; reflective floor flickers again.
**Phase:** CLS (design), P2 (record), ALL (rebase check).

### Pitfall 5: Classifier threading and per-draw cost

**What goes wrong:** The classifier reads app-thread state (`m_state`) but its result must reach the CS thread. Reading `m_state`, the shader table or config lists from inside an `EmitCs` lambda is a data race, because the CS thread runs behind the app thread [CODE/ARCH: lambdas capture by value; `d3d9_device.h:1228-1269`].
**Consequences:** Intermittent wrong classification that cannot be reproduced; or per-draw hash lookups on the single hot thread that cost more than 10% of 1% lows. The plan's own failure criterion (1% lows drop >10% with feature off) is easy to violate with `std::set<hash>` lookups on every draw.
**Prevention:**
- Classify only on the state changes that matter (`SetRenderTarget`, `SetDepthStencilSurface`, `SetPixelShader`, relevant render states, the existing `UpdateAlphaToCoverangeAndAlphaTest` call sites). Store the label as a small integer or bitmask in the device, and a precomputed per-shader flag (`isExcluded`) set at shader creation. A draw then reads one byte.
- Exclusion lists are read once at device creation into an immutable structure. No locks, no resizing afterwards.
- Pass the result to the CS thread by value, as part of the existing dirty-state emission (multisample, sampler bind), never by pointer to device state.
- Do not add dirty flags that trigger a full state rebind on each label change. Flipping scene/UI label at the UI boundary will happen a few times per frame; check that it costs a bounded number of emitted commands.
- Verify cost with the feature enabled and with all keys unset (the "identical to upstream" guarantee) in every milestone.
**Detection:** 1% lows worse with keys unset; profiler shows time in the classifier or in `std::unordered_*` lookup; rare corrupted classification under heavy load.
**Phase:** CLS, then every milestone.

### Pitfall 6: Phase 0 compares the wrong things (descriptor heap path, AA mechanism, overlays)

**What goes wrong:** Several uncontrolled differences between A, B and C make the go/no-go meaningless.
- **Descriptor heaps.** On NVIDIA the tree enables them only if driver >= 595.84 and `!m_hasMeshShaderDerivatives` (`dxvk_device_info.cpp:518-521`). The second term is used as a Blackwell detector, with a TODO to re-enable later [CODE; CONCERNS.md]. FORK-PLAN assumes a 595.84+ driver is enough. On a Blackwell GPU, DXVK B and C run the legacy descriptor-buffer path even with a new driver, and the release notes say heaps were meant to reduce the NVIDIA GPU-bound penalty [WEB-M: v3.0 notes]. Stutter and 1% lows measured on the fallback path may not represent the intended configuration. `dxvk.enableDescriptorHeap = True` exists as an override (`dxvk_options.cpp:10`, `dxvk.conf:448`) but the in-code comment says a Blackwell-specific problem exists with heaps and Steam pre-caching [CODE]. Treat forcing it as an experiment, not a default.
- **Driver profile leakage.** The `swtor.exe` Profile Inspector profile is loaded for every run. AA, AF and compatibility bits apply to DX9 only, but frame-rate limit, V-Sync, low-latency, power and G-SYNC style settings affect Vulkan presentation too [MEM, MEDIUM]. Config A's 4x MSAA/16x AF flags can also leave configuration B double-filtered if any DX9 override applies through the Vulkan path (it should not [MEM]).
- **Different AA mechanisms:** see Pitfall 1.
- **GPU vs CPU bound.** About 140 fps in A is likely main-thread limited, and a translation layer will not change that. A GPU-heavy feature (C, M2) can look free until the game is GPU bound in a different spot. Record GPU busy time alongside fps.
- **Overlays and capture.** `DXVK_HUD`, the NVIDIA overlay, OBS game capture and PresentMon itself all cost time and can alter present mode.
**Prevention:**
- Log which descriptor path DXVK chose and the driver version in every capture's metadata (Vulkan driver version string; check the DXVK info log lines).
- Before B/C runs, back up the Profile Inspector `swtor.exe` profile and restore NVIDIA defaults for presentation settings (limiter off, V-Sync controlled by one owner), then restore after. Store the exported profile with the captures.
- Use one overlay setup across all configs. Capture HUD-off runs for the numbers and HUD-on runs only for diagnosis.
- Capture and report GPU busy (PresentMon 2.x or CapFrameX) with fps.
- Keep a metadata file per capture: driver, descriptor path, in-game settings, `client_settings.ini`, config A/B/C, window mode.
**Phase:** P0 (setup), repeated each milestone.

---

## Moderate Pitfalls

### Pitfall 7: Measurement noise and wrong metrics in MMO hub areas

**What goes wrong:** The Fleet is a populated hub with network-driven player counts, animation streaming and server tick effects. A single 60-second capture per config, taken at different times, varies by more than the 10% threshold used for the decision.
**Details:**
- **Wrong column.** Frame-to-frame present intervals (`MsBetweenPresents`) measure CPU-side present calls. Use display-based timing (`MsBetweenDisplayChange`, or the equivalent display-latency columns in PresentMon 2.x or CapFrameX) for stutter. With a flip-model Vulkan swapchain versus a legacy D3D9 present, the two columns can diverge strongly [MEM].
- **PresentMon visibility of Vulkan presents.** Confirm the DXVK process is tracked at all and that `PresentMode` is reported (independent flip vs composed). Do this once before relying on any run [UNVERIFIED].
- **Percentile definition.** "1% low" differs between tools (average of worst 1% frames vs 99th percentile frame time). Pick one tool and one definition and use it for all configs.
- **Warm-up.** First visit includes compilation (Pitfall 11). Discard the first pass or report it separately.
- **VRR and limiters.** At 180 Hz with G-SYNC, uncapped output below refresh is fine, but any cap in game plus `d3d9.maxFrameRate` plus driver limit is a stacked limiter. One of them wins unpredictably.
**Prevention:**
- At least 3 runs per spot per config, interleaved A/B/C rather than all A then all B, so time-of-day population is spread. Report median and range. The plan's "within about 10%" decision needs a noise estimate: first run A twice and measure its own spread.
- Add a low-variance control spot: a personal stronghold, or an instanced area, with a fixed camera.
- Fixed route, fixed camera angle, same character and gear, same in-game time (SWTOR has no day/night in most zones, but weather and population do).
- Record the number of visible players for Fleet runs.
**Phase:** P0, M0, every milestone's performance check.

### Pitfall 8: Fullscreen, flip-model and present-path differences between native DX9 and DXVK

**What goes wrong:** Native DX9 and DXVK present differently. DXVK emulates exclusive fullscreen on a Vulkan swapchain; native D3D9 uses legacy exclusive or a composed/flip path. VRR behaviour, input latency, alt-tab and OBS capture all differ [FORK-PLAN table; MEM]. Windows 11 may also upgrade windowed DX9 presentation in some builds [UNVERIFIED, depends on OS build 10.0.26300].
**Prevention:** Test borderless and exclusive on both stacks in P0, as the plan says, but also record the reported present mode for each, and pick the configuration by 1% low and latency, not by average fps. Keep OBS game-capture vs window-capture constant. Re-test OBS after M4 because the capture hook interacts with Vulkan layers differently from DX9 [MEM].
**Phase:** P0, M4.

### Pitfall 9: Stutter blamed on DXVK that belongs to the game, or the reverse

**What goes wrong:** SWTOR has long-standing stutter and lag complaints on native D3D9 (EA forum threads on micro-stutter, lag, and `SMT` workarounds; generic guides recommending AA Low/Off and disabling SMT for swtor.exe [WEB-L: forums.ea.com threads, gamerblurb guide]). Those guides are thin and uncited. Time spent on pre-warming can be wasted if spikes come from asset streaming, network, or main-thread work.
**Prevention:**
- Follow the plan's native-DX9 control route, and classify each spike by whether it appears on pass 1 only, both passes, and native. Report spike share per class with a count, not an impression.
- Use a frame-time histogram with a spike threshold (e.g. > 2x median) so "choppy" becomes a number.
- Test `swtor.exe` affinity/SMT and Character Texture Atlasing on and off as game-side controls before touching code. Test with Windows power plan, and with the 9800X3D's V-Cache scheduling (the Game Bar/`amd3dvcache` driver path decides which CCD runs the game; this is a common hidden source of stutter on X3D parts [MEM]).
- Remove all optional keys first (plan step 1: `d3d9.maxFrameLatency` and `forceSampleRateShading` can each cause choppiness).
**Phase:** M0.

### Pitfall 10: Home-grown pipeline pre-warming duplicates what 3.x already does, and goes stale

**What goes wrong:** The plan's M0 item is a recorded-state pre-warm cache. DXVK 3.x already has:
- Graphics pipeline libraries (`dxvk.enableGraphicsPipelineLibrary`, default Auto, `dxvk.conf:436`) which turn most first-use compile into a fast link [CODE; WEB-M].
- An on-disk shader IR cache (`DxvkShaderCache`, enabled unless `DXVK_SHADER_CACHE=0` or `DXVK_SHADER_DUMP_PATH` is set, `dxvk_device.cpp:39-40`), added because conversion got slower [WEB-M].
- Ubershaders for fixed function with background optimised variants [WEB-M]. SWTOR is shader-based, so this matters little.
A custom pre-warm must reproduce the complete graphics pipeline key: shader pair, vertex input layout, render target formats and sample count, blend, depth/stencil, rasterizer state. Any DXVK version that changes the key invalidates the file, and a stale warm file can produce compile work for pipelines the game never uses. The D3D9 front end also does not know the pipeline key; it lives in `src/dxvk`, again conflicting with "backend untouched".
**Consequences:** Large code that adds startup CPU load on the same 8 cores the game is using, for a gain DXVK may already provide. Worse, running pre-warm during loading screens can itself cause hitches.
**Prevention:**
- Do not design pre-warming until the diagnosis table shows first-pass-only spikes that persist **with** the shader cache populated and GPL enabled. A first-pass spike only on a cold shader cache is a one-time cost, fixed by playing or by shipping a warm cache file [CODE/WEB-M].
- Try config first, in this order: confirm GPL is active (log), set `dxvk.numCompilerThreads` (value to measure; default 0 means auto) and confirm the HUD compiler counter returns to idle, keep the shader cache directory persistent (`DXVK_SHADER_CACHE_PATH`; on Windows check where it lands, the log warns if no path is found, `dxvk_shader_cache.cpp:118`).
- Note the shader cache is invalidated by anything that changes `createInfo` (for example, the M2 sample-rate variants). Expect a full cold start after each fork change; do not measure stutter during the first session after a rebuild.
- If pre-warming is still needed, warm **shader conversion** (feed bytecode seen last session into the cache at load time) before warming full pipelines. That depends only on hashes already in the cache key and is much more stable.
**Detection:** The compiler HUD stays busy during second-pass runs; the spike count on pass 2 equals pass 1.
**Phase:** M0.

### Pitfall 11: Measuring with the wrong cache state, and tools that disable the cache

**What goes wrong:** `DXVK_SHADER_DUMP_PATH` disables the shader cache entirely (`dxvk_device.cpp:39-40`). Any run made for the frame map is cache-less and shows exaggerated compile stutter. Conversely, a run made right after rebuilding the DLL, upgrading DXVK or changing driver has a cold shader cache and a cold driver pipeline cache (NVIDIA keeps its own).
**Prevention:** Label every capture cold or warm. For comparisons, run a warm-up pass, then capture. Never mix dump-enabled and normal runs in the same table. Keep the cache path fixed across official-DLL and self-built-DLL comparisons, or the cache from one build may serve or miss for the other (the cache is keyed by shader name and createInfo, so builds with the same flags can share it, which also means "official vs self-built" runs may not both be cold).
**Phase:** P1 (identical-build check), M0, P2.

### Pitfall 12: Negative LOD bias: where it applies, and what it breaks

**What happens in the code** [CODE `d3d9_device.cpp:7231-7250`]:
- The bias is only applied to samplers whose texture has multiple mips **and** a mip filter. Single-mip textures (typical UI, render targets) get a fixed LOD range and are unaffected by `samplerLodBias`. So the stock global option may already avoid blurring or shimmering UI. This supports the plan's "test the stock option first" and may make M3 unnecessary. Verify whether any SWTOR UI texture has mips (frame-map question 5).
- The sampler's total bias is the game's own `D3DSAMP_MIPMAPLODBIAS` plus `samplerLodBias`, then optional clamp via `d3d9.clampNegativeLodBias` (default false). A game that already sets negative bias on some materials gets doubled sharpening.
- Depth-compare samplers (shadow maps) go through the same branch if they have multiple mips. A negative bias on a shadow map is wrong; verify these are single-mip and exclude them if not.
- The bias is part of the sampler key, so scene-only bias creates a second set of sampler objects. The code already tracks live sampler count (`m_lastSamplerStats`), and Vulkan limits samplers [MEM: `maxSamplerAllocationCount`, often 4000 on NVIDIA]. With many texture slots across scene/UI variants this multiplies unique samplers; confirm headroom with the HUD.
- Sampler state is bound on sampler dirty, not per draw. A scene-only bias needs to re-bind all active samplers whenever the label flips (scene to UI to scene). A naive implementation causes a burst of `bindResourceSampler` commands at every UI boundary.
**Rendering effects:**
- Shimmer and moire on high-frequency textures. The rule of thumb for supersampled AA is a bias of about `-0.5 * log2(N)` for N samples per pixel, so about -1.0 at 4x. Using -1.0 with sample-rate shading off, or with only 2x MSAA, over-sharpens [MEM; plan's -0.5 to -1.0 range is consistent with 4x]. The bias must follow the in-game AA level.
- Anisotropic filtering: DXVK's `samplerAnisotropy` override applies when the minification filter is above point [CODE line 7238]. Bias with 16x aniso is partly cancelled by the hardware's own LOD selection and can increase shimmer along oblique ground. Test with aniso on and off.
- Atlas seams: texture atlases (Character Texture Atlasing, FORK-PLAN) bleed at tile edges when sampled at a lower mip than designed. A shader-hash exclusion cannot select atlas textures, because the bias acts on the sampler of a texture and a hash selects a pixel shader (which samples several textures). Excluding by hash excludes every texture that shader uses, including world textures. Plan on exclusion by texture properties (format, size, is atlas), or accept that "excluded" means the whole draw.
- Lightmaps and projected textures sampled by the same shader receive the same bias.
**Prevention:** Test global `samplerLodBias` first, with images of UI, character atlas seams and terrain. Only build M3 if it fails. If built, key the exclusion on texture or draw label and bound the number of sampler variants. Choose the bias per sample count.
**Phase:** M3 (decision gate right after M1), P2 (mip data).

### Pitfall 13: Sample-rate shading cost, correctness and what it does not fix

**What goes wrong:**
- Cost at 3440x1440 (about 4.95 M pixels): 4x per-sample shading runs about 19.8 M fragment invocations per full-screen layer. Overdraw-heavy scene (foliage, particles, transparent effects) multiplies this. Because the GPU load only rises where fragments are shaded, an expensive PS (specular, shadow sampling, bloom threshold) dominates. The plan's done-criterion "Fleet 1% lows > 100 fps" might be GPU-bound and invisible in the CPU-bound baseline. [MEM]
- Memory: 4x MSAA RGBA16F at this resolution is roughly 150 MB per colour target, plus depth, before DXVK's own resolve targets. Check VRAM budget with other capture tools active. [MEM, arithmetic]
- Per-sample shading is not specular-aliasing cure-all. Aliasing from normal-map mip filtering, shader precision or a bloom threshold on a single high value pixel is already present per-sample, and may become flicker if the samples differ. The plan notes flicker on reflective surfaces under driver SGSSAA; the likely mechanism (driver jitter applied to screen-space and projected texture lookups, versus DXVK sample-interpolated attributes) is not established [UNVERIFIED]. Do not promise it is fixed until the reflective floor is tested in motion.
- Projected reflection textures sampled with screen coordinates will, under per-sample shading, take different texels per sample. Whether this sharpens or flickers depends on the shader. Per-material exclusion handles it; the exclusion list is exactly the thing that breaks on hash drift (Pitfall 4).
- Derivatives and helper invocations: per-sample interpolation changes the quad layout over which derivatives are computed. With centroid-qualified inputs (D3D9 `centroid` or shader model 3 usage flags) the sample-interpolation pass interacts with the declared interpolation mode [MEM]. Test shaders that use `ddx/ddy` and centroid on a capture, and compare per-pixel versus per-sample output offline.
- **Multisample resolve and post-process.** D3D9 cannot sample a multisampled surface, so post-process draws read the resolved single-sample image, not multisampled data [MEM/D3D9 API]. The risk is different: post-process draws that target a single-sample surface still carry the "has sample-rate shading" flag if their pixel shader variant is the per-sample one, which keeps dynamic multisample state on for them (`dxvk_context.cpp:6850-6855`). Keep the second variant limited to scene draws (Pitfall 2).
- **Pipeline variants.** The extra state is small (fragment-output library: sample count and shading flag, `dxvk_graphics.cpp:487-535`), so the explosion is in fragment shader modules, not in whole pipelines [CODE reading, MEDIUM]. FORK-PLAN's "Low" likelihood for compile stutter understates it.
**Prevention:** Count shader variants created and compile time on first scene walk with M2 on and off; measure GPU time per pass (RenderDoc timing or timestamp queries) before and after; test reflective floor and bloom in motion; compare to native SGSSAA clips side by side.
**Phase:** M2, P2.

### Pitfall 14: Misclassifying scene vs UI vs post-process from D3D9 state

**What goes wrong:** Heuristics on render target, depth test and shader fail in predictable ways:
- UI drawn inside the scene (nameplates, health bars, world-space text, holograms, loading screens, character portrait render targets in the UI) look like scene or UI depending on the target.
- Render-to-texture used for both scene effects (reflection, shadow, minimap) and UI (character preview, map). The same render target format and size may serve both.
- Same shader used in both categories. A label per hash then misclassifies one of them.
- Cutscene and conversation depth-of-field passes, Enhanced Shadows, bloom, colour grade. Each is a full-screen draw with a different state pattern and the plan lists these as separate passes (FORK-PLAN settings table).
- Draw order changes between Shader Complexity levels, shadow cascade counts, and zone types (space missions render a different pipeline). A map made in Fleet may not describe a flashpoint, warzone, cutscene or space mission.
**Prevention:** Make the classifier output a label plus a reason code, log counts of labels per frame in the debug build, and run the correctness list from FORK-PLAN (flashpoint, warzone/Fleet crowd, cutscene, space mission, Ruhnuk) with the log on. Where the only available signal is a hash, store the pass context as a second key to distinguish (hash + target). Prefer the single-sample vs multisample target test as the primary scene signal: a draw to a multisampled target is, by construction, the pass where M1/M2 matter.
**Phase:** P2, CLS, then each milestone's correctness pass.

### Pitfall 15: Frame map cannot be built from RenderDoc alone

**What goes wrong:** RenderDoc captures the Vulkan calls DXVK emits. D3D9 render states (`ALPHATESTENABLE`, `ALPHAFUNC`, `ALPHAREF`, `ADAPTIVETESS_Y`) do not exist in that stream; the alpha test is applied through shader state/push data. RenderDoc does not support D3D9 natively [MEM], so the plan's frame-map questions on alpha-test references and UI-boundary state cannot be answered from it. Launching through the launcher adds a second problem: the launcher process spawns `swtor.exe` (separate process, 64-bit); RenderDoc needs child-process hooking, and a global hook or launching `swtor.exe` directly with arguments are the fallbacks (FORK-PLAN risk table). Whether the launcher accepts a direct launch is unverified.
**Prevention:**
- Add a debug-build-only per-draw trace in the fork (behind a config key, off by default) that logs D3D9-side state for chosen frames: RT0 format/samples, depth enable, alpha test state/ref/func, blend, bound PS hash, texture mip counts. This is the real source for the frame-map tables. Use RenderDoc for pass structure and GPU timings.
- Alternatively use a D3D9 API-trace tool on the native stack for state, accepting that hashes will not match DXVK's.
- Capture with the DXVK shader dump disabled for timing questions (Pitfall 11).
- Before P2, confirm RenderDoc works at all with DXVK on this machine on any other D3D9 game, to separate setup problems from SWTOR-specific ones.
**Phase:** P2, with the trace code arriving in or before CLS.

### Pitfall 16: Windows build path and line endings (WSL2 on `C:\Users\...`)

**What goes wrong:** The repo lives on the Windows drive. Building in WSL2 from `/mnt/c/...` is slow, can break file modes, and `package-release.sh` and Meson cross files fail on CRLF line endings introduced by a Windows git checkout. Submodules (`dxbc-spirv`, `libdisplay-info`) track moving branches (CONCERNS.md), so a fresh checkout may build differently from the one that was tested.
**Prevention:** Build from a clone on the WSL ext4 filesystem, with `core.autocrlf=input` and `.gitattributes` forcing LF for scripts. Record submodule SHAs in each tagged build. Use the compiler and thread-model settings the plan names (MinGW posix). The project requires C++17 (`meson.build:1`), so any current Ubuntu MinGW is fine. Run a clean build before tagging. Keep a single source of truth for the fork (WSL clone or Windows clone, with a push/pull between them), not two diverging copies.
**Phase:** P1.

### Pitfall 17: Launcher, patcher and anti-tamper uncertainty

**What goes wrong:** The fork depends on `d3d9.dll` sitting next to `swtor.exe` in `retailclient`.
- The patcher or a "repair"/verify action may delete or replace unknown files in the install directory. No source found on SWTOR's behaviour here [UNVERIFIED]. A game patch can also reset the folder or revert the DLL silently, so tests would then run native DX9 while believing they run the fork.
- The launcher has an experimental DirectX 12 client option (FORK-PLAN non-goals). Selecting it bypasses DXVK entirely.
- `dxvk.conf` is read from the process working directory unless `DXVK_CONFIG_FILE` is set (`config.cpp:1753-1758`, CONCERNS.md). Whether the launcher starts `swtor.exe` with `retailclient` as its working directory is unknown. A config that "does nothing" may simply not be found.
- EA's user agreement and any anti-tamper behaviour are not confirmed. DXVK and ReShade are used with SWTOR by many players and guides suggest dropping `d3d9.dll` into `retailclient` [WEB-L: gamerblurb/squarespace guide], but there is no official statement found [UNVERIFIED]. Note the fork changes rendering only, which is lower risk than anything that reads game memory or exposes hidden geometry. Avoid any option that makes distant or hidden objects more visible than the stock client (LOD or alpha changes that reveal objects the game hides is a plausible reading of unfair advantage).
**Prevention:** At the start of every session log the DLL's file hash and DXVK version (the d3d9 log header prints version), and confirm `<exe>_d3d9.log` is created. Put the profile (`\\swtor\.exe$`) in the DLL so the working-directory question stops mattering. Keep a one-line "DLL check" script. Re-check after each game patch. Keep the DX9 client selected in the launcher.
**Phase:** P1, M4, after every game patch.

### Pitfall 18: Rebase friction in `d3d9_device.cpp` and the profile table

**What goes wrong:** `d3d9_device.cpp` is about 9,400 lines, one class, and is one of the most edited upstream files (CONCERNS.md, ARCHITECTURE.md). The hot spots the fork needs are exactly the busy ones: `UpdateAlphaToCoverangeAndAlphaTest` and `BindMultiSampleState` (about 6890-6945), the sampler bind lambda (about 7200-7265), `InitShaderOptions` (about 7863) and shader creation (about 8008), and `SetRenderTarget` (about 1785-1815). The profile table `src/util/config/config.cpp` is a 264-entry list that gets new entries regularly (latest commit `104cf5c7`), so appending a SWTOR entry in the middle conflicts with every upstream game addition.
**Consequences:** The plan's "rebase in under an hour" is lost to merge conflicts, or to silent semantic drift when upstream renames a function (for example the typo'd `UpdateAlphaToCoverangeAndAlphaTest` is fixed) and the hook compiles but never runs.
**Prevention:**
- Keep each hook to a single call plus one include; put any needed members in one struct member (`m_swtor`) declared once in `d3d9_device.h`.
- Do not edit the middle of the profile table. Put the `swtor.exe` entry in a fork-only file or at a stable end-of-table anchor, with a one-line merge point, as CONCERNS.md also advises.
- Keep the fork as a small, ordered patch series on top of the upstream tag (one commit per hook), checked with `git range-diff` after each rebase; enable `git rerere`.
- After each rebase run a fixed checklist: build, keys-unset run vs official DLL (identical behaviour), classifier match-count check (Pitfall 4), Fleet capture.
- Upstream releases that touch the shader key, shader cache, sampler key, or multisample state invalidate assumptions in Pitfalls 2, 3, 4 and 12. Grep for those names in the upstream diff before rebasing.
- Pin to point releases. 3.0.x already had D3D9 regressions and NVIDIA hang fixes (3.0.1, 3.0.2) [WEB-M: Phoronix], so the fork should track tags, not `master`.
**Phase:** ALL, with the rebase checklist defined in P1.

---

## Minor Pitfalls

### Pitfall 19: Config surface sprawl
**What goes wrong:** New `d3d9.*` keys read at call sites instead of in `D3D9Options`, or documented only in the fork plan. **Prevention:** add each key to `d3d9_options.h/.cpp` and `dxvk.conf`; hash lists parsed once, not per draw; failing to parse a hash list must log and fall back to "empty list", never throw (ARCHITECTURE.md "Config keys read outside the options structs"). **Phase:** CLS, M4.

### Pitfall 20: Debug log level changes timing
**What goes wrong:** `DXVK_LOG_LEVEL=info`/`debug` and the debug build change timing. **Prevention:** log files only in diagnosis runs; capture numbers on the release build with logging at the default level. **Phase:** M0, P2.

### Pitfall 21: Attribution rule conflict
**What goes wrong:** Tool-injected commit trailers conflict with `AGENTS.md` (no `Co-authored-by` or tool/model trailers; brief why-focused messages; no upstream PRs or issues written by an agent). **Prevention:** follow `AGENTS.md` for this repo and disclose AI assistance in any merge request description yourself. **Phase:** ALL.

### Pitfall 22: Comparing a 3.2.1 build against a 3.0 official DLL
**What goes wrong:** PROJECT.md says "3.0" in the plan means 3.2.1. If the "official" comparison DLL is 3.0, the Phase 1 identical-build check fails for reasons unrelated to the build chain. **Prevention:** download the 3.2.1 release DLL for comparison and name it with its version. **Phase:** P1.

### Pitfall 23: Descriptor-heap and mesh-shader detection guesses
**What goes wrong:** `m_hasMeshShaderDerivatives` is an inference, not a Blackwell test (CONCERNS.md); a driver update changes the outcome silently. **Prevention:** log "descriptor heap on/off" with driver version at every session start; re-run the Phase 0 numbers after any driver update. **Phase:** P0, ALL.

---

## Phase-Specific Warnings

| Phase | Likely Pitfall | Mitigation |
| ----- | -------------- | ---------- |
| P0 baseline | In-game AA may not create MSAA targets (1); descriptor path and profile leakage (6); noise (7); present path (8) | Verify MSAA surfaces first; log heap path; restore a clean driver profile; 3+ interleaved runs with a noise estimate |
| P1 toolchain | CRLF and `/mnt/c` builds (16); wrong comparison DLL (22); DLL replaced by patcher (17); cache state (11) | Build on ext4, compare 3.2.1 to 3.2.1, log DLL hash per session |
| M0 stutter | Blaming DXVK for game stutter (9); duplicating GPL and shader cache (10); cold-cache runs (11) | Native control route; config-first fixes; only build pre-warm if pass-1 spikes persist with warm cache |
| P2 frame map | RenderDoc lacks D3D9 state (15); launcher attach (17); dump disables cache (11) | Fork-side debug trace of D3D9 state; direct launch; label cold runs |
| CLS classifier | Hash instability (4); threading (5); misclassification (14) | Own bytecode hash set at shader creation; classify on state change; reason codes and counts |
| M1 alpha-to-coverage | Alpha test removed (3); thinning; blended and non-cut-out draws | Restrict by `ALPHAFUNC` and blend; re-centre alpha; per-hash disable |
| M2 scene SRS | Compile-flag design and key collision (2); cost (13); flicker not fixed | Design note first; lazy second variant with distinct key; GPU timing; test reflective floor in motion |
| M3 LOD bias | Stock option may suffice (12); atlas seams; sampler multiplication; bias vs sample count | Test global first; exclusion by texture property; track sampler count |
| M4 profile | Profile table conflicts (18); working-directory config (17); OBS and alt-tab | Fork-only profile anchor; put defaults in profile; test capture |
| ALL rebase | Upstream changes to shader key, sampler key, ATOC code | Patch series plus `range-diff`; post-rebase checklist; pin to tags |

## Open Questions the Roadmap Should Schedule

1. Does SWTOR's in-game AA produce `MultiSample >= 2` surfaces under DXVK, and at which levels? (P0, blocks M1/M2)
2. Does SWTOR already write the NVIDIA `ATOC` render state? (P2)
3. Which design for per-draw sample-rate shading survives review: shader-variant or pipeline-state? (Design step before M2)
4. Does PresentMon track DXVK presents on this OS build, and what present mode does it report for each config? (P0)
5. Does the SWTOR patcher or "repair" remove or replace a third-party `d3d9.dll`? (P1)
6. Which GPU is installed: if Blackwell, are descriptor heaps off, and does forcing `dxvk.enableDescriptorHeap = True` on a 595.84+ driver change results? (P0)

## Sources

- Tree reads [CODE]: `src/d3d9/d3d9_device.cpp` (6893-6945, 7231-7266, 7863-7879, 8008-8034, 1785-1815), `src/dxvk/dxvk_graphics.cpp` (381-397, 487-535), `src/dxvk/dxvk_shader_ir.cpp` (190, 766, 2093-2096), `src/dxvk/dxvk_context.cpp` (6850-6855), `src/dxvk/dxvk_device.cpp` (39-40, 524-541), `src/dxvk/dxvk_shader_cache.cpp`, `src/dxvk/dxvk_device_info.cpp` (504-527), `src/d3d9/d3d9_options.cpp`, `src/util/config/config.cpp` (612-617), `meson.build`, `dxvk.conf`.
- Project docs: `FORK-PLAN.md`, `.planning/PROJECT.md`, `.planning/codebase/CONCERNS.md`, `.planning/codebase/ARCHITECTURE.md`.
- [WEB-M] DXVK 3.0 release notes (descriptor heaps need NVIDIA 595.84+, shader cache, fixed-function ubershaders): https://newreleases.io/project/github/doitsujin/dxvk/release/v3.0 ; coverage: https://phoronix.com/news/DXVK-3.0-Release ; point releases 3.0.1 and 3.0.2: https://www.phoronix.com/news/DXVK-3.0.1-Released , https://phoronix.com/news/DXVK-3.0.2-Released
- [WEB-M] DXVK 2.7.1 D3D9 MSAA fix mention: https://en.gamegpu.com/news/igry/dxvk-2-7-1-vazhnye-ispravleniya-dlya-d3d9-igr-i-uluchsheniya-proizvoditelnosti
- [WEB-L] SWTOR lag guides and EA forum threads: https://gamerblurb.com/articles/swtor-how-to-fix-lag-issue , https://forums.ea.com/discussions/star-wars-the-old-republic-en/microstutter-graphics/10846592 , https://forums.ea.com/discussions/star-wars-the-old-republic-en/swtor-stutter--fps-drop/13319255
- [WEB-L] SWTOR AA and INTZ note (ReShade forum): https://www.reshade.me/forum/troubleshooting/6044-solved-problem-with-swtor
- [WEB-L] Forced AA guides: https://www.pcgamer.com/enhance-your-graphics-in-star-wars-the-old-republic-with-these-simple-steps , https://www.pcgameshardware.de/SWTOR-Star-Wars-The-Old-Republic-Spiel-17102/Tests/Tuning-fuer-Star-Wars-the-old-Republic-860843/
- No source found for: SWTOR launcher/patcher behaviour with a replaced `d3d9.dll`, SWTOR ToS position on DXVK, RenderDoc with the SWTOR launcher, or SWTOR-specific DXVK bug reports. These remain [UNVERIFIED] and are listed in the open questions.
