<!-- FOUNDRY:project-start source:PROJECT.md -->
## Project

**SWTOR DXVK Fork**

A personal fork of DXVK that adds three image-quality features to the Direct3D 9 path for Star Wars: The Old Republic: alpha-to-coverage on foliage, supersampling limited to the 3D scene, and a texture LOD bias limited to world textures. Together they aim to match the look of driver-forced SGSSAA without the blurry text, the flicker on reflective surfaces, or the frame-rate cost, and the fork also targets the intermittent stutter seen under stock DXVK. The features are built as general DXVK options switched on by a SWTOR profile, not as hard-coded game hacks.

It is for one user (the author) on one machine: 3440x1440 at 180 Hz, NVIDIA GPU, 8-core 9800X3D.

**Core Value:** The combined result must beat the current setup (native DX9 with 4x MSAA forced through NVIDIA Profile Inspector, about 140 fps at 3440x1440) overall: better-looking 3D scene, untouched UI text, and frame times no worse. No single feature justifies the fork on its own.

### Constraints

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
<!-- FOUNDRY:project-end -->

<!-- FOUNDRY:stack-start source:codebase/STACK.md -->
## Technology Stack

## Languages
- C++17 - All translation layers and runtime code: `src/dxvk/`, `src/d3d8/`, `src/d3d9/`, `src/d3d10/`, `src/d3d11/`, `src/dxgi/`, `src/vulkan/`, `src/spirv/`, `src/util/`, `src/wsi/`. Set in `meson.build` via `default_options : [ 'cpp_std=c++17' ]`.
- C - Small shims and `extern "C"` entry points, e.g. `src/d3d9/d3d9.def` / `src/d3d9/d3d9.sym` exports.
- GLSL (Vulkan 1.3 target) - Shader sources compiled at build time into C headers: `src/dxvk/shaders/*.vert|*.frag|*.comp`, `src/dxvk/hud/shaders/*`, `src/d3d9/shaders/*` (38 shader files total).
- Build glue: Meson (`meson.build`, `src/**/meson.build`), shell (`package-release.sh`, `package-native.sh`), PowerShell/YAML (`.github/workflows/`).
## Runtime
- Windows: DLL loaded as a native `d3d8.dll` / `d3d9.dll` / `d3d10core.dll` / `d3d11.dll` / `dxgi.dll` replacement (`src/*/` modules with `*.def` exports).
- Linux/Unix under Wine 10.0+ (required per `README.md`), using Wine's `winevulkan.dll` when present.
- Linux native ("DXVK Native"): `.so` libraries built by `package-native.sh`, with `-Dnative_*` WSI backends.
- Vulkan 1.3 minimum: `src/dxvk/dxvk_instance.h` sets `DxvkVulkanApiVersion = VK_API_VERSION_1_3`.
- Vulkan header search order: `include/vulkan/include` submodule, else system `vulkan/vulkan.h` (`meson.build`).
- Engine version reported to Vulkan: `VK_MAKE_API_VERSION(0, 3, 2, 1)` in `src/dxvk/dxvk_instance.cpp`.
- None for C/C++ dependencies. Dependencies are git submodules (see below) or system packages.
- Lockfile: Not applicable.
## Toolchain
- MinGW-w64 GCC (`x86_64-w64-mingw32-g++`, `i686-w64-mingw32-g++`) - Windows cross builds, defined in `build-win64.txt` and `build-win32.txt`. README asks for mingw-w64 10.0 or newer, with thread support.
- LLVM-mingw (Clang, `arm64ec-w64-mingw32-*`) - ARM64X builds, defined in `build-arm64x.txt`. Used by CI in `.github/workflows/artifacts.yml` (release tag `20260908`).
- MSVC (VS2022, `--backend vs2022`) - Native Windows builds in `.github/workflows/test-build-windows.yml`. `meson.build` branches on `dxvk_is_msvc`.
- Native Linux GCC/Clang (`CC`/`CXX`, default `gcc`/`g++`) - `package-native.sh`, built inside the Steam Runtime Sniper SDK container.
- C++17 (`cpp_std=c++17`), no `gnu++` extension override in `meson.build`.
- C: default compiler standard.
- Warnings: `warning_level=2`, `-Wimplicit-fallthrough`, with selective `-Wno-*` suppressions for GCC and Clang (`-Wno-unused-parameter`, `-Wno-cast-function-type` for `GetProcAddress`, etc.). Applied only if supported (`cpp.get_supported_arguments`).
- SIMD: `-msse -msse2 -msse3 -mfpmath=sse`.
- Windows: `-DNOMINMAX -D_WIN32_WINNT=0xa00 -DDXVK_WSI_WIN32`. Static linking for MinGW: `-static -static-libgcc -static-libstdc++`. PE file alignment `4096`.
- 32-bit MinGW: `-mpreferred-stack-boundary=2`, `-Wl,--enable-stdcall-fixup`, `-Wl,--kill-at`.
- MSVC: `/Z7` debug info, `/FILEALIGN:4096`, `/DEBUG:FULL`.
- Linux: `-static-libgcc -static-libstdc++`, optional `-Wl,--build-id`.
- Sanitizers: Not configured.
- Runtime CRT: `b_vscrt=static_from_buildtype` (MSVC/MinGW).
## Build System
- Meson `>= 0.58` (`meson.build`, `meson_version : '>= 0.58'`). Project name `dxvk`, version `3.2.1` (matches `RELEASE`).
- Build options: `meson_options.txt`:
- Ninja backend for Linux native builds, Visual Studio backend for MSVC builds.
- `package-release.sh` - Builds win64, win32, and optional arm64x (`--build-arm64x`) cross-compiles, installs with `meson install --skip-subprojects`, and creates `dxvk-<version>.tar.gz`.
- `package-native.sh` - Builds `lib` (64-bit) and `lib32` (32-bit) native Linux variants with `--force-fallback-for=libdisplay-info`, and creates `dxvk-native-<version>.tar.gz`.
- `version.h` from `version.h.in`, using `git describe --dirty=+`.
- `buildenv.h` from `buildenv.h.in` (compiler id, version, target CPU).
- GLSL headers from `glslang` (see Shader compilation below).
- `glslang` / `glslangValidator`, located via `find_program('glslang', 'glslangValidator')` in `meson.build`.
- Arguments: `--target-env vulkan1.3`, depfile output, `-gVS` in debug builds.
- Output: one `.h` per shader, consumed directly from C++.
## Libraries and Dependencies
- `dxbc-spirv` (`subprojects/dxbc-spirv`, https://github.com/doitsujin/dxbc-spirv.git) - DXBC/DXIL-to-SPIR-V shader translation. Linked as `dxbc_spirv_dep` in `src/dxvk/meson.build`, `src/d3d9/meson.build`, `src/d3d11/meson.build`, `src/d3d8/meson.build`.
- `libdisplay-info` (`subprojects/libdisplay-info`, branch `dxvk`, https://github.com/doitsujin/libdisplay-info.git) - EDID parsing for monitor info. Used by `src/wsi/wsi_edid.cpp`. Meson `dependency('libdisplay-info', fallback: ['libdisplay-info', 'di_dep'])` with static default.
- Vulkan-Headers (`include/vulkan`, https://github.com/KhronosGroup/Vulkan-Headers) - Vulkan API, C and C++ bindings.
- SPIRV-Headers (`include/spirv`, https://github.com/KhronosGroup/SPIRV-Headers.git) - `spirv/unified1/spirv.hpp`.
- mingw-directx-headers (`include/native/directx`, https://github.com/Joshua-Ashton/mingw-directx-headers) - D3D headers for non-Windows builds.
- Vendored in-tree headers: `include/openvr/openvr.hpp` (+ LICENSE). OpenXR has no header under `include/`; its runtime glue is in `src/dxvk/dxvk_openxr.cpp`.
- Native WSI headers: `include/native/wsi/` (`native_sdl2.h`, `native_sdl3.h`, `native_glfw.h`, `native_xcb.h`, `native_wayland.h`).
- Windows compatibility headers: `include/native/windows/` (used on non-Windows builds).
- SDL3 / SDL2 - `dependency('sdl3')`, `dependency('sdl2')` in `meson.build`; loaded at runtime via `dlopen` in `src/wsi/sdl3/wsi_platform_sdl3.cpp`, `src/wsi/sdl2/wsi_platform_sdl2.cpp`.
- GLFW 3 - `dependency('glfw3')`; loaded at runtime in `src/wsi/glfw/wsi_platform_glfw.cpp`.
- XCB and Wayland - gated by `native_xcb` / `native_wayland`; code under `src/wsi/xcb/` and `src/wsi/wayland/`.
- `d3d9`, `d3d11`, `dxgi`, `gdi32`, `version` (`cpp.find_library` in `meson.build`).
- `setupapi` for device enumeration (`src/wsi/meson.build`).
- `dl` on non-Windows, `threads` via `dependency('threads')` (`src/dxvk/meson.build`, `src/vulkan/meson.build`).
- No unit-test framework detected. No `tests/` directory exists in the checkout. CI validates builds only (see Platform Requirements).
- Vulkan loader search order: `winevulkan.dll`, `vulkan-1.dll` on Windows; `libvulkan.so` and `libvulkan.so.1` on Linux.
- OpenVR: `openvr_api_dxvk.dll` loaded in `src/dxvk/dxvk_openvr.cpp`.
- OpenXR: `wineopenxr.dll` loaded in `src/dxvk/dxvk_openxr.cpp`.
- D3D9 helpers: `d3dx9.dll` / `d3dx9_43.dll` in `src/d3d9/d3d9_util.cpp`.
- Intel UMD path: `src/d3d11/d3d11_device.cpp`.
- D3D12 interop (D3D9-on-12): `src/d3d9/d3d9_on_12.cpp` / `d3d9_on_12.h` use `ID3D12*` interfaces.
## Configuration
- Meson options from `meson_options.txt` (see Build System).
- Cross files: `build-win64.txt`, `build-win32.txt`, `build-arm64x.txt`.
- Submodules must be initialised before building (`git submodule update --init --recursive`). The checkout used for this analysis has empty `subprojects/dxbc-spirv/`, `subprojects/libdisplay-info/` and `include/` submodule directories, so the build will fail until they are populated.
- Config file: `dxvk.conf` at repo root (738 option lines). Loaded from `$DXVK_CONFIG_FILE`, or `dxvk.conf` in the working directory (`src/util/config/config.cpp`).
- Inline overrides: `DXVK_CONFIG` environment variable (parsed in `src/util/config/config.cpp`).
- Environment variables read through `env::getEnvVar` (`src/util/util_env.cpp`) include `DXVK_LOG_PATH`, `DXVK_LOG_LEVEL`, `DXVK_HUD`, `DXVK_SHADER_CACHE`, `DXVK_SHADER_CACHE_PATH`, `DXVK_SHADER_DUMP_PATH`, `DXVK_FILTER_DEVICE_NAME`, `DXVK_FILTER_DEVICE_UUID`, `DXVK_WSI_DRIVER`, `DXVK_HDR`, `DXVK_NO_VR`, `DXVK_ENABLE_NVAPI`. `VK_INSTANCE_LAYERS` is read by the Vulkan loader, not DXVK.
- Per-DLL option files: `d3d9_options.cpp`, `d3d11_options.cpp`, `dxgi_options.cpp` (each parses its own namespace from the config).
- Build: `enable_d3d8`, `enable_d3d9`, `enable_d3d10`, `enable_d3d11`, `enable_dxgi` (Meson). `d3d11` requires `dxgi`, `d3d10` requires `d3d11`, `d3d8` requires `d3d9`.
## Platform Requirements
- Linux or Windows host. Cross-compilation for Windows needs MinGW-w64 (GCC or LLVM-mingw) plus `meson >= 0.58`, `glslang` (or `glslangValidator`), `ninja`, and `git` (for `vcs_tag`).
- Native Windows: Visual Studio 2022 with the NativeDesktop workload, `meson`, and `glslangValidator.exe` on PATH (see `.github/workflows/test-build-windows.yml`).
- D3D8 headers for MSVC builds are downloaded in CI from `NovaRain/DXSDK_Collection` into `include/`.
- Submodules must be initialised recursively.
- Windows 10 or later (`-D_WIN32_WINNT=0xa00`), or Wine 10.0+ on Linux/macOS hosts.
- GPU driver with Vulkan 1.3 support. README recommends current drivers; NVIDIA 595.84+ is noted in `FORK-PLAN.md` for descriptor heaps.
- Optional Vulkan validation layer: `VK_LAYER_KHRONOS_validation` (requires Vulkan SDK on host).
- ABI: Windows DLLs are statically linked against libgcc/libstdc++ (MinGW). Native Linux `.so` files use `dxvk_so_version` with ABI version `0`.
## CI/CD Build Matrix
- `artifacts.yml`:
- `test-build-windows.yml`: MSVC x86 and x64 builds with VS2022 backend.
<!-- FOUNDRY:stack-end -->

<!-- FOUNDRY:conventions-start source:CONVENTIONS.md -->
## Conventions

## Naming Patterns
- Lowercase `snake_case` with a subsystem prefix, paired header/source: `src/dxvk/dxvk_buffer.h` ↔ `src/dxvk/dxvk_buffer.cpp`
- Prefixes map to modules: `dxvk_*` (`src/dxvk/`), `d3d11_*` (`src/d3d11/`), `d3d9_*`, `d3d8_*`, `d3d10_*`, `dxgi_*`, `util_*` (`src/util/`), `wsi_*` (`src/wsi/`), `spirv_*` (`src/spirv/`)
- Headers use `.h` (not `.hpp`) for all DXVK-owned code. Sources use `.cpp`. The only C source is `src/util/sha1/sha1.c`.
- Shaders: `src/dxvk/shaders/*.comp` use `snake_case` function names (e.g. `process_mips` in `src/dxvk/shaders/dxvk_mipgen.comp`)
- Subdirectories group a component, e.g. `src/util/sync/`, `src/util/com/`, `src/util/log/`, `src/dxvk/hud/`
- `PascalCase` with a module prefix. DXVK core: `DxvkBuffer`, `DxvkBufferView`, `DxvkBufferCreateInfo` (`src/dxvk/dxvk_buffer.h`). D3D11: `D3D11Device`, `D3D11Buffer`, `D3D11ContextObjectForwarder` (`src/d3d11/`).
- Scoped enums (`enum class`) with `PascalCase` enumerators: `LogLevel::Trace`, `LogLevel::Error` (`src/util/log/log.h`), `ThreadPriority::Normal` (`src/util/thread.h`)
- Utility templates are unprefixed: `Rc<T>` (`src/util/rc/util_rc_ptr.h`), `Com<T>` (`src/util/com/com_pointer.h`), `Singleton<T>` (`src/util/util_singleton.h`)
- Exception type: `DxvkError` (`src/util/util_error.h`)
- `camelCase` for DXVK-owned code: `getDescriptor`, `elementCount`, `getSliceInfo` (`src/dxvk/dxvk_buffer.h`), `registerResource`, `allocateStorage`
- Queries and factories commonly use `get*`, `create*`, `try*`, `is*`, `has*`
- Exception: the primitives in `dxvk::sync` (`src/util/sync/`) use `snake_case` (`try_lock` in `src/util/sync/sync_recursive.h`, `src/util/sync/sync_spinlock.h`, `src/util/sync/sync_ticketlock.h`) so they satisfy the standard `Lockable` concept. Keep `snake_case` for any type that must match a standard concept.
- COM interface methods (`CreateBuffer`, `GetDesc`, `Map`, `QueryInterface`) keep their Windows SDK `PascalCase` names. Do not rename them. See `src/d3d11/d3d11_device.cpp`.
- Data members: `m_` prefix, `camelCase` after it: `m_vkd`, `m_properties`, `m_shaderStages`, `m_sharingMode`, `m_info` (`src/dxvk/dxvk_buffer.cpp`). The `m_` prefix appears on roughly 15,000 lines across `src/`.
- Static class members: `s_` prefix: `s_instance` (`src/util/log/log.h`). About 80 occurrences.
- Locals and parameters: `camelCase`: `createInfo`, `importInfo`, `allocator`, `memFlags`
- Win32 API parameters keep their SDK names with a `p`/`pp` prefix (`pDesc`, `ppBuffer`, `ppTexture1D`). Keep these names in COM entry points.
- Compile-time constants: `PascalCase` (`static constexpr uint32_t InvalidTid` in `src/util/sync/sync_scoped.h`, `constexpr uint32_t Bits` in `src/util/util_bit.h`, `MaxDebugBufferLength` in `src/util/log/log.cpp`). Macros and preprocessor names are `UPPER_SNAKE` (`DXVK_WSI_WIN32`, `NOMINMAX`).
- Everything lives in `namespace dxvk { ... }`. Contents are indented one level. Utilities go in nested namespaces such as `dxvk::util` (`util::shaderStages` in `src/dxvk/dxvk_buffer.cpp`), `dxvk::str` (`str::format` in `src/util/util_string.h`), and `dxvk::sync` (`src/util/sync/`).
## Code Style
- No `.clang-format`, `.clang-tidy`, or `.editorconfig` file is committed. Formatting is hand-maintained and not enforced by tooling. Match the surrounding file.
- Indentation: 2 spaces. Only 2 files under `src/` contain tab characters.
- Braces: opening brace on the same line as the signature or control statement. `} else {` on one line. Constructors place the member initializer list on continuation lines beginning with `:`, with members aligned (see the constructors in `src/dxvk/dxvk_buffer.cpp`).
- Initializer lists and aligned declarations are column-aligned with spaces (for example `m_vkd           (device->vkd()),`). Keep the alignment when editing these blocks.
- Use `nullptr`, not `NULL` (about 1,980 `nullptr` uses versus 48 `NULL`).
- Build warnings are set in `meson.build` via `warning_level=2` and an explicit `compiler_args` list. That list adds `-Wimplicit-fallthrough` and suppresses a small set of known-noisy warnings (`-Wno-unused-parameter`, `-Wno-missing-field-initializers`, `-Wno-cast-function-type` for `GetProcAddress`, plus several clang-only suppressions). Do not add new blanket `-Wno-*` flags.
- `-Werror` is not set. Warnings do not fail the build, so fix any new warning you introduce.
- No clang-tidy checks are configured.
## Language Usage
- **Intrusive reference counting, not smart pointers.** Most Vulkan- and D3D-facing objects use `Rc<T>` (`src/util/rc/util_rc_ptr.h`, ~1,200 matching lines) and `Com<T>` (`src/util/com/com_pointer.h`, ~280 matching lines). Raw `new` (about 135 occurrences) is still used for COM objects whose lifetime is managed through `AddRef`/`Release`. `std::unique_ptr` is rare (about 9 uses). `std::shared_ptr` is not used.
- **Value-initialized Vulkan structs.** Initialize Vulkan and D3D structs with their `sType` and zero-initialization: `VkBufferCreateInfo info = { VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO };` and `DxvkAllocationInfo allocationInfo = { };` (`src/dxvk/dxvk_buffer.cpp`).
- **Structs for configuration.** Create-info and key types are plain structs with default member initializers, passed by `const&`: `DxvkBufferCreateInfo` in `src/dxvk/dxvk_buffer.h`.
- **Const-correctness.** Accessors are `const`: `DxvkBufferView::elementCount() const`, `info() const`.
- **Explicit enum types.** Enums specify their underlying type: `enum class LogLevel : uint32_t`.
- **`[[nodiscard]]` is not used** (0 occurrences under `src/`). Handle return values at the call site.
- **Locking.** Use the aliases `dxvk::mutex`, `dxvk::recursive_mutex`, `dxvk::shared_mutex`, and `dxvk::condition_variable` from `src/util/thread.h` (they alias the `std::` types). The lower-level primitives (spinlock, ticketlock, recursive, scoped helpers) live in `dxvk::sync` under `src/util/sync/`. `std::lock_guard` and `std::unique_lock` appear in about 257 lines for simple scopes.
- `#pragma once` in every header (262 of 262 headers under `src/` that use a guard). Do not add `#ifndef` guards.
- Forward-declare classes at the top of the namespace to break include cycles: `class DxvkBuffer;` in `src/dxvk/dxvk_buffer.h`, `class D3D11DeferredContext;` in `src/d3d11/d3d11_context.h`.
- No pImpl pattern is used in the DXVK core.
- Guard Windows-only code with `#ifdef _WIN32` (for example `PFN_wineLogOutput` in `src/util/log/log.h`). Use the `dxvk_is_msvc` check in `meson.build` when a flag differs between GCC/Clang and MSVC.
## Error Handling
- Initialize out-pointers first, then check arguments and return the matching `HRESULT` for simple invalid inputs:
- `HRESULT` returns in `src/d3d11/` and `src/dxgi/` are the main form: `S_OK` (about 340 sites), `E_INVALIDARG` (about 300), and `S_FALSE` for optional outputs that are absent (`if (!ppBuffer) return S_FALSE;`).
- Do not let exceptions cross the COM boundary. Every `throw` from internal code must be caught in the entry point.
- Log every caught `DxvkError` before returning a failure code. The message is the only diagnostic, so keep it specific.
- Use `throw DxvkError` for internal invariant failures and unsupported paths. Use an `HRESULT` for anything an application can trigger.
## Logging
- Static methods: `Logger::trace`, `Logger::debug`, `Logger::info`, `Logger::warn`, `Logger::err`, plus `Logger::log(LogLevel, msg)`.
- Levels (`LogLevel`): `Trace`, `Debug`, `Info`, `Warn`, `Error`, `None`. The minimum level is resolved when the logger is initialized.
- About 980 `Logger::` calls across `src/`.
- Use `Logger::err` for failures that return an error code to the application (see the catch blocks above).
- Use `Logger::warn` for recoverable conditions and unsupported-but-tolerated features.
- Use `Logger::info` for one-time setup facts (adapter, driver, extension selection). Keep per-frame or per-draw paths silent or at `Trace`/`Debug`.
- Pass `std::string` messages. Format with `str::format` before logging.
## Comments
- Document public API types and non-obvious behavior, especially Vulkan and Direct3D workarounds. Explain why a workaround exists, naming the affected driver or game when relevant.
- Commit messages carry most of the "why" history. Apply the same principle in code comments: explain the reason, not the mechanics.
- Use `/** ... */` blocks with `\brief` as the summary tag. Used in about 147 files (`src/util/thread.h`, `src/dxvk/dxvk_buffer.h`, `src/util/util_error.h`).
- Use `\param [in]` and `\returns` for functions with non-trivial contracts. Example: `getDescriptor` in `src/dxvk/dxvk_buffer.h`.
- `///` single-line comments document members in the same headers (for example `/// Size of the buffer, in bytes` in `src/dxvk/dxvk_buffer.h`). Both styles coexist. Match the file.
- Document the members of public create-info structs with `///`.
## Function & Type Design
- Pass structs by `const&` and scalars by value. Use `T*` for out-parameters and optional inputs (`const T*` when read-only).
- Keep trivial accessors inline in the header. Put non-trivial logic in the `.cpp`.
- Trailing return types are rare (2 occurrences under `src/`). Use the leading return type.
- Plain structs for POD data and create-info; classes with private `m_` members for stateful objects.
- Use `explicit` on single-argument constructors where implicit conversion would be unsafe (about 40 uses under `src/`).
- `= delete` (about 25 uses) and `= default` (about 60 uses) are used to define copy and move behavior. Resource owners such as `Rc<T>` and `Com<T>` manage copies explicitly. Follow that pattern for new reference-counted types.
- Simple value structs rely on the compiler-generated special members (rule of zero).
## Commit Messages
- Keep messages brief. Explain why the change is needed, not what the code does.
- Do not add `Assisted-by:`, `Co-authored-by:`, or similar trailers naming a tool or model.
- Remind the author to disclose AI assistance in the merge request description.
<!-- FOUNDRY:conventions-end -->

<!-- FOUNDRY:architecture-start source:ARCHITECTURE.md -->
## Architecture

## System Overview
```text
```
## Component Responsibilities
| Component                 | Responsibility                                                                                | Files (header / source)                                                                    |
| ------------------------- | --------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| D3D9 entry & interface    | Exports `Direct3DCreate9(Ex)`, creates adapters, devices, and validates present params       | `src/d3d9/d3d9_main.cpp` / `src/d3d9/d3d9_interface.h`, `src/d3d9/d3d9_interface.cpp`    |
| D3D9 device               | Implements `IDirect3DDevice9Ex`; tracks dirty state; emits commands to the CS thread          | `src/d3d9/d3d9_device.h` (1717 lines) / `src/d3d9/d3d9_device.cpp` (9357 lines)          |
| D3D9 options              | Parses `d3d9.*` config keys into a typed struct                                               | `src/d3d9/d3d9_options.h` / `src/d3d9/d3d9_options.cpp`                                   |
| D3D9 swapchain / window   | Presents D3D9 back buffers through DXVK's presenter                                           | `src/d3d9/d3d9_swapchain.h` / `src/d3d9/d3d9_swapchain.cpp`, `src/d3d9/d3d9_window.*`    |
| D3D9 fixed function       | Emulates FFP vertex/pixel pipeline with generated shaders                                     | `src/d3d9/d3d9_fixed_function.h` / `src/d3d9/d3d9_fixed_function.cpp`                    |
| D3D9 SWVP emulation       | Software vertex processing emulation                                                          | `src/d3d9/d3d9_swvp_emu.h` / `src/d3d9/d3d9_swvp_emu.cpp`                                 |
| D3D9 shader pipeline      | D3D9 bytecode analysis, validation, and translation                                           | `src/d3d9/d3d9_shader.*`, `src/d3d9/d3d9_shader_analysis.*`, `src/d3d9/d3d9_shader_validator.*` |
| D3D9 resources            | Textures, buffers, surfaces, volumes, shared "common" backing objects                         | `src/d3d9/d3d9_common_texture.*`, `src/d3d9/d3d9_common_buffer.*`, `src/d3d9/d3d9_texture.*` |
| D3D9 → D3D8 bridge        | `IDxvkLegacyD3DDeviceBridge` lets D3D8 reach D3D9 internals                                   | `src/d3d9/d3d9_bridge.h` / `src/d3d9/d3d9_bridge.cpp`                                     |
| D3D8 front-end            | Implements `IDirect3D8`/`IDirect3DDevice8` on top of the D3D9 bridge                          | `src/d3d8/d3d8_interface.*`, `src/d3d8/d3d8_device.*`                                     |
| DXGI                      | Factory, adapter, output, swapchain objects shared by D3D10/D3D11                             | `src/dxgi/dxgi_factory.*`, `src/dxgi/dxgi_swapchain.*`, `src/dxgi/dxgi_adapter.*`         |
| D3D11 / D3D10             | Full D3D11 device/context implementation; D3D10 wraps D3D11 device                            | `src/d3d11/d3d11_device.*`, `src/d3d11/d3d11_context*.*`; `src/d3d10/d3d10_device.*`      |
| DXVK device / context     | Vulkan device, queues, memory, command recording, sync                                        | `src/dxvk/dxvk_device.h` (787 lines), `src/dxvk/dxvk_context.h` (2288 lines)              |
| DXVK command stream       | Lock-free chunked command queue drained on a worker thread                                    | `src/dxvk/dxvk_cs.h` / `src/dxvk/dxvk_cs.cpp`                                             |
| DXVK pipelines & shaders  | Pipeline cache, graphics pipeline libraries, shader modules, IR conversion                    | `src/dxvk/dxvk_pipemanager.*`, `src/dxvk/dxvk_graphics.*`, `src/dxvk/dxvk_shader*.{h,cpp}` |
| DXVK presenter            | Swapchain creation, present modes, latency, frame pacing                                      | `src/dxvk/dxvk_presenter.h` / `src/dxvk/dxvk_presenter.cpp`                               |
| DXVK HUD                  | On-screen HUD (`DXVK_HUD`), rendered through its own shaders                                  | `src/dxvk/hud/dxvk_hud*.{h,cpp}`, `src/dxvk/hud/shaders/`                                 |
| DXVK memory               | Device memory allocation, sparse pages, residency                                             | `src/dxvk/dxvk_memory.*`, `src/dxvk/dxvk_allocator.*`, `src/dxvk/dxvk_staging.*`          |
| Vulkan loader             | Dynamic loading of `vulkan-1` / `libvulkan`                                                   | `src/vulkan/vulkan_loader.h` / `src/vulkan/vulkan_loader.cpp`                             |
| WSI                       | Window-system integration: Win32 and native (SDL/GLFW/XCB/Wayland) platforms                  | `src/wsi/wsi_platform.h`, `src/wsi/win32/`, `src/wsi/sdl2/`, `src/wsi/sdl3/`              |
| Utilities                 | COM helpers, sync primitives, config parser, logging, string/bit helpers                      | `src/util/com/`, `src/util/sync/`, `src/util/config/`, `src/util/log/`, `src/util/util_*` |
## Pattern Overview
- Each API front-end is an independent meson subdirectory (`src/d3d8/`, `src/d3d9/`, `src/d3d10/`, `src/d3d11/`, `src/dxgi/`) that builds its own DLL, controlled by `enable_*` options in `meson_options.txt`.
- All COM objects derive from `ComObjectClamp` / `DxgiObject` / `D3D9DeviceChild`-style bases in `src/util/com/` and the per-API `*_device_child.h` / `*_include.h` headers.
- Command recording is asynchronous: D3D9 calls are packed into `DxvkCsChunk` objects via `EmitCs` / `EmitCsCmd` (`src/d3d9/d3d9_device.h:1228-1269`) and executed on `DxvkCsThread` (`src/dxvk/dxvk_cs.h:513`), which drives a `DxvkContext`.
- Runtime configuration is a flat key/value `Config` (`src/util/config/config.cpp`) read once per process; each front-end converts it into a typed options struct (`D3D9Options` in `src/d3d9/d3d9_options.h`, `DxvkOptions` in `src/dxvk/dxvk_options.h`, `D3D11Options`, `DxgiOptions`, `D3D8Options`).
- Shaders: D3D9 bytecode and fixed-function state are translated to SPIR-V; the D3D11 path and parts of the shader pipeline use the `dxbc-spirv` subproject (`subprojects/dxbc-spirv`, wrapped in `src/dxvk/dxvk_shader_ir.h`).
- Static linking: on Windows the DLLs link `-static -static-libgcc -static-libstdc++` (`meson.build`), so each DLL carries its own runtime.
## Layers
- Purpose: Implement the public COM interfaces the game calls and validate arguments.
- Public interface: `src/d3d9/d3d9_interface.h`, `src/d3d9/d3d9_device.h`, `src/dxgi/dxgi_interfaces.h`, `src/d3d11/d3d11_interfaces.h`.
- Implementation: `src/d3d9/`, `src/d3d8/`, `src/d3d10/`, `src/d3d11/`, `src/dxgi/`.
- Depends on: DXVK runtime (`src/dxvk/`), util (`src/util/`).
- Used by: The game, through exported DLL entry points (`src/d3d9/d3d9.def`, `src/d3d11/d3d11.def`, `src/dxgi/dxgi.def`).
- Purpose: Vulkan device lifetime, command recording, pipeline and shader management, presentation, memory, HUD.
- Public interface: `src/dxvk/dxvk_instance.h`, `src/dxvk/dxvk_adapter.h`, `src/dxvk/dxvk_device.h`, `src/dxvk/dxvk_context.h`, `src/dxvk/dxvk_presenter.h`, `src/dxvk/dxvk_options.h`.
- Implementation: `src/dxvk/*.cpp`, `src/dxvk/hud/`.
- Depends on: `src/vulkan/`, `src/spirv/`, `src/wsi/`, `src/util/`, `subprojects/dxbc-spirv`, `include/vulkan/`.
- Used by: All front-ends.
- Purpose: Window systems, Vulkan loading, COM plumbing, sync primitives, logging, config.
- Implementation: `src/wsi/`, `src/vulkan/`, `src/util/`, `src/spirv/`.
- Depends on: Windows SDK / native headers in `include/native/`.
## Data Flow
### Primary Execution Path (D3D9 draw)
### Shader Path
### Config Load Path
### Secondary Flow: D3D8 via D3D9
- COM objects are reference counted via `ComObjectClamp` / `RcObject` (`src/util/rc/`, `src/util/com/com_object.h`). Runtime objects use `Rc<T>` (`src/util/rc/util_rc_ptr.h`).
- Device state lives in `D3D9DeviceEx` and is mirrored into a `D3D9StateBlock` / `D3D9State` (`src/d3d9/d3d9_state.h`) on the app thread; the CS thread receives snapshots via command chunks.
- GPU memory is owned by `DxvkMemoryAllocator` (`src/dxvk/dxvk_memory.h`) and reference-counted resources; staging via `DxvkStagingBuffer` (`src/dxvk/dxvk_staging.h`).
## Key Abstractions
- Purpose: The central D3D9 device: state, draws, resource creation, present plumbing.
- Declared in: `src/d3d9/d3d9_device.h` (class `D3D9DeviceEx final`).
- Pattern: Monolithic COM object with a command-stream emitter; `friend` access for `D3D9SwapChainEx`, `D3D9ConstantBuffer`, `D3D9UserDefinedAnnotation`.
- Purpose: `DxvkDevice` owns the `VkDevice`, queues, memory, pipeline manager, presenter factory. `DxvkContext` records GPU work for one thread.
- Declared in: `src/dxvk/dxvk_device.h`, `src/dxvk/dxvk_context.h`.
- Pattern: Device-plus-context split (mirrors D3D11 immediate/deferred contexts).
- Purpose: Batch API commands and execute them asynchronously.
- Declared in: `src/dxvk/dxvk_cs.h`.
- Pattern: Typed command objects (`DxvkCsTypedCmd<T>`, `DxvkCsDataCmd`) stored inline in chunks from a `DxvkCsChunkPool`.
- Purpose: Typed snapshot of configuration.
- Declared in: `src/d3d9/d3d9_options.h`, `src/dxvk/dxvk_options.h`.
- Pattern: Constructed from `Config` once per device/instance; read by hot paths as plain bools/ints.
- Purpose: Stable COM-style interface for D3D8 to reach D3D9 internals without including D3D9 implementation headers.
- Declared in: `src/d3d9/d3d9_bridge.h`.
- Pattern: Custom IID via `MIDL_INTERFACE` and `__CRT_UUID_DECL`.
- Purpose: Present queue, swapchain recreation, latency and timing feedback.
- Declared in: `src/dxvk/dxvk_presenter.h`.
- Pattern: Platform-agnostic presenter fed by a WSI platform (`src/wsi/wsi_platform.h`).
## Entry Points
- Location: `src/d3d9/d3d9_main.cpp` (`extern "C"` block), exports listed in `src/d3d9/d3d9.def`.
- Triggers: Game `LoadLibrary("d3d9.dll")` then `Direct3DCreate9` / `Direct3DCreate9Ex`.
- Responsibilities: Construct `D3D9InterfaceEx`; expose `D3DPERF_*` annotation shims and legacy stubs.
- Location: `src/d3d11/d3d11_main.cpp`, `src/dxgi/dxgi_main.cpp`; exports in `src/d3d11/d3d11.def`, `src/dxgi/dxgi.def`.
- Triggers: `D3D11CreateDevice`, `CreateDXGIFactory*`.
- Location: `src/d3d8/d3d8_main.cpp`; exports in `src/d3d8/d3d8.def`.
- Location: `src/d3d10/d3d10_core.cpp`; exports in `src/d3d10/d3d10core.def`.
- Location: `meson.build` (project `dxvk`, version `3.2.1`), `src/meson.build` (subdirectory orchestration), `build-win64.txt` / `build-win32.txt` / `build-arm64x.txt` (cross files).
## Architectural Constraints
- **Concurrency:** App thread records into per-device `DxvkCsChunk`s; one `DxvkCsThread` per device executes them. Synchronisation primitives in `src/util/sync/` (`sync_spinlock.h`, `sync_ticketlock.h`, `sync_recursive.*`, `sync_signal.h`). Presentation is handled by `DxvkPresenter` (`src/dxvk/dxvk_presenter.h`).
- **Memory ownership:** COM and runtime objects use intrusive refcounts (`src/util/rc/`). Device-lifetime caches (`src/dxvk/dxvk_recycler.h`, `src/dxvk/dxvk_memory.h`) own GPU memory.
- **Global state:** Process singletons: `Logger::s_instance` (`src/d3d9/d3d9_main.cpp`), `D3D9GlobalAnnotationList::s_instance` (`src/d3d9/d3d9_main.cpp`), `Config` loaded once (`src/util/config/config.cpp`), and `util_singleton.h` helpers. The D3D9 annotation layer keeps its own static list (`D3D9GlobalAnnotationList::s_instance`).
- **ABI / linkage:** Each DLL exports a `.def` list (`src/*/*.def`); Linux builds use version scripts (`src/d3d9/d3d9.sym`, `src/d3d11/d3d11.sym`, `src/dxgi/dxgi.sym`, `src/d3d8/d3d8.sym`, `src/d3d10/d3d10core.sym`). The D3D9 bridge uses a custom COM IID (`src/d3d9/d3d9_bridge.h`). Windows builds are fully static on the runtime (`meson.build`).
- **Include cycles:** Not analysed beyond the front-end chain. The D3D8 → D3D9 relation is one-way through `src/d3d9/d3d9_bridge.h`; `d3d9_device.h` includes `d3d9_interop.h` and `d3d9_on_12.h`, which also include `d3d9_include.h`.
- **Namespace coupling:** D3D8 compiles D3D9 headers under `DXVK_D3D9_NAMESPACE` (`src/d3d8/d3d8_include.h:81`). Changes to D3D9 public headers can affect D3D8.
- **Optional modules:** `enable_d3d10` requires `enable_d3d11` requires `enable_dxgi`; `enable_d3d8` requires `enable_d3d9` (`src/meson.build`). Native WSI backends are feature-gated (`meson_options.txt`).
- **Subprojects:** `subprojects/dxbc-spirv` and `subprojects/libdisplay-info` are git submodules (`.gitmodules`); the build fails without them.
## Anti-Patterns
### Monolithic device implementation
### Config keys read outside the options structs
## Error Handling
- Argument validation at the COM boundary returns `D3DERR_INVALIDCALL` (see `CreateD3D9` in `src/d3d9/d3d9_main.cpp`).
- Logging through `Logger` (`src/util/log/log.h`), one log file per DLL (e.g. `d3d9.log`).
- Device hang detection in `src/dxvk/dxvk_hang.*`.
## Cross-Cutting Concerns
<!-- FOUNDRY:architecture-end -->

<!-- FOUNDRY:skills-start source:skills/ -->
## Project Skills

> No project-specific skills found under `.claude/skills`.
<!-- FOUNDRY:skills-end -->

<!-- FOUNDRY:workflow-start source:Foundry defaults -->
## Foundry Workflow Enforcement

Foundry drives a Discuss -> Plan -> Execute -> Verify -> Ship loop.

Planning artifacts live under `.planning/` (PROJECT.md, ROADMAP.md, STATE.md, phases/).

Move through the loop with the `/foundry:*` slash commands, and use
`foundry-tools query <cmd>` for state, phase, and git operations.

Do not hand-edit FOUNDRY-managed sections (the `<!-- FOUNDRY:*-start ... -->` blocks);
regenerate them with `generate-claude-md` instead.
<!-- FOUNDRY:workflow-end -->



<!-- FOUNDRY:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/foundry:profile-user` to generate it.
> Managed by generate-claude-profile -- do not edit manually.
<!-- FOUNDRY:profile-end -->
