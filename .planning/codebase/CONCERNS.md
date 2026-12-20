# Codebase Concerns

**Analysis Date:** 2026-12-20

Scope: the DXVK 3.2.1 tree in this fork (`src/`, `include/`, `meson.build`, `.github/workflows/`). The fork's SWTOR-specific D3D9 work described in the untracked `FORK-PLAN.md` is not in the tree yet. No `swtor`/`swtor.exe` profile exists in `src/util/config/config.cpp`, so nothing below describes that planned code.

## Tech Debt

**Per-title hacks in one global profile table:**
- Issue: Game-specific behaviour is hard-coded as regex-keyed option overrides. The table holds roughly 264 entries and the most recent one was added for Halo 2 in commit `104cf5c7`. Entries are grouped by comment blocks rather than by any structure, and there is no test that checks overlapping patterns.
- Files: `src/util/config/config.cpp` (profile list starts at line 22; Halo 2 entry near line 612; Perilous Warp entry near line 1113)
- Impact: A profile that applies `d3d9.ignoreDefaultBufferLockRange` changes lock semantics for every buffer in that process, not just the buggy one. The Halo 2 entry was added to fix one shared index buffer but affects all `D3DPOOL_DEFAULT` locks in `halo2.exe`.
- Fix approach: Keep new entries in the same format, each with a comment naming the game and the observed symptom. Before adding one, check whether a narrower fix exists (e.g. a per-resource workaround). Consider a fork-only file for SWTOR profile entries so upstream rebases do not conflict with the shared table.

**Global ignore-lock-range switch is coarse:**
- Issue: `respectUserBounds` is false for any lock when `ignoreDefaultBufferLockRange` is set. The bounds check is also restricted to managed pools, with an open TODO asking whether dynamic buffers should be checked too.
- Files: `src/d3d9/d3d9_device.cpp` (lines 5517-5523), `src/d3d9/d3d9_options.cpp` (line 72)
- Impact: With the option on, out-of-range lock requests are no longer clamped anywhere, which can hide real application bugs and makes memory-corruption symptoms harder to trace.
- Fix approach: Narrow the bypass to the specific shared-buffer case, or log when a lock would have been clamped.

**Blackwell descriptor-heap disable is temporary:**
- Issue: Descriptor heaps are force-disabled on NVIDIA when `KHR_compute_shader_derivatives` reports mesh/task derivatives, which is used as a Blackwell detector. The comment says "TODO Re-enable on Blackwell once fixed drivers are available." Commit `6e41ebf3` disabled this temporarily.
- Files: `src/dxvk/dxvk_device_info.cpp` (lines 365-377 for the extension-based detection hacks, lines 517-523 for the TODO)
- Impact: Blackwell users run the legacy descriptor path. The detection is an inference from an unrelated extension, so it may misidentify future hardware.
- Fix approach: Re-test when a fixed driver ships, and remove the heuristic in favour of a driver-version gate.

**Spec-illegal descriptor bind workaround in compute dispatch:**
- Issue: When descriptor heaps are on, the compute launch path calls the legacy `cmdBindDescriptorSets` with an empty bind info and then invalidates heap binding. The comment says there is "no spec-legal way to bind" the driver-managed heap here.
- Files: `src/dxvk/dxvk_context.cpp` (lines 3155-3161)
- Impact: Depends on driver behaviour outside the Vulkan spec. A driver update could break it silently.
- Fix approach: Track the Vulkan descriptor-heap spec revisions and remove this once a legal bind exists. Add it to the driver-regression checklist for each NVIDIA, RADV, and NVK release.

**Hard-coded Steam Deck descriptor format:**
- Issue: On 32-bit hosts, the descriptor copy worker assumes the RDNA2 raw-buffer descriptor format when it sees the Steam Deck's device IDs (`0x163f`, `0x1435`) and 16-byte UBO/SSBO sizes.
- Files: `src/dxvk/dxvk_descriptor_worker.cpp` (lines 42-60)
- Impact: The check is an optimisation that depends on exact device IDs and descriptor sizes. A layer or driver that reports the same sizes on other hardware would get the wrong format.
- Fix approach: Gate on a capability query rather than device IDs where one exists.

