# SWTOR DXVK fork: development plan

Dec 20, 2026 · @Josh

## Summary

The fork adds three image-quality features to DXVK 3.0’s Direct3D 9 path for SWTOR: alpha-to-coverage on foliage, supersampling limited to the 3D scene, and a texture LOD bias limited to world textures. Together they aim to match the look of driver-forced SGSSAA without the blurry text, the flicker on reflective surfaces, or the frame-rate cost. It also targets the intermittent stutter seen under stock DXVK.

The work is gated. Phase 0 compares stock DXVK 3.0 against the current DX9 setup (4x MSAA through NVIDIA Profile Inspector, about 140 fps at 3440x1440). If stock DXVK is less smooth, a stutter diagnosis follows, and the project stops only if the cause lies outside DXVK.

The features are built as general DXVK options switched on by a SWTOR profile, not as hard-coded game hacks. That keeps the diff against upstream small and each feature testable in isolation.

## Goals and non-goals

**Goals**

- Smooth edges on alpha-tested geometry (foliage, fences, grates) at close to plain-MSAA cost.
- Supersampled shading on the 3D scene, with the UI and text left untouched.
- Sharper world textures without shimmer on specular or reflective materials.
- Frame times no worse than the DX9 baseline, with DXVK-side stutter removed and headroom left for OBS.
- A diff small enough to rebase onto new DXVK releases in under an hour.

**Non-goals**

- Ray tracing, DLSS, or frame generation. The game supplies no scene geometry or motion vectors for them.
- Rewriting DXVK’s binding or pipeline model. DXVK 3.0 already uses descriptor heaps, dynamic rendering, and graphics pipeline libraries.
- Reducing SWTOR’s own CPU cost. The main-thread draw-call load belongs to the game and a translation layer cannot remove it.
- Supporting the DX12 Experimental client. It does not go through DXVK.

## In-game graphics settings

SWTOR’s own graphics settings change what the fork sees, so they are fixed and recorded for every capture. Three matter most: Anti Aliasing, Shader Complexity, and Character Texture Atlasing.

| Setting                                                    | Effect on the fork                                                                                                                                            | Value for testing                                                                           |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| Anti Aliasing                                              | Under DXVK this sets the MSAA sample count on the scene targets. Alpha-to-coverage and sample-rate shading do nothing without it.                             | On under DXVK (start at Medium). Off on native DX9, where the driver forces AA.             |
| Shader Complexity                                          | Selects which shader variants the game uses, so it changes the shader hashes in the frame map and exclusion lists.                                            | Pick one value and keep it. Rebuild the hash lists if it changes.                           |
| Character Texture Atlasing                                 | Merges character textures to cut draw calls. A negative LOD bias can bleed neighbouring atlas tiles together at seams. Atlas building may also cause hitches. | Test on and off in the stutter diagnosis. Exclude atlased textures from M3 if seams appear. |
| Vertical Sync                                              | Competes with DXVK’s and the driver’s present settings.                                                                                                       | Off in game. Control sync in one place only.                                                |
| Frame Rate                                                 | The game’s limiter and DXVK’s `d3d9.maxFrameRate` pace frames differently.                                                                                    | Use one limiter, never both. Compare them in the stutter diagnosis.                         |
| Full Screen Exclusive mode                                 | DXVK emulates exclusive fullscreen. Affects frame pacing, G-Sync, alt-tab, and OBS capture.                                                                   | Test both modes in Phase 0 and keep the smoother one.                                       |
| Resolution, Refresh Rate                                   | Fixed test conditions.                                                                                                                                        | 3440x1440 at 180 Hz for every capture.                                                      |
| Texture Anisotropy                                         | Overridden by `d3d9.samplerAnisotropy`.                                                                                                                       | Any; 16x comes from DXVK.                                                                   |
| Texture Quality                                            | Sets texture resolution and mip levels, which is what the LOD bias acts on.                                                                                   | Highest.                                                                                    |
| Bloom                                                      | A post-process pass. Must be classified as post-process, not scene. Suspected in highlight flicker under forced AA.                                           | On, then off if flicker appears, to isolate it.                                             |
| Enhanced Shadows                                           | An extra screen-space shadowing pass that reads scene depth. Shows up in the frame map as its own pass.                                                       | On for the frame map. Confirm in RenderDoc what it does.                                    |
| Conversation Depth Of Field                                | A post-process pass active in cutscenes only.                                                                                                                 | On; covered by the cutscene correctness test.                                               |
| Shadow Quality, Shadow Map Cascades, Shadow Map Resolution | Control the shadow-map passes: how many, and how large. These are depth-only draws the classifier must skip. More cascades mean more draw calls.              | Fixed at the preferred values. Note them in the frame map.                                  |
| Character Level of Detail, Visible Character Limit         | Set how many character draws the main thread issues in crowds. The largest in-game lever on Fleet frame times.                                                | Fixed. Lower the character limit first if Fleet 1% lows miss target.                        |
| Grass Quality, Grass Render Distance, Tree Quality         | Set how much alpha-tested geometry is drawn, which is the alpha-to-coverage workload.                                                                         | High for M1 testing, so the worst case is measured.                                         |
| Colorblind                                                 | Expected to be a colour filter with no effect on the fork.                                                                                                    | Off.                                                                                        |

