# Architecture Patterns

**Domain:** Personal DXVK 3.2.1 fork, D3D9 front end only, adding SWTOR image-quality options (forced alpha-to-coverage, scene-only sample-rate shading, scene-only LOD bias) and stutter fixes
**Researched:** 2026-12-20
**Overall confidence:** HIGH for everything cited to this tree (read directly). MEDIUM for the alpha re-centring and pre-warming conclusions, which depend on the `dxbc-spirv` submodule (not checked out) and on runtime behaviour not yet measured.

All paths are relative to the repo root. Line numbers are from the working tree at the time of research (branch `swtor`, HEAD `346f180f`).

## Headline Findings

1. **Sample-rate shading is shader-level, not dynamic state and not a pipeline bit you can flip.** It is the compile flag `DxvkShaderCompileFlag::EnableSampleRateShading` baked into the fragment shader IR at conversion time (`src/dxvk/dxvk_shader_ir.cpp:190-191`, `:2093-2096`). Pipelines inherit it from the fragment shader's metadata (`src/dxvk/dxvk_graphics.cpp:381-384`) and it is static in the fragment-output library (`:495-497`, `:530-531`). A per-draw "scene only" mode therefore means **two compiled variants of each pixel shader** (plus two variants of the fixed-function ubershader) and re-binding the fragment shader when the draw class changes. This is the largest design item in the fork, and `FORK-PLAN.md` underestimates it as a "hook".
2. **Everything else fits the plan.** Alpha-to-coverage (M1) is a one-condition change in an existing function. LOD bias (M3) is applied in exactly one place, on the CS thread, and already ignores single-mip (UI) textures.
3. **The classifier belongs on the app thread, lazily, behind a new `D3D9DeviceDirtyFlag`, evaluated once in `PrepareDraw`.** Per-shader exclusion bits should be precomputed at shader creation, so no hashing ever happens at draw or bind time.
4. **Full-pipeline pre-warming cannot be done without touching `src/dxvk`.** Shader-level warm-up already happens automatically at `CreatePixelShader` time. M0 should be gated on the diagnosis and may shrink to config.
5. **Build blocker unrelated to code:** `subprojects/dxbc-spirv` and `subprojects/libdisplay-info` are empty and `git submodule status` shows them (and `include/vulkan`, `include/spirv`, `include/native/directx`) as uninitialised (`-` prefix). Phase 1 must run `git submodule update --init --recursive` before anything builds.

## Recommended Architecture

```
 app thread (game main thread, under D3D9DeviceLock)            CS thread (DxvkCsThread -> DxvkContext)
 ---------------------------------------------------            ---------------------------------------
 SetRenderTarget / SetDepthStencil / SetRenderState /
 SetPixelShader / SetTexture / SetSamplerState
        |  (existing code paths, +1 line each: m_dirty.set(DrawFilter))
        v
 PrepareDraw()  --- m_dirty.test(DrawFilter)? ---> D3D9DrawFilter::Update(inputs)   [new files]
        |                                                   |  reads: RT0 desc (MS, null), alphaTest, zEnable,
        |                                                   |         PS filter bits (precomputed at creation)
        |                                                   v
        |                                     m_drawClass { class, wantsSRS, wantsLodBias }   (cached POD)
        |                                                   |
        |   +-----------------------------------------------+-----------------------+
        |   v                           v                                           v
        | ATOC: UpdateAlphaToCoverange  PS variant: BindShader(variant)       Samplers: samplerStateDirty |= mask
        |   (d3d9_device.cpp:6893)       only if variant changed                       -> UndirtySamplers -> BindSampler
        v                                       |                                            |
 EmitCs(lambda with captured VALUES) ----------> chunk queue ------------------------> ctx->bindShader / bindResourceSampler /
                                                                                       setMultisampleState / draw
```

### Component Boundaries

| Component | Responsibility | Communicates With | Lives in |
| --- | --- | --- | --- |
| `D3D9Options` additions | Parse new keys once at device creation; hold parsed exclusion name sets and the bias value | `Config` (read), `D3D9DrawFilter` (config in), `D3D9DeviceEx` (owns a copy at `d3d9_device.h:1562`) | `src/d3d9/d3d9_options.{h,cpp}` (modified) |
| SWTOR profile entry | Turn the new keys on for `swtor.exe` (keys only; hash lists stay in `dxvk.conf`) | `Config::getAppConfig` (`config.cpp:1724-1747`) | `src/util/config/config.cpp` (one entry in `g_profiles`, `:22`) |
| `D3D9DrawFilter` | Pure function: inputs struct in, `DrawClass` plus two feature bits out. Owns the exclusion name sets. No Vulkan, no CS thread access | `D3D9DeviceEx` only | `src/d3d9/d3d9_draw_filter.{h,cpp}` (new; add to `src/d3d9/meson.build` source list at `:17`) |
| Shader filter bits | Per-shader booleans `excludeSrs`, `excludeLod` plus the retained `DxvkShaderHash`, computed once when the shader is created | `D3D9CommonShader`, `D3D9DrawFilter` (lookup at creation) | `src/d3d9/d3d9_shader.{h,cpp}` (small additions) |
| Shader variant selector | Holds the SRS twin of each pixel shader (and of the FF ubershader) and picks one at bind time | `D3D9CommonShader`, `D3D9FFShaderModuleSet`, `BindShader` | `d3d9_shader.*`, `d3d9_fixed_function.*`, `d3d9_device.cpp` |
| Device hooks | Set one dirty flag where relevant state changes; consume the cached class in `PrepareDraw`, `BindSampler`, `UpdateAlphaToCoverangeAndAlphaTest` | everything above | `src/d3d9/d3d9_device.{h,cpp}` (single-line hooks) |