**Gamescope and NVIDIA fence workarounds keyed on environment and driver:**
- Issue: `ENABLE_GAMESCOPE_WSI=1` is read from the environment to toggle a present-fence workaround, and the NVIDIA present-fence bug is assumed for every NVIDIA proprietary driver with a TODO for stable SteamOS.
- Files: `src/dxvk/dxvk_presenter.cpp` (lines 51-56)
- Impact: The workaround stays on for all NVIDIA users after the bugs are fixed. The environment variable is a stringly-typed side channel that does not appear in `dxvk.conf`.
- Fix approach: Document the variable next to the config options, and add a driver-version gate for the NVIDIA case.

**Mesh-shader extension used as an architecture probe:**
- Issue: Pre-Turing NVIDIA detection relies on `VK_EXT_mesh_shader` being absent, and AMD pre-RDNA3 detection relies on `VK_AMD_shader_fragment_mask`. Both are marked `HACK`.
- Files: `src/dxvk/dxvk_device_info.cpp` (lines 365-372)
- Impact: The inference breaks if the extension list changes for reasons unrelated to hardware generation.
- Fix approach: Query the device generation directly where the vendor exposes it, or make the inference a documented fallback.

**Debug-only D3D9 hazard heuristic:**
- Issue: The render-target/texture hazard path skips any RT that is not mip 0, marked as a `HACK` for screen-space blur passes. This is a per-draw heuristic with no test coverage.
- Files: `src/d3d9/d3d9_device.cpp` (lines 6303-6316)
- Impact: A game that samples mip 0 of a texture and writes to mip 1 of the same texture in a different pattern could get a missing barrier, and the bug would not be visible in the logs.
- Fix approach: Record the cases this skips and add a debug counter so regressions are visible in the HUD.

**Unimplemented D3D8 states are silently ignored:**
- Issue: Several render states have `TODO: Implement` comments and do nothing: `D3DRS_LINEPATTERN`, `D3DRS_ANTIALIASEDLINEENABLE`, `D3DRS_PATCHSEGMENTS`. The vertex-declaration token encoder notes that the usage MSB is missing, and tessellator and stream tokens are incomplete.
- Files: `src/d3d8/d3d8_device.cpp` (lines 1311, 1327, 1348), `src/d3d8/d3d8_util.h` (line 71), `src/d3d8/d3d8_shader.cpp` (lines 107, 178, 222, 233)
- Impact: Titles using these states render with the wrong line style, anti-aliasing, or tessellation without any error.
- Fix approach: Emit a one-time warning per unsupported state, and implement `vkCmdSetLineRasterizationModeEXT` where the extension is available.

**D3D11 known-incorrect paths:**
- Issue: `d3d11_query.cpp` maps a query in a way its own comment calls "technically incorrect". `d3d11_view_uav.cpp` has a FIXME about mapping. `d3d11_fence.cpp` has a TODO for fence rewinds, where the stored value may be higher than expected. `d3d11_swapchain.cpp` does not honour `WS_EX_LAYOUTRTL`. `d3d11_resource.cpp` has no flags for swap chain back buffers.
- Files: `src/d3d11/d3d11_query.cpp` (line 53), `src/d3d11/d3d11_view_uav.cpp` (line 103), `src/d3d11/d3d11_fence.cpp` (line 133), `src/d3d11/d3d11_swapchain.cpp` (line 792), `src/d3d11/d3d11_resource.cpp` (line 271)
- Impact: Occasional query or fence misbehaviour under specific access patterns, and mirrored UI in right-to-left window layouts.
- Fix approach: Address each FIXME with a reproducer first. The query mapping item is the highest risk because it can hand out stale data.

**Wrong format reported for display modes:**
- Issue: The DXGI monitor mode sets `DXGI_FORMAT_R8G8B8A8_UNORM_SRGB` with a `FIXME` comment, which does not match the real scanout format.
- Files: `src/dxgi/dxgi_monitor.h` (line 78)
- Impact: Applications that select a mode by format may pick the wrong one.
- Fix approach: Derive the format from the adapter's mode list.

