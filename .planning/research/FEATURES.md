# Feature Landscape

**Domain:** Per-title image-quality and stutter options inside DXVK's D3D9 front end, for SWTOR (64-bit DX9 client, 3440x1440 at 180 Hz, NVIDIA, 8-core 9800X3D, OBS)
**Researched:** 2026-12-20
**Overall confidence:** MEDIUM. Tree facts are HIGH (read from the 3.2.1 source). Industry technique is MEDIUM (community and training knowledge, partly verified by search). Behaviour of SWTOR's own frame is unknown until Phase 2.

Plan "3.0" references mean 3.2.1 (see PROJECT.md).

## What already exists in this tree (do not re-specify)

| Capability | Where | Actual behaviour | Consequence for requirements |
| --- | --- | --- | --- |
| Alpha-to-coverage (A2C) | `D3D9DeviceEx::UpdateAlphaToCoverangeAndAlphaTest`, `BindMultiSampleState` (`d3d9_device.cpp` ~6893-6944) | `m_atocEnabled` is true only if (NVIDIA/Intel `ATOC` FOURCC on `D3DRS_ADAPTIVETESS_Y` AND alpha test on) or (AMD `A2M1` on `D3DRS_POINTSIZE`), AND RT0 is multisampled. When on, alpha test is switched off (`m_alphaTestEnabled = ... && !m_atocEnabled`; compare op becomes ALWAYS via spec constant) and `DxvkMultisampleState::setAlphaToCoverage` is set. Re-evaluated on RT0 change and alpha-test toggle. | M1 is a one-condition change plus a config bool. The plumbing, RT0-multisample check, dirty flags and dynamic A2C pipeline state (`VK_DYNAMIC_STATE_ALPHA_TO_COVERAGE_ENABLE_EXT` in `dxvk_graphics.cpp`) already exist. Do not rebuild them. |
| A2C is RT0-only, sample-count check only | same | Checks RT0 sample count. A2C uses the alpha of colour output 0, as in Vulkan. | A forced mode inherits this. Draws into non-MSAA targets are already skipped. |
| A2C blocked with sample-mask export | `dxvk_graphics.cpp:393` | `cbUseDynamicAlphaToCoverage` is false if the FS exports a sample mask. | Not relevant to D3D9 (no sample-mask export). |
| Alpha test | spec constants `AlphaCompareOp`, `LegacyAlphaTest` args (compare op, precision, ref) in `d3d9_shader.cpp` ~740-760 | Alpha test is evaluated in the generated pixel shader. Compare op is a spec constant, the reference arrives as shader data. | Any alpha re-centring has to live in the shader translator. The reference is available there. The compare op is not once A2C forces it to ALWAYS, so re-centring needs a separate mode flag. |
| Sample-rate shading (SRS), global | `d3d9.forceSampleRateShading` -> `InitShaderOptions` sets `DxvkShaderCompileFlag::EnableSampleRateShading` (`d3d9_device.cpp:7867`); FF shaders swap to `d3d9_fixed_function_frag_sample` (`d3d9_fixed_function.cpp:121`) | The flag is a shader-compile option. In `dxvk_shader_ir.cpp` it sets `HasSampleRateShading` and decorates inputs for sample interpolation. In `dxvk_graphics.cpp:381` this makes the pipeline `sampleShadingEnable = TRUE`, `minSampleShading = 1.0` (hard-wired). | SRS is a property of the pixel shader variant, not of draw state. Per-draw "scene only" means choosing between two shader variants at bind time, not flipping a state bit. This is the main design fact for M2. |
| SRS pipeline cost | `dxvk_graphics.cpp:495`, `dxvk_context.cpp:6852` | An SRS pipeline takes the dynamic multisample-state path (rasterization samples and sample mask dynamic). | SRS pipelines are a distinct pipeline family. Mixing variants per frame adds pipeline permutations (the plan's "extra pipeline variants" risk is real). |
| Shader cache | `DxvkShaderCache`, `dxvk_device.cpp:39,530` | On-disk cache of shader IR keyed by shader name plus compile options (flags included). Disabled when `DXVK_SHADER_DUMP_PATH` is set. | An SRS variant of a shader caches independently of the plain one. It is IR only, not `VkPipeline` state. |
| Global LOD bias | `BindSampler` (`d3d9_device.cpp:7188-7266`) | `bias = app mipLodBias + d3d9.samplerLodBias`, optional `clampNegativeLodBias`, option clamped to [-2.0, 1.0]. Applied ONLY on the branch where the bound texture has more than one mip and `mipFilter != NONE` (`cIsMultiMip`). Single-mip textures get `setLodRange(0,1,0)` with no bias. | The plan's worry that UI textures get blurred or sharpened by a global bias is mostly already handled: unmipped UI textures are untouched. M3's "test stock first" is the right call. Only mipmapped UI or atlas textures are exposed. |
| AF override | `d3d9.samplerAnisotropy` | Forces AF on any sampler with min filter above point and a mip filter. | Already used in baseline configs. Not new work. |
| Frame pacing | `d3d9.maxFrameLatency`, `d3d9.presentInterval`, `d3d9.maxFrameRate` / `dxvk.maxFrameRate` (negative value = soft cap), `dxvk.enableNvLowLatency2` (Reflex), `dxvk.enablePresentTiming` (VRR only), `dxvk.tearFree`, `dxvk.allowFse` | All documented in `dxvk.conf`. | M0 frame pacing is configuration work, not code. |
| Compile control | `dxvk.numCompilerThreads` (0 = all cores), `dxvk.enableGraphicsPipelineLibrary` (Auto/True/False), `dxvk.trackPipelineLifetime` | GPL in Auto compiles fast libraries immediately and optimised pipelines in the background. No async-skip mode and no state cache option exists in this tree (no `dxvk.enableAsync`, no pipeline state cache; only the IR shader cache above). | The dxvk-async/gplasync idea (draw without a pipeline, skip draws) does not exist stock and is largely obsolete with GPL. Pre-warming is genuinely new code. |
| Buffer options | `d3d9.allowDirectBufferMapping` (default true, read in options, absent from `dxvk.conf` text), `d3d9.cachedWriteOnlyBuffers`, `d3d9.forceDrawTimeBufferUpload`, `d3d9.ignoreDefaultBufferLockRange`, `d3d9.allowDiscard`, `d3d9.deviceLocalConstantBuffers`, `d3d9.textureMemory` | Present in `D3D9Options`. `d3d9.cachedDynamicBuffers` is gone. | Buffer tuning starts as an A/B config matrix. Code only if a profile points at lock/upload paths. |
| Diagnostics | `DXVK_HUD=fps,frametimes,compiler`, `DXVK_LOG_LEVEL`, `DXVK_SHADER_DUMP_PATH`, `dxvk.enableDebugUtils` / `DXVK_DEBUG=markers`, `D3DPERF_*` annotations | Stock. | Frame-map tooling needs no new code. D3D9 `BeginEvent` markers from the game, if SWTOR emits any, show up in RenderDoc once debug utils are on. Worth checking in Phase 2. |
| App profile table | `src/util/config/config.cpp` (`{ R"(\\name\.exe$)", {{ {"key","val"} }} }`) | Per-exe default options. No `swtor.exe` entry yet. | M4 profile is a single table entry. New keys must be registered in `D3D9Options` first. |
| `dxvk.conf` parsing | `Config::getOption<T>` | Supports bool, int, float, string, Tristate. No list type. | Hash lists are comma-separated strings parsed once in `D3D9Options` or the classifier constructor. |

## How each feature is normally done (reference landscape)

| Feature | Driver-level (NVIDIA) | Wrappers / forks | Takeaway |
| --- | --- | --- | --- |
| Alpha-tested edge AA | NVIDIA "transparency AA": multisample mode is A2C, supersample mode runs the alpha-tested shader at sample rate. AMD adaptive AA is similar. The A2C bits are the old FOURCC hack that games send (`ATOC`, `A2M1`), which DXVK already honours. | dgVoodoo2 and ReShade cannot do this. ReShade is post-process only. No DXVK fork forces A2C generally. | A2C-forced-on-alpha-test is a known driver feature DXVK lacks as a force. Technique literature (Golus, Wyman hashed alpha) shows plain A2C thins distant foliage because averaged mip alpha drops below the cutoff. Fixes are shader-side. |
| Full SSAA | SGSSAA via Profile Inspector (compatibility bits), per-sample shading of everything in the MSAA target. UI text blur happens when the driver also supersamples the UI target or when it applies LOD bias globally. Reflective surface flicker comes from specular aliasing that SSAA exposes poorly in some shaders. | dgVoodoo2 can force MSAA or resolution scale (global). DXVK has only the global `forceSampleRateShading`. | No wrapper offers scene-only SRS. This is the genuinely novel part of the fork. |
| Negative LOD bias with SSAA | The 3DCenter article recommends `-0.5 * log2(samples)` (-0.5 for 2x, -1.0 for 4x, -1.5 for 8x) and notes the driver must be told to allow negative bias. Driver 310.33 added automatic LOD adjustment for SGSSAA on DX9. Results are driver-dependent, and the sources are 2010-2012 community material. | None in wrappers beyond global bias knobs (DXVK, dgVoodoo). | The 4x number is -1.0, the top of the plan's -0.5 to -1.0 range. Bias should follow whether supersampling is actually active for the draw. |
| Stutter | Driver shader cache; none for DX9 pipeline state. | dxvk-async / gplasync forks (async draw-skip and GPL-async, plus restored state caches in the 2.7 era). Special K and RTSS offer latency-aware limiters. | Stock 3.2.1 with GPL already absorbs most compile stutter. Forks' async skip trades stutter for missing geometry, which is a poor fit for an image-quality fork. Frame limiting is better done by the game or RTSS than in DXVK (dxvk.conf says so). |

## Table Stakes

Grouped by plan milestone. "Usable" means the milestone's feature does what it claims without breaking the baseline.

### Baseline / Phase 0 (no code)

| Feature | Why expected | Complexity | Notes |
| --- | --- | --- | --- |
| Three-config capture (A native+Inspector, B stock, C B+`forceSampleRateShading`) at three fixed spots with avg fps, 1% lows, frame-time graph | The go/no-go needs numbers on the same footing as the target setup | Low | Author-only task. Frame-time tool: PresentMon or CapFrameX. HUD for live view. |
| Config C screenshots of UI text, reflective floor, foliage | Establishes whether stock SRS already leaves UI clean (plan says plausible) | Low | If the UI draws to a non-MSAA target, stock SRS is a no-op there (pipeline `sampleShadingEnable` on a 1-sample target does nothing useful). M2 then shrinks. |
| `client_settings.ini` saved with each capture set | Reproducibility | Low | Already in the plan. |
| A reproducible-capture setting | Cross-run noise | Low | `d3d9.reproducibleCommandStream` exists for comparative benchmarking (cost: performance). Optional, not a default. |

### Toolchain and stock build

| Feature | Why expected | Complexity | Notes |
| --- | --- | --- | --- |
| Unmodified self-build matches the official release of the same version within noise | Isolates any later regression to a fork change | Low-Med | Official DLL kept for A/B. |
| `debugoptimized` build with logging | Needed for profiling and frame-map work | Low | |
| Fork branch layout (`swtor` plus per-feature branches) | Rebase cost target | Low | |

### Stutter M0

| Feature | Why expected | Complexity | Notes |
| --- | --- | --- | --- |
| Diagnosis table (type, share, cause) from two-pass route plus native DX9 pass | Cause decides the fix; plan forbids guessing | Med (author-heavy) | Minimal `dxvk.conf` first; remove `maxFrameLatency=1` and `forceSampleRateShading`. Add keys back one at a time. |
| Config-only A/B matrix on existing options (`maxFrameLatency`, `presentInterval`, frame cap placement, FSE vs windowed, `numCompilerThreads`, `allowDirectBufferMapping`, `deviceLocalConstantBuffers`, `enableGraphicsPipelineLibrary`, `enableNvLowLatency2`, `tearFree`) | Cheapest possible stutter fixes; most of M0 may be solved with no code | Low | `numCompilerThreads` is a trade-off, not a free win: fewer threads delays background optimised pipelines on first visit. Leave one or two cores for the game. A value of 0 uses all cores and can contend with the main thread, which is the plan's concern. |
| One frame limiter only, chosen after comparison | Two limiters fight | Low | In-game limiter vs `d3d9.maxFrameRate` (use the negative form for a soft cap) vs RTSS. |
| Compiler HUD correlation (spikes vs compile activity, first vs second pass) | Separates compile stutter from the game's own streaming | Low | |
| Done criterion measured: second pass has no DXVK-only spikes, first-pass spikes cut by half | Plan's exit test | Med | |

### Frame map (Phase 2)

| Feature | Why expected | Complexity | Notes |
| --- | --- | --- | --- |
| `docs/swtor-frame-map.md` answering the six questions, with shader hashes per category | Every later feature reads it | Med (author captures, agent analyses) | RenderDoc captures plus `DXVK_SHADER_DUMP_PATH`. Hash = dumped shader name; confirm the dumped name equals the key the classifier will use. |
| Capture which RTs are MSAA and where the resolve is | Gate for A2C and SRS | Low-Med | DXVK sees `StretchRect` / resolve in D3D9; the classifier can use RT sample count directly. |
| List alpha-test draws with `ALPHAFUNC` and `ALPHAREF`, and whether blending is also on | A2C candidates | Med | Alpha test plus alpha blend together is a likely second class that A2C should skip. Frame map should tell. |
| Note whether SWTOR already sends `ATOC`/`A2M1` itself | If it does, M1 force is partially redundant. If it never does, the stock path is entirely dormant | Low | Cheap to find: log or breakpoint on the `D3DRS_ADAPTIVETESS_Y` write. |
| Texture mip-chain survey including UI and atlases | Decides whether M3 scene-only is needed | Low-Med | |
| Pass identification for shadows, bloom, enhanced shadows, DoF | Exclusion lists | Med | |

### Classifier

| Feature | Why expected | Complexity | Notes |
| --- | --- | --- | --- |
| `D3D9DrawFilter` labelling scene / UI / post / excluded | Shared by M2 and M3 (and optionally M1) | Med | Inputs: bound RT0 (sample count, size vs back buffer), depth enabled, bound PS identity. |
| Recompute only when RT, PS, VS or alpha-test state changes; cache the result | Per-draw cost on a one-thread-bound game | Med | Hook into existing dirty-flag sites (`UpdateAlphaToCoverangeAndAlphaTest` is already called on RT0 change and alpha-test toggle, which is a ready-made hook site for A2C). |
| Hash lists parsed once from config; unknown hash defaults to scene | Fail-safe, no rebuild after game patch | Low | Hash lookup happens at shader-bind time (per PS change), not per draw. Use a sorted vector or small flat set. |
| Config-only first cut: classify by RT (sample count) before hashing | Many of the problems may be solved by "is the bound target multisampled" alone | Low | Strong simplification. Classifier should degrade to this when the frame map shows the UI is on a non-MSAA target. |
| Debug visibility: log or HUD counters of classifications per frame | Without this, tuning exclusion lists is guesswork | Low-Med | `Logger` info lines at level info only. Keep out of the hot path. |

### M1 forced alpha-to-coverage

| Feature | Why expected | Complexity | Notes |
| --- | --- | --- | --- |
| `d3d9.forceAlphaToCoverage` that sets `m_atocEnabled` when alpha test is on and RT0 is multisampled, independent of vendor FOURCC | The whole milestone | Low | One extra OR term in `UpdateAlphaToCoverangeAndAlphaTest`. All pipeline plumbing exists. |
| Restrict to alpha-test functions that make sense for coverage (GREATER / GREATEREQUAL, the foliage case) | A2C replaces "discard below ref" with "coverage proportional to alpha". LESS-type tests and inverted masks would invert the result | Low | Skip other functions, leave them on the normal discard path. |
| Skip A2C when alpha blending is also enabled | Blended draws do double work and A2C coverage on top of blending produces dithered artifacts | Low | State is on the device (`D3DRS_ALPHABLENDENABLE`). Confirm with the frame map whether SWTOR does this for foliage. |
| Per-draw exemption mechanism (hash list or classifier label) | Plan's fallback if some alpha-test draws (decals, UI cutouts, particles) look wrong | Low (after classifier) | Optional until the frame map shows a problem. |
| Done test: foliage edges comparable to 4x transparency AA at under 5% cost | Plan exit test | Med | Compare against native DX9 with 4x MSAA and the Inspector transparency modes. A2C is the cheap, multisample-type transparency AA. It is not the same as supersample-type transparency AA. Expect fewer coverage levels (4x MSAA gives only 5 levels: 0, 1/4 ... 1) and visible banding or dither on soft alpha edges. Wording of the plan's comparison ("comparable to transparency supersampling") should be treated as aspirational. |

### M2 scene-only sample-rate shading

| Feature | Why expected | Complexity | Notes |
| --- | --- | --- | --- |
| `d3d9.sampleRateShadingMode = off / all / scene` where `all` equals today's `forceSampleRateShading` | The plan's key; also keeps the stock key working | Low-Med | Keep `forceSampleRateShading` as a synonym for `all` so existing configs behave identically. |
| Two pixel-shader variants (plain, SRS) selected at bind time by the classifier | In this tree SRS is baked per compiled shader (`EnableSampleRateShading` compile flag plus `HasSampleRateShading` pipeline flag). There is no draw-time switch | Med-High | This is the largest implementation unknown. Questions for phase research: where D3D9 creates the DXVK shader and with what option set (`InitShaderOptions`, `D3D9CommonShader`), how to create the second variant lazily (only for shaders used on scene draws, so UI shaders never pay compile cost), and fixed-function pixel shaders (`d3d9_fixed_function_frag_sample` already exists). |
| Lazy variant compile and cache | SRS doubles shader count if done eagerly, adds pipelines and stalls | Med | Variant created on first scene use. IR cache already keys by flags. Watch `DXVK_HUD=compiler`. |
| Exclusion by shader hash from config | Reflective floors flickered under SGSSAA; they should stay per-pixel | Low | Excluded shader just gets the plain variant. |
| Selection must be per bind of RT, PS and alpha test (not per draw) | Hot-path cost | Med | Piggyback the classifier cache. |
| Text pixel-identical to supersampling off, reflective floor without flicker, Fleet 1% lows above 100 fps | Plan exit test | Med | Verify with screenshot diff on UI text. |
| No-op when the RT is not multisampled | Avoids needless variant churn | Low | The non-MSAA UI target case: skip creating the SRS variant at all. |

### M3 scene-only LOD bias

| Feature | Why expected | Complexity | Notes |
| --- | --- | --- | --- |
| Test stock `d3d9.samplerLodBias` first (-0.5, -0.75, -1.0 with M2 on) | Stock bias already skips unmipped textures. May suffice | Low | Plan agrees. If acceptable, M3 is closed with no code. |
| Bias applied only where the draw is supersampled (scene label and SRS variant active) | Negative bias on a draw shaded once per pixel produces shimmer. With SRS the extra samples average it out. This is the whole reason the SGSSAA rule exists | Med | This coupling is the key dependency M3 -> M2. Using the same classifier output is cheaper and more correct than a separate list. |
| `d3d9.sceneLodBias` clamped like the stock option, re-applied when classification changes | Plan | Med | `BindSampler` runs in the CS lambda off a snapshot. The scene flag has to be captured at bind time. A classification change (RT switch) must dirty all bound samplers, or be folded into the sampler creation key lazily. Sampler objects are keyed by LOD bias, so the sampler cache grows by one entry per distinct bias and is small. |
| Respect existing app bias and `clampNegativeLodBias` | Games that already set negative bias | Low | Added, not replaced, matching the stock semantic. |
| Done test: sharper ground and walls at mid distance, no shimmer in motion | Plan exit test | Med | A moving clip, not stills. |

### M4 profile and polish

| Feature | Why expected | Complexity | Notes |
| --- | --- | --- | --- |
| `swtor.exe` profile entry enabling the chosen keys and tested pacing values | Plan | Low | Same table style as the existing entries. Does not override an explicit `dxvk.conf`? Check precedence in `config.cpp` before relying on that. |
| README: install, keys, hash-list update procedure | Plan | Low | |
| OBS game capture, alt-tab, resolution change, loading-screen checks | Plan | Med (author) | |
| Tagged playable build per milestone | Plan | Low | |
| Behaviour with no keys set identical to upstream | Core constraint | Low | Test: all new options at defaults must produce no classifier work. |

## Differentiators

Beyond the plan's minimum. Ordered by value for the effort.

| Feature | Value Proposition | Complexity | Notes |
| --- | --- | --- | --- |
| Shader-side alpha re-centring and sharpening for A2C (M1) | Plain A2C thins foliage with distance because averaged mip alpha crosses the cutoff. The standard remedy (Golus, "esoteric alpha to coverage") is to compute `a' = (a - ref) / max(fwidth(a), eps) + 0.5`, so the transition width tracks one pixel and the cutoff stays where the game put it. Hashed-alpha work (Wyman) corrects per-mip variance as an alternative | Med | Needs a new mode in the shader translator (compare op is ALWAYS under A2C, so keep the reference live via the existing `LegacyAlphaTest` args). `fwidth` of the alpha output is a derivative, so it is invalid in non-uniform control flow after discards. Scope to GREATER/GREATEREQUAL. Source detail comes from search snippets of the article, not its full text. Read the original before specifying. Make it a separate key (`d3d9.alphaToCoverageSharpen`), off by default, so the base A2C milestone can ship without it. The plan lists it as a conditional ("if foliage looks sparse"). Keep it conditional. |
| Mip-level alpha compensation (scale alpha by LOD, `1 + lod*k`) as a cheaper alternative to the fwidth form | Cheap, no derivatives | Low-Med | Needs the sampled LOD, so it is harder in a generic translator than the fwidth version. Prefer fwidth. |
| Dithered alpha before A2C (interleaved-gradient or blue-noise offset, about ±1/(2N) for N samples) | Breaks up the 5-level banding of 4x MSAA coverage on soft edges. The hardware also applies a small dither of its own, but it is not controllable | Low-Med | Only worth building if the A/B shows banding. Temporal noise is not suited (SWTOR has no TAA). Static screen-space pattern only. |
| Distance-based thinning counter (boost alpha with view distance) | Compensates the mip-driven thinning without derivatives | Med | Needs a distance or depth in the pixel shader, which a generic translator may not have. Prefer the fwidth approach. Plan lists "limit by draw distance" as a fallback. |
| Auto LOD bias from sample count: `bias = -0.5 * log2(samples)` (4x -> -1.0) | Removes hand tuning and stays right if the in-game AA level changes | Low | Option form `d3d9.sceneLodBias = auto`. The plan's range -0.5 to -1.0 covers 2x to 4x. Note a bias around -1.0 on anisotropic samplers can alias, which is why tuning on screen still decides. |
| Fractional `minSampleShading` (e.g. 0.5 for 4x -> 2 invocations per pixel) | Cheaper partial supersampling: 2 unique shades at 4x MSAA cuts cost roughly in half | Med | Vulkan allows any fraction in [0,1]. DXVK hard-wires 1.0 in `dxvk_graphics.cpp:383`. That sits in the backend the plan wants untouched. Make it optional later, and only if the 1.0 cost is too high. Likely requires touching `src/dxvk`, which breaks the "front-end only" rule. Treat as a deliberate exception or skip. |
| Scene-only SRS limited to ranges by RT size or depth bound | Cheaper, simpler classifier | Low | Part of the classifier simplification above. |
| Pipeline pre-warming (record used pipeline/state combinations, compile on workers at start and loading screens) | Removes first-visit compile spikes that GPL does not absorb. Fills the gap left by upstream's removal of its state cache | High | Only build if the diagnosis shows compile stutter that GPL's background compile does not fix. This is the single largest item and the one most likely to leak into the Vulkan backend (`src/dxvk`: the pipeline manager is where state keys live). Decide after diagnosis, with a rebase-cost estimate. The 2.7-era forks restored a state cache and are a reference implementation, not a dependency. |
| Per-key HUD/log line showing which options are active and classification counts | Easier tuning and bug reports | Low | |
| Hot-reload of hash lists | Faster tuning | Med | Conflicts with "read once at device creation". Skip. Restart is acceptable. |
| Higher scene MSAA than the game offers (plan's optional later) | Image quality | High | Needs RT creation interception. Defer per PROJECT.md. |
| Streaming frame-cap preset (plan's optional later) | Smoothness under OBS | Low | Defer per PROJECT.md. It is just a profile variant. |

## Anti-Features

| Anti-Feature | Why avoid | What to do instead |
| --- | --- | --- |
| Post-process AA (SMAA, FXAA, CMAA) or sharpening (CAS) inside DXVK | Solved better by ReShade or vkBasalt, no game-state knowledge needed, and it softens text unless depth-aware | Leave to ReShade/vkBasalt if wanted. Note the plan already avoids wrapper interplay. Check ReShade-on-DXVK ordering only if the author uses it. |
| Async draw-skipping (dxvk-async style "do not draw until pipeline ready") | Drops geometry for frames, which is visible pop-in in an image-quality fork. GPL already gives fast pipeline libraries. Not present in 3.2.1, and the forks that carry it are a different maintenance line | Use GPL Auto plus pre-warming if diagnosis demands it. |
| Hard-coded SWTOR checks (exe name tests, built-in hash lists) in feature code | Breaks the "general option, profile enables it" design and the no-rebuild-on-patch rule | Everything goes through config keys and the profile table. |
| Per-draw hashing, allocation, or locking in the classifier | SWTOR's main thread is the bottleneck | Cache on state change only. |
| A second hash-exclusion list for LOD bias separate from the SRS list | Duplicates the classifier's job and two lists drift apart | Derive bias from the same scene/SRS label. Keep a LOD exclude list only if the frame map shows a specific mipmapped UI or atlas texture needs it (`lodBiasExclude` stays optional). |
| Changing `src/dxvk` (backend) for the image-quality features | Rebase cost. Plan constraint | Front-end shader variants and state only. Document any unavoidable exception (fractional `minSampleShading`, pipeline pre-warm state keys) as an explicit decision. |
| Rewriting `d3d9.forceSampleRateShading` semantics | Existing configs would change meaning | Keep the key as `all`. Add the new mode key beside it. |
| Forced A2C on alpha-blended draws, alpha-test functions other than GREATER/GREATEREQUAL, or non-MSAA targets | Wrong or double-processed results | Gate in `UpdateAlphaToCoverangeAndAlphaTest`. |
| Frame limiter work beyond choosing one | `dxvk.conf` itself states external limiters are better. Two limiters cause the stutter the plan lists | Choose in-game vs `d3d9.maxFrameRate` vs RTSS and document. |
| Compile-thread tuning as a blind default | A smaller pool slows background optimisation. A bigger one contends with the main thread. | Measure on the 9800X3D and set only if the diagnosis supports it. |
| Chasing stutter that also happens on native DX9 | It is the game's streaming and main thread | Record it in the diagnosis table as out of scope. |
| Texture-level LOD bias via atlas detection heuristics | Fragile. Atlas formats are SWTOR-internal | If atlas bleeding appears, use the exclude list by shader hash, or the in-game Character Texture Atlasing setting. |
| Ray tracing, DLSS, frame generation | Out of scope (no motion vectors) | None. |
| Hot-reload or runtime-toggle hotkeys | Adds input hooks and thread-safety surface | Restart with a different `dxvk.conf`. |

## Feature Dependencies

```
Phase 0 numbers --> go/no-go --> Phase 1 stock build --> Stutter diagnosis --> M0
Phase 1 debug build --> Stutter diagnosis (CPU profile step)
Phase 1 debug build --> Frame map (RenderDoc + shader dump)
Frame map --> Classifier rules (UI boundary, hash categories) --> M2, M3, optional M1 exemption
Frame map (alpha-test list, blend state) --> M1 gating rules
M1 forced A2C (base)           stands alone: needs only the existing A2C path
M1 alpha sharpening            --> M1 base, shader translator change, frame-map foliage evidence
M2 SRS variants                --> Classifier + shader-variant selection + frame map
M3 scene LOD bias              --> M2 classification (bias only where supersampled)
M3 scene LOD bias tuning       --> M2 active (plan: tune with M2 on)
M1 + M2 interplay              --> verify: A2C on a per-sample-shaded draw yields per-sample alpha coverage
M4 profile                     --> M0 pacing values, M1, M2, M3 results, classifier hash lists
Pre-warming (M0 optional)      --> diagnosis shows compile stutter that GPL does not absorb
```

M1 does not depend on M2. M1 can ship before the classifier exists (it only needs the frame map to confirm alpha-test and blend state). Candidate order change for the roadmap: M1 before the classifier, then classifier as part of M2.

## MVP Recommendation

Prioritise:
1. Phase 0 measurement and the go/no-go (no code, gates everything).
2. Config-only M0 matrix and diagnosis. Most stutter fixes are probably existing options.
3. M1 base forced A2C (one condition, existing plumbing). Highest benefit per effort. Run the stock-config check of M3 at the same time.
4. Frame map, then M2 with RT-based classification first and shader-hash exclusion second. Largest item.
5. M3 only if stock `samplerLodBias` harms something. Prefer the scene-coupled auto bias if it does.

Defer:
- Alpha sharpening and dither: build only if M1 base shows thinning or banding.
- Fractional `minSampleShading`: needs a backend change.
- Pipeline pre-warming: needs diagnosis evidence and an upstream-diff cost estimate.
- Hot reload, hotkeys, higher MSAA, streaming preset.

## Open questions for later phase research

- Whether `sampleShadingEnable` without sample-decorated inputs gives the same texture-detail gain as DXVK's current path (DXVK does both). Relevant if a draw-time toggle is ever considered to avoid shader variants.
- Where the D3D9 front end creates `DxvkShader` objects and what the key is, to size the variant approach and confirm the dump hash equals the classifier hash.
- Whether SWTOR sends `ATOC`/`A2M1` itself and whether its foliage is alpha-blended as well as alpha-tested.
- Whether SWTOR's UI is drawn after resolve to a non-MSAA target, which would make M2's classifier mostly a formality.
- Interaction of A2C and SRS on the same draw.
- Profile precedence between `swtor.exe` defaults and a user `dxvk.conf` (check `config.cpp`).
- Whether atlas bleeding under negative bias is real. Per-sample UVs stay inside the primitive, so the risk may be smaller than the plan assumes. Test before building a mitigation.

## Sources

- Tree reads (HIGH): `src/d3d9/d3d9_options.cpp`, `src/d3d9/d3d9_options.h`, `src/d3d9/d3d9_device.cpp` (alpha-to-coverage ~6893-6944, alpha test ~7162, sampler ~7188-7266, shader options ~7863), `src/d3d9/d3d9_fixed_function.cpp:121`, `src/dxvk/dxvk_graphics.cpp` (~381, ~495), `src/dxvk/dxvk_shader_ir.cpp` (~190, ~2094), `src/dxvk/dxvk_options.cpp`, `src/dxvk/dxvk_shader_cache.h`, `src/util/config/config.cpp`, `dxvk.conf`, `FORK-PLAN.md`, `.planning/PROJECT.md`, `.planning/codebase/ARCHITECTURE.md`.
- [Anti-Aliased Alpha Test: The Esoteric Alpha To Coverage (Ben Golus)](https://bgolus.medium.com/anti-aliased-alpha-test-the-esoteric-alpha-to-coverage-8b177335ae4f) (MEDIUM, read via search snippets, not full text)
- [Exploring ways to mipmap alpha-tested textures (lisyarus)](https://lisyarus.github.io/blog/posts/exploring-ways-to-mipmap-alpha-tested-textures.html) (MEDIUM)
- [Improved Alpha Testing Using Hashed Sampling (Wyman, NVIDIA Research)](https://research.nvidia.com/labs/rtr/publication/wyman2019improved) (MEDIUM)
- [Alpha to coverage (Valve Developer Community)](https://developer.valvesoftware.com/wiki/Alpha_to_coverage) (MEDIUM)
- [3DCenter: Profileditor, Supersampling Antialiasing](https://www.3dcenter.org/artikel/report-nvidia-inspector-grafikkarten-tweaktool/profileditor-supersampling-antialiasing) (LOW-MEDIUM: 2010-era community source for the -0.5 * log2(N) rule)
- [PC Games Hardware: Geforce driver 310.33 SGSSAA LOD](https://www.pcgameshardware.de/Grafikkarten-Grafikkarte-97980/Tests/Geforce-Treiber-31033-im-Test-1032957/) (LOW-MEDIUM)
- [DXVK-GPLALL releases (fork notes on the 2.7 state-cache removal)](https://github.com/Digger1955/dxvk-gplall/releases) (LOW-MEDIUM: fork-authored, upstream rationale unconfirmed)
- Vulkan `minSampleShading` and dgVoodoo2, ReShade, vkBasalt and Special K capability statements are from general knowledge, not fetched this session (LOW-MEDIUM).