Nothing in `src/dxvk` is modified by M1, M2 or M3.

### Data Flow

**Config to runtime (once).** `Config::getUserConfig()` then `merge(getAppConfig(exePath))` (`src/dxvk/dxvk_instance.cpp:32-33`). `Config::merge` uses `insert`, which does not overwrite (`config.cpp:1557-1560`), so **user `dxvk.conf` keys beat the built-in profile**. `D3D9Options` reads keys (`d3d9_options.cpp:32-114`), `D3D9DrawFilter` is constructed from it in the device constructor, `InitShaderOptions()` (`d3d9_device.cpp:7863`) runs afterwards.

**Shader creation (rare, per shader).** `CreateShaderModule` (`d3d9_device.cpp:7882-8034`) builds the key at `:8008-8014`, `D3D9ShaderModuleSet::GetShaderModule` (`d3d9_shader.cpp:1203-1222`) constructs `D3D9CommonShader` (`:1178-1200`). New: the constructor stores the `DxvkShaderHash`, looks `ShaderKey.toString()` up in the parsed exclusion sets once (it already calls `toString()` at `:1185-1196`), and stores two bits.

**State change (frequent but cheap).** Existing setters already early-out when nothing changed (`SetRenderTargetInternal` `:1755`, `SetDepthStencilSurface` `:1851`, `SetPixelShader` `:3961`, `SetRenderState` `:2372`). After those early-outs, add `m_dirty.set(D3D9DeviceDirtyFlag::DrawFilter)`.

**Draw (hot).** All draw entry points converge on `PrepareDraw` (`:3088`, `:3139`, `:3195`, `:3249`, `:3348`; definition `:7354`). The only new per-draw cost is one `m_dirty.test(...)` (same as the neighbouring `unlikely(m_dirty.test(...))` checks at `:7388-7421`).