**Windows-only shims and unfinished cross-platform paths:**
- Issue: The WSI backends for GLFW, SDL2, and SDL3 load their shared libraries with a hard-coded name and a `FIXME: Get soname as string from meson` note. The Wayland and XCB platforms are stubbed with `TODO dummy`. Window-monitor lookups in GLFW and SDL2 are unimplemented.
- Files: `src/wsi/glfw/wsi_platform_glfw.cpp` (line 11), `src/wsi/sdl2/wsi_platform_sdl2.cpp` (line 13), `src/wsi/sdl3/wsi_platform_sdl3.cpp` (line 13), `src/wsi/wayland/wsi_platform_wayland.cpp` (line 22), `src/wsi/xcb/wsi_platform_xcb.cpp` (line 26), `src/wsi/glfw/wsi_monitor_glfw.cpp` (line 158), `src/wsi/glfw/wsi_window_glfw.cpp` (lines 80, 101, 129)
- Impact: Native (non-Windows) builds have partial WSI behaviour. Library names must match the distribution's soname by hand.
- Fix approach: Pass the soname in from meson as a compile definition, and implement the monitor and format lookups.

## Memory Safety and Undefined Behavior

**Trusting application-supplied pointers in D3D9 "imported" resources:**
- Risk: An application-provided pointer is dereferenced and then used as the backing store for a texture or surface. The size comes from the descriptor the application passed in, and no bounds are checked against the memory it actually owns.
- Files: `src/d3d9/d3d9_device.cpp` (texture path lines 662-667, surface path lines 4434-4439), `src/d3d9/d3d9_common_texture.cpp` (lines 327-328, 374-378, 866-873)
- Cause: `pSharedHandle` is reinterpreted as `void**` and dereferenced to get the imported pointer. The texture path only checks `Levels == 1`, and the surface path has no equivalent check. The `memcpy` in `CopyBufferToImportedPointer` writes `GetSubresourceSize(0)` bytes back to that pointer, and `GetData` returns the raw pointer even when the GPU buffer holds newer data.
- Fix approach: Validate that the pointer is non-null and readable for the computed size (or wrap the access in a guarded copy), enforce the one-mip rule on the surface path too, and document the sync points where the mirror is refreshed. Add a test that imports a pointer of the wrong size and checks that the call fails cleanly.

**Fragile pipeline handle snapshot:**
- Risk: `DxvkGraphicsPipelineInstance::getHandle` loads `fastHandle` and `baseHandle` separately while a compiler thread may publish between loads. Commit `1970773e` fixed one case where a null snapshot was returned.
- Files: `src/dxvk/dxvk_graphics.h` (lines 398-416)
- Cause: Two independent atomics are read in sequence and the result depends on the first load.
- Fix approach: Read each handle once into a local and branch only on the local. Keep this pattern for any new atomic handle, and add a stress test with the compiler thread running.

**Raw allocation in helper types:**
- Risk: Memory-file regions and COM private data are allocated with `std::malloc` and freed manually, outside RAII ownership in the rest of the code.
- Files: `src/util/util_unmap.h` (lines 317-330), `src/util/com/com_private_data.cpp` (line 17)
- Cause: The wrappers rely on move semantics to avoid double-free, and there are no sanitizer runs in CI to catch regressions.
- Fix approach: Use `std::unique_ptr` with a `free` deleter, and run the build under AddressSanitizer locally when changing these files.

**Unsafe and fixed-buffer C APIs:**
- Risk: `sprintf` writes into a fixed `char name[256]`. `getEnvVar` uses a `MAX_PATH` buffer on Windows and returns an empty string for any longer value, which is silent truncation.
- Files: `src/dxvk/dxvk_openvr.cpp` (line 191), `src/util/util_env.cpp` (lines 20-31)
- Cause: Legacy C APIs. The bounds are currently safe because the inputs are short, but the code has no guard if the format changes.
- Fix approach: Use `snprintf` with `sizeof(name)`. For the env var, query the required length first and allocate that size. Log when a value is dropped.