Keep a copy of `client_settings.ini` with each set of captures, so results stay comparable.

## Phase 0: baseline and go/no-go

Phase 0 decides whether the fork is worth building, using stock DXVK 3.0 and no code changes.

**Setup**

- Configuration A: native DX9, Profile Inspector 4x MSAA, 16x AF, in-game AA off.
- Configuration B: stock DXVK 3.0, in-game AA on, `d3d9.samplerAnisotropy = 16`.
- Configuration C: B plus `d3d9.forceSampleRateShading = True`.
- NVIDIA driver 595.84 or newer, so DXVK 3.0 uses descriptor heaps.

**Measurements**

1. Capture 60 seconds in each of three fixed spots: Fleet main ring, an open-world area with foliage (Alderaan works), and one combat pull.
2. Record average fps, 1% low fps, and the frame-time graph with PresentMon or CapFrameX. `DXVK_HUD=fps,frametimes` gives a live view.
3. In configuration C, take screenshots of UI text, a reflective floor, and foliage.

**Decision**

- B’s 1% lows are worse than A’s by more than about 10%: run the stutter diagnosis after Phase 1. Stop only if the stutter is the game’s own or cannot be fixed in DXVK.
- B is as smooth or smoother: continue to Phase 1.
- C already shows sharp text and no flicker: the selective-supersampling milestone shrinks to a tuning job, and alpha-to-coverage becomes the main feature.

The last case is plausible. If SWTOR draws its UI straight to a non-multisampled back buffer after resolving the scene, sample-rate shading never touches the text under DXVK.

## Phase 1: toolchain and a stock build

Phase 1 ends when a self-built, unmodified `d3d9.dll` runs SWTOR identically to the official 3.0 release.