**Classification (only when the dirty flag is set).** `UpdateDrawFilter()` fills a small POD from `m_state` (`renderTargets[0]`, `renderStates[D3DRS_ZENABLE]`, `renderStates[D3DRS_ALPHATESTENABLE]`, the bound pixel shader's cached bits), calls `D3D9DrawFilter::Update`, compares with the previous result, and on a change:
- sets `MultiSampleState` dirty if the ATOC decision changed (reuse `m_atocEnabled`, `:6915-6917`),
- re-emits `BindShader<PixelShader>` with the selected variant if the SRS choice changed,
- ORs the bound-texture mask into `m_textureSlotTracking.samplerStateDirty` if the LOD-bias choice changed (`d3d9_device.h:135`).

**CS thread (consumer only).** The CS lambdas receive the decision by value (`cShader`, `cBias`). They must never read classifier state.

## Answers to the Seven Questions

### 1. Multisample state, ATOC, and sample-rate shading

**ATOC.**
- Decision function: `D3D9DeviceEx::UpdateAlphaToCoverangeAndAlphaTest` (`d3d9_device.cpp:6893-6927`; declared `d3d9_device.h:972`). Today ATOC is on only if (AMD and `D3DRS_POINTSIZE == A2M1`) or (non-AMD and `D3DRS_ADAPTIVETESS_Y == ATOC` and `ALPHATESTENABLE`) (`:6901-6905`), and RT0 is multisampled (`:6908-6913`). Result is cached in `m_atocEnabled` (`d3d9_device.h:1636`); a change sets `MultiSampleState` dirty (`:6915-6917`).
- Callers: `SetRenderTargetInternal` `:1797`, `SetRenderState` `D3DRS_ALPHATESTENABLE` `:2413`, the AMD hack `:2561`, the NVIDIA hack `:2651`. Reset clears it at `:8880`.
- Consumption: `BindMultiSampleState` (`:6930-6944`) builds a `DxvkMultisampleState` with `setAlphaToCoverage(m_atocEnabled)` and emits `ctx->setMultisampleState`. It is applied in `PrepareDraw` at `:7417-7418`.
- **M1 change:** add `|| (m_d3d9Options.forceAlphaToCoverage && m_state.renderStates[D3DRS_ALPHATESTENABLE] != 0)` to the vendor-hack condition around `:6905`. The existing multisample check at `:6913` keeps it MSAA-only. No classifier needed. Note: `D3DRS_ALPHATESTENABLE` already calls this function (`:2412-2415`), so no new hook is required. If a per-shader ATOC opt-out is wanted later, also call it from `SetPixelShader`.
- **Side effect to design around:** when ATOC is on, the in-shader alpha test is turned off (`m_alphaTestEnabled = ALPHATESTENABLE && !m_atocEnabled`, `:6922`; `BindAlphaTestState` then sets compare op `ALWAYS`, `:7162-7174`). So coverage equals raw alpha, not "alpha vs reference". The plan's "adjust the alpha value in the generated shader so coverage is centred on the game's alpha reference" has no config-level hook. The reference reaches shaders as push data (`:2504-2506`, `d3d9_shader.cpp:757-761`) and alpha-test code is emitted by the `dxbc-spirv` lowering (`BuiltIn::eLegacyAlphaTest`, `d3d9_shader.cpp:60`, `:572-573`). Re-centring would be a new IR rewrite in the front-end pass `D3D9ShaderLowerLegacyInputPass` (`d3d9_shader.cpp:13`), which is allowed under the "front end only" rule but is new shader code, not a hook. I could not inspect the library side (submodule empty), so treat as MEDIUM confidence until Phase 1 populates it.
- Vulkan side: ATOC is dynamic where possible (`dxvk_graphics.cpp:392-397`, `:499-510`; `dxvk_constant_state.h:246-269`), so toggling it is cheap. It is not supported together with sample-mask exports (`:393`).

**Sample-rate shading.**
- Option read: `d3d9.forceSampleRateShading` (`d3d9_options.cpp:61`, `d3d9_options.h:114`).
- Sole consumers in the D3D9 tree: `InitShaderOptions` (`d3d9_device.cpp:7867-7868`) sets `EnableSampleRateShading` once on the device-wide `m_dxvkShaderOptions`; `CreateFixedFunctionFS` (`d3d9_fixed_function.cpp:121-123`) picks `d3d9_fixed_function_frag_sample` over `d3d9_fixed_function_frag` once at module-set creation.
- Backend: the flag becomes `DxvkShaderFlag::HasSampleRateShading` in metadata (`dxvk_shader_ir.cpp:190-191`, also set from sample-interpolated inputs at `:762-767`) and triggers `ioPass.enableSampleInterpolation()` when there is no `linkage->sampleLocations` (`:2093-2096`). The pipeline then sets `sampleShadingEnable = TRUE, minSampleShading = 1.0` (`dxvk_graphics.cpp:381-384`); the fragment-output library keeps it as static state (`:495-497`, `:530-531`); the graphics-pipeline flag `HasSampleRateShading` (`:1070-1072`) only switches how rasterization samples are applied dynamically (`dxvk_context.cpp:6850-6855`).
- **Verdict: shader-level and pipeline-static. Not dynamic state.** `sampleShadingEnable` is not among the dynamic states DXVK enables (`dxvk_graphics.cpp:504-518`).
- **Cost of switching per draw:**
  - Shader: each pixel shader needs a second `DxvkShader` compiled with the flag. `DxvkIrShaderCreateInfo::hash/eq` memcmp the whole options struct (`dxvk_shader_ir.cpp:11-30`), so the on-disk shader cache keeps the variants apart (`dxvk_shader_cache.cpp:716-726`).
  - **In-process key collision (must fix):** the D3D9 module key hashes only bytecode plus `D3D9ShaderOptions` (`d3d9_device.cpp:8008-8014`), not `m_dxvkShaderOptions`. Two variants of the same bytecode would collide in `D3D9ShaderModuleSet::m_modules` (`d3d9_shader.h:260-263`) and in the shader name. Give the SRS variant a salted key (extra `hasher.update` only for the variant) and leave the base key byte-identical, so base hashes, dump file names and exclusion lists are unchanged.
  - Pipelines: each (VS, PS-variant) pair is its own `DxvkGraphicsPipeline` (`dxvk_pipemanager.cpp:220-260`); with graphics pipeline libraries the PS variant is another fragment library (compiled on a worker after `registerShader`, `:302-309`) and another fragment-output library state, then fast-linked. Without GPL support (`dxvk_device.cpp:113-120`) every new combination is an inline compile on first draw, which is stutter. **Verify GPL is active in the log line "Graphics pipeline libraries supported" (`dxvk_pipemanager.cpp:180-181`) before relying on variants.**
  - Dirtying: no new D3D9 dirty bit is needed for the state itself; it is one `bindShader` CS command per class change. Per-draw `EmitCs` breaks the draw-batching shortcut (`:3096-3104`, reset at `d3d9_device.h:1229-1232`), so only emit on change.
  - FF path: `UseProgrammablePS()` false uses `BindFFUbershader` (`:7621-7632`); `D3D9FFShaderModuleSet` needs a second ubershader instance for scene mode.
- **Cheap shortcut to test first (Phase 0 config C):** if SWTOR resolves the MSAA scene and draws UI into a non-multisampled target, global `forceSampleRateShading` already leaves UI untouched, because sample shading has no effect on a 1-sample pipeline. Then `scene` mode reduces to excluding specific materials, and the classifier's first stage is simply "RT0 is multisampled" (already computed at `:6908-6912`). Treat this as an expectation to verify, not a fact.

### 2. Sampler state and LOD bias

- Only consumer: `BindSampler` (`d3d9_device.cpp:7188-7266`). The CS lambda computes `lodBias = cState.mipLodBias + m_d3d9Options.samplerLodBias` at `:7243-7244`, optionally clamps negatives (`d3d9.clampNegativeLodBias`, `:7246-7247`, option `d3d9_options.cpp:77`), and calls `key.setLodRange(maxMipLevel, 16.0f, lodBias)` (`:7249`). The option itself is clamped to [-2.0, 1.0] (`d3d9_options.cpp:88`).
- **Correction to the plan:** the bias is inside `else if (cState.mipFilter)` and `cIsMultiMip` (`:7231-7250`). Single-mip textures (typical UI) take the `setLodRange(0, 1, 0)` branch (`:7233`) and never receive a bias. The stock global option is therefore already safe for mip-less UI textures; M3 only matters for UI or atlas textures that do have mip chains, which Phase 2 question 5 answers. Test stock `d3d9.samplerLodBias` first, as the plan says.
- **Not per draw.** `BindSampler` runs from `UndirtySamplers` (`:7293-7300`), called from `PrepareDraw` only for slots in `samplerStateDirty & usedTextureMask` (`:7397-7399`). Dirty sources: `SetStateSamplerState` (`:4620`), `SetStateTexture` cube/mip/format changes (`:4672`, `:4679`, `:4697`), depth-mask changes (`:6261`).
- **Scene-only bias design:** compute `cSceneBias` on the app thread in `BindSampler` from the cached draw class and capture it by value next to `cState`, replacing the `m_d3d9Options.samplerLodBias` read at `:7244`. When the class (scene vs not, after exclusions) changes, OR the bound-texture mask into `m_textureSlotTracking.samplerStateDirty`; `PrepareDraw` rebinds only the slots the current shaders use (`usedTextureMask`, `:7373-7374`). Per flip cost is up to 16 samplers of CS commands plus a mutexed lookup each (`dxvk_sampler.cpp:535-537`). Flips happen at scene/UI boundaries (rare); a per-material exclusion list could flip per draw and would rebind every time, so keep M3's exclusion list short and measure.
- Sampler-pool safety: `EnsureSamplerLimit` (`:7541-7601`) bounds live sampler count by `DxvkSamplerPool::MaxSamplerCount`; a second bias value at most doubles distinct sampler keys, so this is not a concern.
- Alternative with no rebinding: none in front-end code. Bias cannot be moved into the D3D9 shader (no per-draw bias constant exists), so rebinding is the mechanism.

### 3. Draw-classifier hooks and dirty mechanism

Mechanism: `enum class D3D9DeviceDirtyFlag : uint32_t` (`d3d9_device.h:58-88`), stored in `D3D9DeviceDirtyFlags m_dirty` (`:1620`), a `Flags<>` over `uint32_t` (`src/util/util_flags.h:14`). There are 27 enumerators, so five bits are free. (The plan says `D3D9DeviceFlag`; the real name is `D3D9DeviceDirtyFlag`.) Add `DrawFilter` at the end, and add it to the initial all-dirty set at `d3d9_device.cpp:131-149`.

| Input | Where it changes (set the flag after the existing early-out) |
| --- | --- |
| RT0 binding, multisample, null | `SetRenderTargetInternal` `:1699-1821` (after `:1755`, near `:1765`) |
| Depth-stencil surface | `SetDepthStencilSurface` `:1843-1874` (near `:1855`) |
| Alpha test enable | `SetRenderState` `D3DRS_ALPHATESTENABLE` `:2412-2415` (already routes to `UpdateAlphaToCoverangeAndAlphaTest`) |
| Depth test / write (UI is usually depth off) | `SetRenderState` `D3DRS_ZENABLE` `:2448-2457`, `D3DRS_ZWRITEENABLE` `:2430-2440` (reuse existing `case` bodies) |
| Pixel shader | `SetPixelShader` `:3953-4005` (after `:3975`; covers FF fallback at `:3986-3993`) |
| Device reset | `ResetState` region `:8879-8881`: clear cached class like `m_atocEnabled` |

Notes:
- State blocks funnel through the same device setters (`d3d9_stateblock.h:211-254`) so no extra hooks are needed; recording mode returns before mutating state (`:2366-2367`, `:3958-3959`) so the flag is never set while recording.
- Evaluate lazily in `PrepareDraw` (before `BindMultiSampleState`, around `:7417`) rather than in each setter. SWTOR often changes several inputs between draws; lazy evaluation collapses them into one classification.
- `m_inScene`/`BeginScene` (`:1896-1905`) is a boolean only and unrelated to the plan's "scene"; do not use it.
- Classifier stages, cheapest first: (a) RT0 multisampled / non-null / size (available from `D3D9CommonTexture::Desc()`, fields `MultiSample`, `MultisampleQuality`, `IsBackBuffer` at `d3d9_common_texture.h:45-48`, as already used at `:6908-6912`); (b) depth state; (c) alpha test; (d) per-shader exclusion bits. Depth-only shadow passes bind a null or absent RT0 (`HasRenderTargetBound`, `d3d9_device.h:1510-1513`; `BindFramebuffer` null handling `:6710-6737`) and map to "excluded".

### 4. Pixel-shader hash at bind time

- The hash used in `DXVK_SHADER_DUMP_PATH` file names is `DxvkShaderHash::toString()` (`dxvk_shader_key.cpp:40-64`): stage prefix `fs.`/`vs.` plus 32 lowercase hex characters, which is the MD5 digest bytes in order. Dumps are written by `DxvkIrShader::convertIr` (`dxvk_shader_ir.cpp:2185-2213`; path from `dxvk_shader.cpp:73-76`; D3D9 source dump name `d3d9_shader.cpp:1159-1162`).
- It is computed in `CreateShaderModule` (`d3d9_device.cpp:8008-8014`) as MD5 of (bytecode, then the 3-byte `D3D9ShaderOptions`: `isSWVP`, `d3d9FloatEmulation`, `forceSamplerTypeSpecConstants`; `d3d9_shader.h:20-39`, `static_assert` size 3).
- **It is not retained on the object.** `D3D9CommonShader` (`d3d9_shader.h:88-130`) holds only `m_analysis` and `m_shader`; `GetName()` returns `m_shader->debugName()` by value (a `std::string` copy, `:106-108`). `DxvkShader::debugName()` is pure virtual (`dxvk_shader.h:341`). So reading the hash at `SetPixelShader` today would allocate.
- **Cheap fix:** store the `DxvkShaderHash` (24 bytes: stage, size, 4 dwords, `dxvk_shader_key.h:80-84`) in `D3D9CommonShader`; the constructor already receives it (`d3d9_shader.h:96`). `SetPixelShader` already fetches `GetCommonShader(shader)` (`:3965`), so the filter bits are one pointer dereference away. Better still, use the precomputed `excludeSrs`/`excludeLod` bits and never compare hashes at all.
- Config lists hold name strings. Compare via `toString()` once at creation; the config strings must be lowercased (`Config::toLower`, `config.h:106`).
- **Hash stability pitfall:** the hash depends on `d3d9FloatEmulation`, which is auto-selected from the driver (`d3d9_options.cpp:90-104`: Strict on NVIDIA proprietary >= 565.57.1, otherwise Enabled), on `isSWVP` (`:7877`), and on `forceSamplerTypeSpecConstants`. Changing `d3d9.floatEmulation`, SWVP mode, or crossing the driver threshold renames every shader. Record these settings next to the frame map and hash lists.
- The SRS variant must not change the base hash (see Q1).

### 5. Config and profile structure

- `Config` stores a flat `OptionMap` of strings (`config.h`, `m_options`); typed getters exist only for `std::string`, `bool`, `int32_t`, `float`, `Tristate` (`config.h:115-133`, implementations `config.cpp:1576-1702`). **There is no list type.** Read list options as `std::string` and split in `D3D9Options` (or in `D3D9DrawFilter`'s constructor) on `,`, trim, lowercase, and insert into an `std::unordered_set<std::string>`.
- The key/value parser (`parseUserConfigLine`, `config.cpp:1501-1546`): keys use `[0-9A-Za-z._]`; a value ends at the first unquoted whitespace, so write lists as `a,b,c` with no spaces (or quote them). `[swtor.exe]` section headers match `env::getExeName()` (`:1508-1518`). Lines starting with `#` are ignored because no valid key precedes `=`.
- Profile table: `const static ProfileList g_profiles` (`config.cpp:19-22`), entries are `{ R"(\\Name\.exe$)", {{ { "key", "value" }, ... }} }`; first regex match wins, case-insensitive POSIX extended (`findProfile`, `:1431-1449`). No SWTOR entry exists (grep for `swtor` finds only unrelated "Star Wars" entries). Add `{ R"(\\swtor\.exe$)", {{ ... }} }`. The matched profile is logged at startup (`:1736-1743`), which is a free verification step.
- Options struct: `D3D9Options` members and defaults (`d3d9_options.cpp:36-80`, header `d3d9_options.h`); the device keeps its own copy (`d3d9_device.h:1562`), read from the CS thread through `this` captures (for example `:7221`, `:7238`, `:7244`). New scalar keys follow the existing pattern; clamp bias like `:88`.
- Buffer options in 3.2.1 (resolves the plan's M0 "check which survive"): `d3d9.cachedDynamicBuffers` is gone; present are `cachedWriteOnlyBuffers` (`:68`), `deviceLocalConstantBuffers` (`:69`), `allowDirectBufferMapping` (`:70`), `forceDrawTimeBufferUpload` (`:71`), `ignoreDefaultBufferLockRange` (`:72`).
- Compiler threads: `dxvk.numCompilerThreads` (`dxvk_options.cpp:8`, used `dxvk_pipemanager.cpp:90-91`). `dxvk.enableGraphicsPipelineLibrary` exists (`dxvk_options.cpp:9`).

### 6. State cache and pre-warming

- **Nothing remains of the old state cache.** There is no `DxvkStateCache`; `src/dxvk` contains `dxvk_shader_cache.*` only. `DxvkShaderCache` is an on-disk cache of converted shaders keyed by (name, `DxvkIrShaderCreateInfo`) (`dxvk_shader_cache.cpp:30-47`, `:716-726`), stored under `%LOCALAPPDATA%\dxvk` or `DXVK_SHADER_CACHE_PATH`, file name = FNV hash of the last two path components of the exe (`:612-668`). It does not store pipeline state vectors. No `VkPipelineCache` is used by DXVK (`pipelineCache` appears only in `dxvk_shader.*`, 4 matches), so the driver pipeline cache is the driver's concern.
- **What is already warm.** `D3D9CommonShader`'s constructor calls `createCachedShader` then `registerShader` (`d3d9_shader.cpp:1188-1199`; `dxvk_device.cpp:524-541`, `:578-580`), which creates the shader's pipeline library and queues it on the worker pool at Normal priority (`dxvk_pipemanager.cpp:302-309`). `BindShader` escalates to High priority on first bind (`d3d9_device.cpp:7609-7610`; `dxvk_pipemanager.cpp:312-327`). So every shader a game creates at load time is compiled in the background without any fork code.
- **What is cold.** The first draw with a new (VS, PS, state vector) triple: `DxvkContext::lookupGraphicsPipeline` (`dxvk_context.cpp:9142-9150`) then `DxvkGraphicsPipeline::getPipelineHandle` (`dxvk_graphics.cpp:1109-1139`) creates an instance, fast-linking from libraries when possible and queuing an optimised compile at Low priority (`:1133-1134`).
- **Can it be done without touching `src/dxvk`? Not for state-vector replay.** `DxvkPipelineManager` is reachable only through `DxvkDevice::m_objects` (`dxvk_device.cpp:279-284`, `:579`, `:585`), and `DxvkDevice` exposes only `registerShader` and `requestCompileShader` publicly (`dxvk_device.h:631-633` and the matching declaration). `DxvkGraphicsPipeline::compilePipeline(state)` is public (`dxvk_graphics.h:601`) but unreachable from outside. The only front-end-only route is synthetic draws pushed through the D3D9 device's own CS (zero-area scissor, matching RT format and sample count), which costs real CS work, depends on the game's RT formats, and is fragile. Recommendation: **do not build state-vector persistence first.** Use `DXVK_HUD=compiler` plus the diagnosis (plan's table) to find whether first-use pipeline link is a significant stutter source on this GPU. If it is, make an explicit decision to carry a tiny additive seam in `dxvk_device.{h,cpp}` (expose one method that creates a graphics pipeline and calls `compilePipeline`), and accept that `src/dxvk` is no longer untouched. If the diagnosis points at buffers, frame pacing, or compiler thread count, M0 needs no pre-warming code at all.
- Related upstream change in this tree's history: commit `1970773e` "[dxvk] Avoid returning a null handle when a fast pipeline becomes ready" shows this path is still active upstream; rebase conflicts are likely if the seam touches the same files.

### 7. CS thread split

- Yes, it dictates placement. The app thread owns `m_state` (`d3d9_device.h:1690`) under `D3D9DeviceLock` (`:1055-1057`, `D3D9Multithread` `:1617`). Draw and state commands are packed into chunks by `EmitCs`/`EmitCsCmd` (`:1228-1269`) and executed later on `DxvkCsThread m_csThread` (`:1659`, created at `d3d9_device.cpp:57`) against a private `DxvkContext`.
- **Classification must run on the app thread**, where RT0, render states and the bound shader exist. By the time a lambda runs, `m_state` may already describe later draws.
- Existing precedent: `BindSampler` snapshots `cState`, `cIsCube`, `cIsMultiMip`, `cIsDepth` by value on the app thread (`:7199-7206`) but also reads `m_d3d9Options` and `m_dxvkDevice` through the captured `this` (`:7199`, `:7221`, `:7238`, `:7260`). That is safe only because those members are immutable after construction. Anything the classifier writes must be passed by value.
- Do not store a mutable "current class" in a member that a lambda dereferences. The one exception pattern in the tree (`m_lastSamplerStats`, `:7264`) is an atomic written from the CS thread and read on the app thread; avoid inventing more of those.
- Draw batching: consecutive draws append to one CS command while `m_csDataType` is unchanged (`:3096-3104`, `:3148-3155`). Any `EmitCs` between draws ends the batch. Therefore the classifier should emit nothing when the class did not change.

## Patterns to Follow

### Pattern 1: Lazy, dirty-flag-gated classification

**What:** state setters only set `D3D9DeviceDirtyFlag::DrawFilter`; `PrepareDraw` runs the classifier when set, caches the result in a POD member, and diffs against the previous result.
**When:** always. Mirrors `MultiSampleState`/`AlphaTestState` (`:7417-7421`).
**Example:**
```cpp
// d3d9_device.cpp, in PrepareDraw, next to the other unlikely(m_dirty.test(...)) checks
if (unlikely(m_dirty.test(D3D9DeviceDirtyFlag::DrawFilter)))
  UpdateDrawFilter();   // clears flag, calls m_drawFilter.Update(...), diffs, emits only on change
```

### Pattern 2: Precompute per-shader facts at creation

**What:** resolve exclusion-list membership in `D3D9CommonShader`'s constructor and store two bits plus the `DxvkShaderHash`. **Why:** shader creation is rare and already allocates strings; draws and binds must not.

### Pattern 3: Variant by salted key

**What:** SRS variant = same bytecode, `m_dxvkShaderOptions` with `EnableSampleRateShading` set, module key with an extra salt byte. Base variant key stays byte-identical to stock. Create the variant lazily on first request (shader conversion is lazy, `dxvk_shader_ir.cpp:2185-2213`) and register it (`registerShader`) so its pipeline library compiles in the background.

### Pattern 4: Off means byte-identical to upstream

**What:** with no new keys set, no new dirty flag is ever set (guard each added `m_dirty.set` with a constant-per-device bool, or make `Update` return "no change"), no variant is created, hashes are unchanged. This is how the "behaves exactly like upstream" rule is testable.

## Anti-Patterns to Avoid

### Anti-Pattern 1: Hashing or `toString()` on bind or draw
**Why bad:** `toString()` allocates a 36-byte string; SWTOR issues thousands of draws per frame on one thread. **Instead:** cached bits at creation time.

### Anti-Pattern 2: Global flag flip for SRS
**What:** toggling `EnableSampleRateShading` on `m_dxvkShaderOptions` around draws. **Why bad:** it is read at shader conversion, not at draw time; existing shaders would not change, new ones would silently collide in `m_modules`. **Instead:** per-shader variants as above.

### Anti-Pattern 3: Reading classifier state from CS lambdas
**Why bad:** data race with the app thread and wrong draw attribution. **Instead:** capture by value.

### Anti-Pattern 4: Classifying inside every setter
**Why bad:** `SetRenderState` is the hottest entry point (`:2358`), and several setters fire between draws. **Instead:** set the flag, classify once in `PrepareDraw`.

### Anti-Pattern 5: Persisting a pipeline state vector format first
**Why bad:** large new surface, cannot be replayed without a `src/dxvk` seam (Q6), and may address a non-problem. **Instead:** diagnose first.

## Scalability Considerations (draw-call load, SWTOR main thread)

| Concern | Typical frame (thousands of draws) | Worst case (Fleet crowds, many state flips) |
| --- | --- | --- |
| Classifier cost | One bit test per draw; `Update` runs on RT/shader/state changes only | Bounded by state-change count; make `Update` branch-only, no allocation |
| SRS variant switches | Few per frame at scene/UI/post boundaries | Per-material exclusions flip `bindShader` often; each flip ends CS draw batching |
| LOD-bias rebinds | A handful per frame | Per-material LOD exclusion can rebind up to 16 samplers per flip; keep list short |
| Shader/pipeline variants | Up to 2x pixel-shader libraries and fragment-output states | Without GPL, 2x inline compiles on first use; check the log for GPL |
| Per-feature acceptance | Plan's rule: 1% lows must not drop more than 10% with features off | Measure with all keys unset to isolate classifier overhead |

## Suggested Build Order

Dependencies first; each step is independently shippable and testable (matches the plan's tagged builds).

| Step | Component | Depends on | Notes |
| --- | --- | --- | --- |
| 0 | Initialise submodules; stock build of 3.2.1 | none | `git submodule update --init --recursive`; blocks everything |
| 1 | Config plumbing: `D3D9Options` keys, a list-splitter helper, SWTOR profile entry (initially empty or keys defaulting off) | step 0 | Enables per-key testing; profile entry can wait until M4 but is trivial |
| 2 | M1 `forceAlphaToCoverage` | step 1 | One condition at `d3d9_device.cpp:6905`. No classifier needed. Re-centring is a separate, optional shader task (new IR pass in `d3d9_shader.cpp`) |
| 3 | Retain `DxvkShaderHash` in `D3D9CommonShader`; log it at debug when a PS binds (diagnostics only) | step 0 | Gives the Phase 2 frame map stable ids without extra tooling and de-risks hash stability (record float-emulation/SWVP settings) |
| 4 | `D3D9DrawFilter` skeleton + `DrawFilter` dirty flag + `UpdateDrawFilter()` with stage (a) RT-based classification and logging only (no behaviour change) | steps 1, 3, Phase 2 frame map | Validates classification against RenderDoc captures before any feature depends on it |
| 5 | Per-shader exclusion bits from config lists | steps 3, 4 | Creation-time lookup; fail-safe: unknown hash = scene |
| 6 | M2 SRS variants: second DxvkShader per PS (salted key), second FF ubershader, bind-time selection | steps 4, 5 | Largest item; verify GPL active; watch `DXVK_HUD=compiler` |
| 7 | M3 scene-only LOD bias in `BindSampler` + sampler dirtying on class change | steps 4, 5 | Optional; only if stock `d3d9.samplerLodBias` harms UI or atlas textures |
| 8 | M0 pre-warming (only if diagnosed) | diagnosis; explicit decision on a `src/dxvk` seam | Independent of steps 2-7; config-only M0 items (threads, pacing, buffer options) need no code |
| 9 | M4 profile and README | steps 2-7 | Profile entry carries keys only; hash lists stay in `dxvk.conf` |

Parallelism: steps 2 and 3 are independent. M0 (step 8) is independent of the image-quality chain and, per the plan, comes first in calendar order; its config-only items can be done before step 1.

## FORK-PLAN.md "Architecture" Section: Claim Audit

Status key: **Confirmed**, **Adjust** (true in spirit, needs change), **Wrong**.

| # | Claim in FORK-PLAN.md | Status | Evidence and adjustment |
| --- | --- | --- | --- |
| 1 | "All changes live in DXVK's D3D9 front end; `src/dxvk` stays untouched" | **Adjust** | True for M1, M2, M3. False for state-vector pre-warming (Q6): needs a small `src/dxvk` seam, or must be dropped. |
| 2 | Options in `src/d3d9/d3d9_options.h/.cpp`, "read once at device creation" | **Confirmed** | `d3d9_options.cpp:32-114`; device copy `d3d9_device.h:1562`. No list parser exists; split strings manually (Q5). |
| 3 | Profile in `src/util/config/config.cpp`, a `swtor.exe` entry | **Confirmed** | `g_profiles` `config.cpp:22`, regex first-match `:1431-1449`. User `dxvk.conf` overrides profile (`dxvk_instance.cpp:32-33`, `config.cpp:1557-1560`). No SWTOR entry exists yet. |
| 4 | New `src/d3d9/d3d9_draw_filter.h/.cpp` | **Confirmed** | Must also be added to `src/d3d9/meson.build` (list at `:17`). |
| 5 | "One function labels the draw from bound render target, render states, and pixel shader hash" | **Adjust** | One function for the class, but the shader hash must first be retained on `D3D9CommonShader` (Q4), and exclusion should be precomputed bits, not a hash read. Output is a class plus two feature bits, not a single label. |
| 6 | State hooks: "where multisample state and sampler state are prepared" | **Adjust** | Multisample state (`BindMultiSampleState` `:6930`) carries only ATOC and the sample mask. **SRS is not there**; it is shader selection (`BindShader` `:7605`, `BindFFUbershader` `:7622`, `CreateShaderModule` `:8008`). Sampler hook is `BindSampler` `:7243-7249`. |
| 7 | "Hook sites are single lines calling into the new files" | **Adjust** | True for ATOC, dirty-flag sets, LOD bias read. SRS needs shader-variant plumbing in `d3d9_shader.*`, `d3d9_fixed_function.*` and the module key, roughly tens of lines. Budget the rebase accordingly. |
| 8 | "Classification runs when relevant state changes and the result is cached; no per-draw hashing or allocation" | **Confirmed (mechanism specified)** | Use `D3D9DeviceDirtyFlag::DrawFilter` (5 spare bits, `d3d9_device.h:58-88`), evaluate in `PrepareDraw`. |
| 9 | "File names and function boundaries … confirm against 3.0 tree" | **Confirmed** | File names unchanged. Real names: `D3D9DeviceDirtyFlag` (not `D3D9DeviceFlag`), `UpdateAlphaToCoverangeAndAlphaTest` (sic), `BindSampler`, `PrepareDraw`. |
| 10 | "Hash lists loaded from `dxvk.conf`, not compiled in" | **Confirmed** | Feasible. Caveat: hash names depend on driver-selected float emulation and SWVP (`d3d9_options.cpp:90-104`, `d3d9_device.cpp:8010`). |
| 11 | "An unknown shader hash is treated as a normal scene draw" | **Confirmed** | Natural with bits defaulting to false. |
| 12 | "Every feature is off unless its config key is set" | **Confirmed** | Requires that the base shader key stays byte-identical (Q1) and no dirty flag fires when off. |
| 13 | M1: "DXVK already implements alpha-to-coverage for vendor-specific switches; M1 reuses that path" | **Confirmed** | `:6893-6944`, `:2548-2563`, `:2640-2653`. MSAA-only via `:6913`. |
| 14 | M1: "adjust the alpha value in the generated shader so coverage is centred on the alpha reference" | **Adjust** | With ATOC on, in-shader alpha test is disabled (`:6922`, `:7169`). Re-centring needs a new IR rewrite in `D3D9ShaderLowerLegacyInputPass` (`d3d9_shader.cpp:13`, `:740-767`); alpha-test emission itself is in the `dxbc-spirv` submodule. MEDIUM confidence. |
| 15 | M2: "each distinct sample-shading setting may create extra pipeline variants" | **Confirmed, understated** | It creates extra **shader** variants (compile-time IR flag) and so extra pipelines (Q1). |
| 16 | M2: "stock `forceSampleRateShading` applies to every multisampled draw" | **Adjust** | It applies to every fragment shader (`d3d9_device.cpp:7867`, FF `:121`); it only has effect on multisampled pipelines. Expect UI on a 1-sample target to be unaffected (verify in Phase 0 config C). |
| 17 | M3: "stock `samplerLodBias` applies to every sampler" | **Adjust** | Applies only to multi-mip textures with a mip filter (`:7231-7250`); single-mip UI textures already immune. |
| 18 | M0: "Upstream retired its similar state cache once GPL arrived, so this is new code" | **Confirmed** | No state cache in tree; `dxvk_shader_cache.*` stores shaders only. |
| 19 | M0: "records shader and state combinations to a file, then compiles them on worker threads" | **Adjust** | Shader-level compile is already automatic at creation (`dxvk_pipemanager.cpp:302-309`). State-vector replay needs a `src/dxvk` seam (Q6). Gate on diagnosis. |
| 20 | M0: "`dxvk.numCompilerThreads` in the SWTOR profile" | **Confirmed** | `dxvk_options.cpp:8`, `dxvk_pipemanager.cpp:90-91`. |
| 21 | M0: "`d3d9.cachedDynamicBuffers` and `d3d9.allowDirectBufferMapping`; check which survive" | **Adjust** | `cachedDynamicBuffers` gone; `allowDirectBufferMapping` survives plus `cachedWriteOnlyBuffers`, `forceDrawTimeBufferUpload`, `ignoreDefaultBufferLockRange` (`d3d9_options.cpp:68-72`). |
| 22 | Summary: "DXVK 3.0 … descriptor heaps, dynamic rendering, graphics pipeline libraries"; "branch from `v3.0`" | **Adjust** | The tree is 3.2.1 (already decided in `.planning/PROJECT.md`). GPL is conditional on driver support (`dxvk_device.cpp:113-120`) and can be switched off with `dxvk.enableGraphicsPipelineLibrary`. |
| 23 | Phase 1: "`git clone --recursive`" | **Adjust (new finding)** | The working tree has uninitialised submodules; run `git submodule update --init --recursive` before building. |

## Sources

- Direct source reading of this tree (all citations above), branch `swtor` at `346f180f`. Confidence HIGH for code paths and line numbers.
- `FORK-PLAN.md` (Architecture, Phase 3), `.planning/PROJECT.md`, `.planning/codebase/ARCHITECTURE.md`, `.planning/codebase/CONVENTIONS.md`, `AGENTS.md`.
- Not verified at runtime: GPL availability on the target GPU and driver, whether SWTOR resolves MSAA before drawing UI, hash stability across driver updates. These are Phase 0/2 measurements, not research gaps in the code.
- Not inspectable: `subprojects/dxbc-spirv` (empty submodule). Claims about alpha-test lowering inside the library are inferred from the front-end side only.