**Large raw-pointer and reinterpret-cast surface:**
- Risk: `reinterpret_cast` appears about 346 times and `const_cast` about 18 times under `src/`, mostly around COM interface casts and D3D9 binary structures.
- Files: `src/d3d9/d3d9_device.cpp`, `src/d3d11/d3d11_device.cpp`, `src/d3d8/d3d8_device.cpp`, `src/util/com/`
- Cause: Interop with COM and with DirectX binary layouts, where the cast is a deliberate ABI boundary.
- Fix approach: Keep new casts at the same boundaries, and add a comment at each one that does not use the standard COM cast helpers.

## Security Considerations

**Unqualified DLL loading:**
- Risk: The Vulkan loader, the WSI backends, and the D3D9/D3D11 helpers call `LoadLibraryA` with bare names (`vulkan-1.dll`, `libglfw`, `libSDL2`, `d3d9.dll`, `d3dx9.dll`). The Intel path in `d3d11_device.cpp` already uses a full System32 path. On Windows, the default search order includes the application directory, so a planted DLL beside the game executable would be loaded.
- Files: `src/vulkan/vulkan_loader.cpp` (line 27), `src/d3d11/d3d11_annotation.cpp` (line 17), `src/d3d9/d3d9_util.cpp` (lines 21-24), `src/util/util_win32_compat.h` (line 10)
- Current mitigation: None in the code. DXVK is itself a `d3d9.dll` proxy that usually sits in the game directory, so the threat model already assumes a trusted game folder.
- Recommendations: Load system DLLs by full `System32` path with `LOAD_LIBRARY_SEARCH_SYSTEM32`, and load the Vulkan loader the same way. Apply the same full-path approach to the WSI and D3D9 helpers. The Intel path in `src/d3d11/d3d11_device.cpp` (around line 3755) is already built from `GetSystemDirectoryA`.

**Config discovery from the working directory:**
- Risk: If `DXVK_CONFIG_FILE` is unset, the process reads `dxvk.conf` from its current working directory, and `DXVK_CONFIG` is parsed as inline config. Both are environment-controlled.
- Files: `src/util/config/config.cpp` (lines 1753-1758)
- Current mitigation: Loading is read-only and the parser is line-based.
- Recommendations: Document that the working directory is trusted, and consider resolving the config path relative to the DLL's directory instead.

**Unpinned build-time downloads in CI:**
- Risk: The Windows CI job downloads `glslangValidator.exe` from a moving `main` branch and the D3D8 headers from a moving `master` branch of a third-party repository, with no checksum verification.
- Files: `.github/workflows/test-build-windows.yml` (line 20 for glslangValidator, lines 39-41 for D3D8 headers)
- Current mitigation: None.
- Recommendations: Pin both downloads to a commit SHA, verify a SHA-256 hash after download, or vendor the files.

**Environment-dependent workarounds:**
- Risk: `ENABLE_GAMESCOPE_WSI` changes present-fence behaviour, and `DXVK_HUD`/`DXVK_LOG_LEVEL` change logging. These are reasonable for a developer, but they are not listed with the other settings.
- Files: `src/dxvk/dxvk_presenter.cpp` (line 51), `src/util/util_env.cpp`
- Current mitigation: Values are only read.
- Recommendations: Include every environment variable the binary reads in `dxvk.conf` or README documentation.

## Performance Bottlenecks

**Memory budget query serialised by a mutex:**
- Problem: `getMemoryHeapInfo` now takes `m_memBudgetLock` around the cache check and, when the cache is stale, around `vkGetPhysicalDeviceMemoryProperties2`. Commit `011cf712` introduced this to reduce driver round trips for games that query budgets thousands of times a second from several threads.
- Files: `src/dxvk/dxvk_adapter.cpp` (`getMemoryHeapInfo`, around lines 103-145), `src/dxvk/dxvk_adapter.h` (declaration around line 185)
- Cause: The cache hides the driver call but serialises all callers through one lock, and the function lost its `const` qualifier to write the cache.
- Improvement path: Check the time under a shared lock or with an atomic timestamp, and only take the exclusive lock to refresh. Measure contention with a multi-threaded budget query benchmark before and after.