1. **Build environment.** Use WSL2 with Ubuntu and cross-compile with MinGW-w64. This is the path upstream’s release script uses and the best documented. Packages needed: `meson`, `ninja-build`, `glslang-tools`, `mingw-w64` (posix thread model), `git`.
2. **Source.** `git clone --recursive https://github.com/doitsujin/dxvk.git`, check out the `v3.0` tag, and create a `swtor` branch from it.
3. **Build.** Run upstream’s `package-release.sh` for a release build. SWTOR’s client is 64-bit, so only the `x64/d3d9.dll` output is needed.
4. **Install.** Copy the DLL into `swtor\retailclient\` beside `swtor.exe`. Keep the official 3.0 DLL as `d3d9.dll.official` for quick comparison.
5. **Verify.** Repeat the Phase 0 Fleet capture. Results should match configuration B within noise.
6. **Debug build.** Produce a second build with `--buildtype=debugoptimized` and set `DXVK_LOG_LEVEL=info` so `swtor_d3d9.log` is written. This build is for Phase 2 and development only.

Keep the fork in a private Git repository from the first commit. Each feature gets its own branch off `swtor` so a broken experiment never blocks a working build.

Open question: whether a native MSVC build is preferable for stepping through code in Visual Studio. Upstream supports MSVC through Meson, but the MinGW path gets more testing.

## Stutter diagnosis

Stock DXVK shows intermittent stutter and choppiness in SWTOR. The cause decides the fix, so diagnosis comes before any optimisation code. It needs only config changes and the Phase 1 debug build.

**Candidate causes**

| Cause                                               | How to recognise it                                                                                                      | Fixable in the fork?                                      |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------- |
| Pipeline and shader compilation on first use        | Spikes line up with activity on `DXVK_HUD=compiler`, and vanish on a second visit to the same area                       | Yes: pre-warming (M0)                                     |
| Frame pacing and latency settings                   | Even fps but uneven frame times; changes with `d3d9.maxFrameLatency`, V-Sync, and the frame cap                          | Yes, mostly by config                                     |
| Dynamic buffer and texture upload behaviour         | Spikes during effects-heavy combat or zone streaming, with CPU time inside DXVK’s lock and upload functions in a profile | Yes, by tuning buffer-mapping behaviour for SWTOR’s usage |
| Per-sample shading cost                             | Sustained choppiness, not isolated spikes; disappears with `d3d9.forceSampleRateShading` off                             | Yes: M2 limits it to the scene                            |
| The game’s own asset streaming and main-thread work | The same spikes appear on native DX9 in the same spot                                                                    | No                                                        |

**Procedure**

1. Start from a minimal `dxvk.conf`: only `d3d9.samplerAnisotropy = 16`. In particular, remove `d3d9.maxFrameLatency = 1` and `d3d9.forceSampleRateShading`, which can each cause choppiness on their own.
2. Run with `DXVK_HUD=fps,frametimes,compiler` and log frame times with PresentMon.
3. Walk a fixed route twice without restarting: Fleet, then an outdoor zone, then a combat pull. Spikes on the first pass only point to compilation. Spikes on both passes point elsewhere.
4. Walk the same route on native DX9. Spikes that appear there too belong to the game.
5. Re-add config lines one at a time and repeat, to find any setting that introduces choppiness.
6. For spikes that remain and are DXVK-only, record a CPU profile with the debug build (Windows Performance Recorder or Superluminal) and find which DXVK functions the time is spent in.

The result is a short table of stutter types, their share of the spikes, and their cause. M0 addresses the DXVK-side entries in order of share.

## Phase 2: mapping SWTOR’s frame

Phase 2 produces a one-page frame map that every later feature depends on. It answers how SWTOR builds a frame and how to recognise each part from D3D9 state alone.

**Tools**

- RenderDoc, which captures the Vulkan calls DXVK emits. SWTOR starts through its launcher, so enable RenderDoc’s child-process capture or attach through its global hook.
- `DXVK_SHADER_DUMP_PATH`, which writes every shader DXVK compiles to disk, named by hash. These hashes are the stable identifiers for materials.

**Captures to take**

1. Fleet, UI visible.
2. Outdoor scene with dense foliage.
3. Interior with a polished reflective floor (the surface that flickered under SGSSAA).
4. Combat with ability effects on screen.

**Questions the frame map must answer**

| Question                                                                                                  | Why it matters                                                              |
| --------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| Which render targets are multisampled, and where is the resolve?                                          | Sample-rate shading and alpha-to-coverage only act on multisampled targets. |
| Where does the UI pass start, and what state marks it (depth test off, target switch, a specific shader)? | Defines the scene/UI boundary for selective supersampling.                  |
| Which draws use alpha test (`D3DRS_ALPHATESTENABLE`), and with what reference value?                      | These are the alpha-to-coverage candidates.                                 |
| Which pixel shader hashes belong to the reflective and specular materials?                                | These go on the supersampling and LOD-bias exclusion list.                  |
| Which textures have mip chains, and are any UI textures among them?                                       | LOD bias only affects mipmapped textures.                                   |
| Are post-process passes (bloom, colour grade) full-screen draws on resolved targets?                      | They must be excluded from per-sample shading to avoid wasted cost.         |

Record the answers in the repository as `docs/swtor-frame-map.md`, with shader hashes listed per category. After each game patch, this file is what gets re-checked.

## Architecture

All changes live in DXVK’s D3D9 front end. The Vulkan backend in `src/dxvk` stays untouched, which is what keeps rebases cheap.

**Where the code goes**

| Area                | Upstream location                                  | Change                                                                                                                                             |
| ------------------- | -------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| Options             | `src/d3d9/d3d9_options.h` and `.cpp`               | New config keys, read once at device creation.                                                                                                     |
| Game profile        | `src/util/config/config.cpp`                       | A `swtor.exe` entry that turns the new keys on by default.                                                                                         |
| Draw classification | New files `src/d3d9/d3d9_draw_filter.h` and `.cpp` | One function that labels the current draw as scene, UI, post-process, or excluded, from bound render target, render states, and pixel shader hash. |
| State hooks         | `src/d3d9/d3d9_device.cpp`                         | Small call sites where multisample state and sampler state are prepared, each consulting the classifier.                                           |

File names and function boundaries should be confirmed against the 3.0 tree, since they follow the 2.x layout and 3.0 may have moved things.

**Design rules**

- Every feature is off unless its config key is set. With no keys set, the fork behaves exactly like upstream.
- The classifier is the only place that knows about shader hashes. Hash lists are loaded from `dxvk.conf`, not compiled in, so a game patch needs a config edit and no rebuild.
- Classification runs when relevant state changes (render target, shader, alpha-test state), and the result is cached. It must not add per-draw hashing or allocation, because SWTOR issues thousands of draws per frame on one thread.
- Hook sites are single lines calling into the new files. Upstream files gain as few lines as possible.

**Proposed config keys**

```
d3d9.forceAlphaToCoverage = True
d3d9.sampleRateShadingMode = scene        # off | all | scene
d3d9.sampleRateShadingExclude = <hash>,<hash>
d3d9.sceneLodBias = -0.75
d3d9.lodBiasExclude = <hash>,<hash>
```

## Phase 3: feature milestones

Features ship in order of benefit per unit of effort. Each milestone ends with a tagged build that is playable on its own.

### M0: stutter fixes

M0 comes before the image-quality features, since they are not worth having on a choppy base. Its content depends on the diagnosis. The likely items:

- **Pipeline pre-warming.** D3D9 games create render-state combinations lazily, so DXVK meets some pipelines only when they first appear on screen. The fork records the shader and state combinations SWTOR uses to a file, then compiles them on worker threads at startup and during loading screens. Upstream retired its similar state cache once graphics pipeline libraries arrived, so this is new code, kept in its own file.
- **Compiler thread tuning.** Set `dxvk.numCompilerThreads` in the SWTOR profile so background compilation does not compete with the game’s main thread on the 8-core 9800X3D.
- **Frame pacing defaults.** Put the latency, present-interval, and frame-cap values that tested smoothest into the SWTOR profile.
- **Buffer-mapping tuning.** If the profile shows time in dynamic buffer locks or uploads, adjust how the fork handles SWTOR’s lock patterns. Upstream 2.x exposed related options such as `d3d9.cachedDynamicBuffers` and `d3d9.allowDirectBufferMapping`; check which survive in 3.0’s `dxvk.conf` and test those before writing code.
- Done when: on the second pass of the diagnosis route, DXVK shows no frame-time spikes that native DX9 lacks, and first-pass spikes are cut by at least half.

Stutter that also occurs on native DX9 is outside M0. It comes from the game’s asset streaming and main thread.

### M1: forced alpha-to-coverage

Alpha-tested draws on multisampled targets get alpha-to-coverage, so foliage and fence edges use the MSAA samples already being paid for.

- DXVK already implements alpha-to-coverage for the vendor-specific D3D9 switches some games use. M1 reuses that path and forces it on when alpha test is enabled and the target is multisampled.
- Alpha-tested textures thin out at distance under alpha-to-coverage. If foliage looks sparse, adjust the alpha value in the generated shader so coverage is centred on the game’s alpha reference.
- Done when: foliage edges at in-game AA High look comparable to 4x transparency supersampling, at a frame-rate cost under 5%.

### M2: scene-only sample-rate shading

Stock `d3d9.forceSampleRateShading` applies to every multisampled draw. M2 adds the `scene` mode, driven by the classifier.

- Per-sample shading applies to scene draws only. UI, post-process, and hash-excluded draws stay per-pixel.
- Start the exclusion list with the reflective-floor shaders from the frame map, then add any material that flickers in testing.
- Each distinct sample-shading setting may create extra pipeline variants. Watch `DXVK_HUD=compiler` for new stutter after enabling it.
- Done when: text is pixel-identical to supersampling off, the Phase 2 reflective floor does not flicker, and 1% lows stay above 100 fps in the Fleet spot.

### M3: scene-only LOD bias

Stock `d3d9.samplerLodBias` applies to every sampler. M3 applies a negative bias to scene draws only, minus the exclusion list.

- Lower priority than M1 and M2. UI textures usually have no mip chain, so the stock global option may already be good enough. Test that first.
- Tune between -0.5 and -1.0 with M2 active, since supersampled shading is what suppresses the shimmer a negative bias adds.
- Done when: ground and wall textures are visibly sharper at mid distance with no shimmer while moving.

### M4: profile and polish

- Add the `swtor.exe` profile so the fork needs no `dxvk.conf` for default behaviour.
- Write a short README covering install, config keys, and how to update the hash lists.
- Check OBS game capture, alt-tab, resolution changes, and loading-screen transitions.

### Optional later work

- A frame-rate cap preset for streaming sessions.
- Higher MSAA sample count on the scene targets than the in-game setting offers.
- Offering M1 upstream as a general option, if it proves robust.

## Testing and validation

Every milestone build runs the same checks before it replaces the previous build.

**Performance**

- Repeat the three Phase 0 captures. Compare average fps, 1% lows, and the frame-time graph against the stock DXVK 3.0 numbers.
- A milestone fails if 1% lows drop more than 10% with its feature switched off. That would mean the classifier itself is costing CPU time.
- Run one 20-minute session with OBS recording at the usual 1440p canvas and confirm no dropped frames in the OBS stats.

**Image quality**

- Keep a fixed set of screenshot positions: UI text, foliage, a fence or grate, a reflective floor, distant terrain. Capture each at the same time of day on the same character.
- Compare against two references: native DX9 with 4x MSAA, and native DX9 with 4x SGSSAA.
- Record a short clip while strafing past foliage and the reflective floor. Shimmer and flicker do not show in still images.

**Correctness**

- Play one flashpoint, one warzone or Fleet crowd, one cutscene conversation, and one space mission. These exercise different render paths.
- Check newer zones such as Ruhnuk, which use later engine features than the launch planets.
- Any visual regression that also appears with all fork options off is an upstream or build problem, and is checked against the official 3.0 DLL before debugging further.

## Maintenance

**Upstream DXVK releases.** Rebase the `swtor` branch onto each new release tag. With changes confined to two new files and a few hook lines, conflicts should be limited to the hook sites. Rerun the Phase 0 Fleet capture after every rebase.

**SWTOR patches.** A game update can change shader hashes or pass order. After each patch, launch with `DXVK_SHADER_DUMP_PATH` set, diff the dumped hashes against the frame map, and update the exclusion lists in `dxvk.conf`. If the UI boundary moved, take a new RenderDoc capture.

**Fail-safe behaviour.** An unknown shader hash is treated as a normal scene draw. A patch that changes hashes therefore brings back flicker on a few materials at worst. It cannot break rendering.

**End of life.** Broadsword is moving the game to DirectX 12, and the DX12 client does not pass through DXVK. The fork is useful for as long as the DX9 client is offered and remains the better-looking option. When the DX12 client gains anti-aliasing and reaches feature parity, retire the fork.

## Risks

| Risk                                                             | Likelihood      | Mitigation                                                                                                                                                                                 |
| ---------------------------------------------------------------- | --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Stock DXVK is not smoother than native DX9 for SWTOR             | Medium          | Phase 0 gate. No code is written until this is measured.                                                                                                                                   |
| The DX12 client replaces DX9 before the fork pays off            | Medium          | Keep scope to M1 and M2 first. Both are small. Stop at any milestone without loss.                                                                                                         |
| The UI cannot be cleanly separated from the scene by D3D9 state  | Low to medium   | Fall back to shader-hash allow-listing for scene materials instead of boundary detection.                                                                                                  |
| Alpha-to-coverage makes distant foliage look thin                | Medium          | Coverage re-centring in M1. If still poor, limit it by draw distance or disable per shader hash.                                                                                           |
| Per-draw classification adds CPU cost on the game’s main thread  | Medium          | Cache on state change only. Performance check with features off in every milestone.                                                                                                        |
| Extra pipeline variants cause compile stutter                    | Low             | Watch the compiler HUD. Graphics pipeline libraries absorb most of this.                                                                                                                   |
| A custom graphics DLL conflicts with the game’s terms of service | Low, unverified | DXVK and ReShade are widely used with SWTOR without reported action, but Broadsword has published no statement. The fork changes rendering only and reads no game memory. Use at own risk. |
| RenderDoc cannot attach through the launcher                     | Low             | Launch `swtor.exe` directly with the launcher’s arguments, or use DXVK’s own shader dump and logging for most of the frame map.                                                            |

## Timeline and next steps

Estimates assume hobby pace, a few hours per session. They are rough and depend on what the frame map shows.

1. **Phase 0, baseline:** one evening. Gate: DXVK 1% lows within 10% of DX9 or better.
2. **Phase 1, stock build:** one evening, mostly WSL2 setup. Stutter diagnosis adds one to two evenings, and M0 adds one to three weekends depending on the cause.
3. **Phase 2, frame map:** one to two weekends. Gate: all six frame-map questions answered.
4. **M1, alpha-to-coverage:** one weekend.
5. **M2, scene-only supersampling:** two to three weekends, the largest item.
6. **M3, scene-only LOD bias:** one weekend, or skipped if the stock option suffices.
7. **M4, profile and polish:** one weekend.

**Next steps**

- [ ] Confirm the NVIDIA driver is 595.84 or newer.
- [ ] Run the three Phase 0 captures in configurations A, B, and C.
- [ ] Take the configuration C screenshots of text, reflective floor, and foliage.
- [ ] Make the go/no-go call from those numbers.
- [ ] If go: install WSL2 and build stock DXVK 3.0.