**Residency updates on every buffer and image rebind:**
- Problem: Residency status is recomputed on every buffer and image storage change in `DxvkBuffer` and `DxvkImage`, with branches on allocation flags.
- Files: `src/dxvk/dxvk_buffer.cpp` (around lines 87-96), `src/dxvk/dxvk_image.cpp` (around lines 416-428)
- Cause: Commits `4d3dc578` and `a05ef14d` changed the residency model to add a `ResidentSuboptimal` state. The per-call cost is small, but it runs on hot paths.
- Improvement path: Measure with the HUD residency counters before adding more state. Keep the update out of per-draw code.

**Very large translation units:**
- Problem: `src/dxvk/dxvk_context.cpp` (about 10,977 lines), `src/d3d9/d3d9_device.cpp` (about 9,357 lines), and `src/d3d11/d3d11_context.cpp` (about 6,094 lines) are the largest files in `src/`. Build times and review cost grow with each addition.
- Files: as above
- Cause: Command-recording and state-tracking logic accumulated in single classes.
- Improvement path: Split by state group (e.g. texture tracking, render-target hazards, draw submission) into separate translation units, without changing the public class.

## Fragile Areas

**Residency and allocation fallback states:**
- Files: `src/dxvk/dxvk_memory.cpp` (about 3,011 lines), `src/dxvk/dxvk_memory.h`, `src/dxvk/dxvk_sparse.h`, `src/dxvk/dxvk_buffer.cpp`, `src/dxvk/dxvk_image.cpp`
- Why fragile: The last ten commits on this branch touched allocation modes (`0c666c9d`), fallback flags (`9c0e276a`), dedicated-allocation eviction (`06ecdaa2`, `bf7cb2e6`), budget enforcement (`3c7f396e`), and residency states (`a05ef14d`, `4d3dc578`). Shared images are now skipped entirely by the residency update in `dxvk_image.cpp` (`!m_shared`), so their residency is never refreshed after creation.
- Safe modification: Change one state at a time, and check the HUD allocation display against the `DXVK_HUD` output for a memory-pressure test.
- Test coverage: No automated tests. The repository has no `tests/` or `test/` directory.

**Silent implicit conversions in templates:**
- Files: `src/dxvk/dxvk_hash.h` (lines 8-14)
- Why fragile: `DxvkEq::operator()` returned `size_t` for a boolean predicate and compiled without complaint. Commit `167f9de1` fixed it and noted that "implicit casting rules" hid the bug. `meson.build` enables `warning_level=2` without `werror`, so this class of error does not fail the build.
- Safe modification: Make the return types explicit in functors and enable `-Werror` for CI builds, or at least add a CI job that builds with `-Werror`.
- Test coverage: Not covered.

**Imported-pointer mirror:**
- Files: `src/d3d9/d3d9_common_texture.cpp`, `src/d3d9/d3d9_device.cpp`, `src/d3d9/d3d9_swapchain.cpp` (lines 472-476), `src/d3d9/d3d9_device.cpp` (lines 1225-1230)
- Why fragile: The mirror is copied back to application memory at specific sync points (commit `6497e09c`). Any new code path that reads from the GPU buffer, or reads the imported pointer directly, can see stale data.
- Safe modification: Route all reads through `GetData` and all write-backs through `CopyBufferToImportedPointer`.
- Test coverage: None.

**Bind-state hazard tracking:**
- Files: `src/d3d9/d3d9_device.cpp` (texture slot tracking, around lines 6280-6340)
- Why fragile: Hazard masks are updated by bitwise operations across render-target and sampler slots, and the logic depends on the shader's sampler mask and on color-write state.
- Safe modification: Keep the mask updates in one function, and add a comment for each early `continue` that explains which hazard it avoids.
- Test coverage: None.

**Shader validator logging:**
- Files: `src/d3d9/d3d9_shader_validator.cpp` (line 168)
- Why fragile: Validation errors are logged at warning level with a TODO to move them to debug once the validator is trusted. Real shader problems therefore appear in normal logs.
- Safe modification: Keep the message ID and callback fields stable, since the callback is part of the public validator API.

## Build and Toolchain Concerns

**Warnings are not errors:**
- Issue: `meson.build` sets `warning_level=2` but not `werror`, so new warnings do not fail the build.
- Files: `meson.build` (line 1 default options)
- Improvement path: Add `werror=true` for the CI configuration (`.github/workflows/test-build-windows.yml`), and keep it off for local development.

**No sanitizer or test build:**
- Issue: The only CI workflow builds Windows MSVC x86 and x64 and nothing else. There is no ASan, UBSan, or TSan configuration and no test target.
- Files: `.github/workflows/test-build-windows.yml`, `.github/workflows/artifacts.yml`, `meson.build`
- Improvement path: Add a Linux job that builds the Vulkan backend under `b_sanitize=address,undefined`, and a `meson test` target for the existing unit-level code (SHA-1, config parser, util containers).

**Submodules tracked on moving branches:**
- Issue: `subprojects/libdisplay-info` tracks branch `dxvk`, and `subprojects/dxbc-spirv` has no branch pin. The fork relies on frequent `[meta] Update dxbc-spirv` commits (`a4b399c1`, `b9fa626e`, `2af99a7f`) to pick up shader compiler changes.
- Files: `.gitmodules`, `subprojects/dxbc-spirv`, `subprojects/libdisplay-info`
- Improvement path: Record the submodule SHA in the fork's release notes for each build, and run a clean build from a fresh checkout before tagging.

**Release script hardcodes tooling expectations:**
- Issue: `package-release.sh` and `package-native.sh` assume a POSIX shell with MinGW cross-compilers installed in the default locations.
- Files: `package-release.sh`, `package-native.sh`, `build-win32.txt`, `build-win64.txt`, `build-arm64x.txt`
- Improvement path: Make the cross-file paths configurable through environment variables and document them in `README.md`.

## Dependencies at Risk

**Vendored and forked Khronos and DirectX headers:**
- Risk: `include/vulkan`, `include/spirv`, and `include/native/directx` are submodules that point to forks or unpinned upstream URLs (`mingw-directx-headers` is a personal fork).
- Impact: A header change can alter struct layouts or enum values that the D3D9 and D3D11 interfaces depend on.
- Migration plan: Pin the submodule SHAs and check the DirectX structures against the Microsoft SDK headers used in CI.

**Downloaded D3D8 SDK headers:**
- Risk: The D3D8 headers come from a third-party collection of DirectX SDK files, downloaded at build time (see the CI note above).
- Impact: The D3D8 build breaks silently if the upstream file changes, and the headers are not license-checked in this repository.
- Migration plan: Vendor the three headers with their license text, or obtain them from a documented source.

## Test Coverage Gaps

**No automated tests in the repository:**
- What's not tested: Everything under `src/`, including D3D9 state tracking, the hazard logic in `d3d9_device.cpp`, the residency and allocation model in `dxvk_memory.cpp`, and the config parser in `src/util/config/config.cpp`.
- Files: no `tests/` or `test/` directory exists at the repository root.
- Risk: Changes such as `1970773e` (pipeline handle race), `167f9de1` (return-type bug), and `104cf5c7` (lock-range profile) were found by running games. Any of these could regress without notice.
- Priority: High for the config parser (it drives every game profile) and the pipeline handle logic. Medium for residency and allocation.

**Imported-pointer paths:**
- What's not tested: Texture and surface creation with `pSharedHandle` pointing to system memory, including wrong-size and null-pointer cases.
- Files: `src/d3d9/d3d9_device.cpp` (lines 655-690, 4430-4460), `src/d3d9/d3d9_common_texture.cpp`
- Risk: Crashes or stale data in applications that use the Direct3D 9 Vista shared-handle initialisation path.
- Priority: High, because the code reads application memory without validation.

**Memory budget cache:**
- What's not tested: The 10 ms cache in `getMemoryHeapInfo` under concurrent calls, and its behaviour when `VK_EXT_memory_budget` is missing.
- Files: `src/dxvk/dxvk_adapter.cpp`
- Risk: Stale budget values or a lock held across a driver call.
- Priority: Medium.

---

_Concerns audit: 2026-12-20_
