# Technology Stack

**Analysis Date:** 2026-12-20

## Languages

**Primary:**

- C++17 - All translation layers and runtime code: `src/dxvk/`, `src/d3d8/`, `src/d3d9/`, `src/d3d10/`, `src/d3d11/`, `src/dxgi/`, `src/vulkan/`, `src/spirv/`, `src/util/`, `src/wsi/`. Set in `meson.build` via `default_options : [ 'cpp_std=c++17' ]`.

**Secondary:**

- C - Small shims and `extern "C"` entry points, e.g. `src/d3d9/d3d9.def` / `src/d3d9/d3d9.sym` exports.
- GLSL (Vulkan 1.3 target) - Shader sources compiled at build time into C headers: `src/dxvk/shaders/*.vert|*.frag|*.comp`, `src/dxvk/hud/shaders/*`, `src/d3d9/shaders/*` (38 shader files total).
- Build glue: Meson (`meson.build`, `src/**/meson.build`), shell (`package-release.sh`, `package-native.sh`), PowerShell/YAML (`.github/workflows/`).

## Runtime

**Target runtime environments:**

- Windows: DLL loaded as a native `d3d8.dll` / `d3d9.dll` / `d3d10core.dll` / `d3d11.dll` / `dxgi.dll` replacement (`src/*/` modules with `*.def` exports).
- Linux/Unix under Wine 10.0+ (required per `README.md`), using Wine's `winevulkan.dll` when present.
- Linux native ("DXVK Native"): `.so` libraries built by `package-native.sh`, with `-Dnative_*` WSI backends.

**Graphics API requirements:**

- Vulkan 1.3 minimum: `src/dxvk/dxvk_instance.h` sets `DxvkVulkanApiVersion = VK_API_VERSION_1_3`.
- Vulkan header search order: `include/vulkan/include` submodule, else system `vulkan/vulkan.h` (`meson.build`).
- Engine version reported to Vulkan: `VK_MAKE_API_VERSION(0, 3, 2, 1)` in `src/dxvk/dxvk_instance.cpp`.

**Package Manager:**

- None for C/C++ dependencies. Dependencies are git submodules (see below) or system packages.
- Lockfile: Not applicable.

## Toolchain

**Compilers:**

- MinGW-w64 GCC (`x86_64-w64-mingw32-g++`, `i686-w64-mingw32-g++`) - Windows cross builds, defined in `build-win64.txt` and `build-win32.txt`. README asks for mingw-w64 10.0 or newer, with thread support.
- LLVM-mingw (Clang, `arm64ec-w64-mingw32-*`) - ARM64X builds, defined in `build-arm64x.txt`. Used by CI in `.github/workflows/artifacts.yml` (release tag `20260908`).
- MSVC (VS2022, `--backend vs2022`) - Native Windows builds in `.github/workflows/test-build-windows.yml`. `meson.build` branches on `dxvk_is_msvc`.
- Native Linux GCC/Clang (`CC`/`CXX`, default `gcc`/`g++`) - `package-native.sh`, built inside the Steam Runtime Sniper SDK container.

**Language Standard:**

- C++17 (`cpp_std=c++17`), no `gnu++` extension override in `meson.build`.
- C: default compiler standard.

**Compiler flags (from `meson.build`):**

- Warnings: `warning_level=2`, `-Wimplicit-fallthrough`, with selective `-Wno-*` suppressions for GCC and Clang (`-Wno-unused-parameter`, `-Wno-cast-function-type` for `GetProcAddress`, etc.). Applied only if supported (`cpp.get_supported_arguments`).
- SIMD: `-msse -msse2 -msse3 -mfpmath=sse`.
- Windows: `-DNOMINMAX -D_WIN32_WINNT=0xa00 -DDXVK_WSI_WIN32`. Static linking for MinGW: `-static -static-libgcc -static-libstdc++`. PE file alignment `4096`.
- 32-bit MinGW: `-mpreferred-stack-boundary=2`, `-Wl,--enable-stdcall-fixup`, `-Wl,--kill-at`.
- MSVC: `/Z7` debug info, `/FILEALIGN:4096`, `/DEBUG:FULL`.
- Linux: `-static-libgcc -static-libstdc++`, optional `-Wl,--build-id`.
- Sanitizers: Not configured.
- Runtime CRT: `b_vscrt=static_from_buildtype` (MSVC/MinGW).

## Build System

**Primary:**

- Meson `>= 0.58` (`meson.build`, `meson_version : '>= 0.58'`). Project name `dxvk`, version `3.2.1` (matches `RELEASE`).
- Build options: `meson_options.txt`:
  - `enable_dxgi`, `enable_d3d8`, `enable_d3d9`, `enable_d3d10`, `enable_d3d11` (boolean, all default `true`).
  - `build_id` (boolean, default `false`).
  - `native_glfw`, `native_sdl2`, `native_sdl3`, `native_xcb`, `native_wayland` (feature, default `auto`) for DXVK Native WSI backends.
- Ninja backend for Linux native builds, Visual Studio backend for MSVC builds.

**Packaging and build driver scripts:**

- `package-release.sh` - Builds win64, win32, and optional arm64x (`--build-arm64x`) cross-compiles, installs with `meson install --skip-subprojects`, and creates `dxvk-<version>.tar.gz`.
- `package-native.sh` - Builds `lib` (64-bit) and `lib32` (32-bit) native Linux variants with `--force-fallback-for=libdisplay-info`, and creates `dxvk-native-<version>.tar.gz`.

**Generated files (via Meson `configure_file` and `vcs_tag`):**

- `version.h` from `version.h.in`, using `git describe --dirty=+`.
- `buildenv.h` from `buildenv.h.in` (compiler id, version, target CPU).
- GLSL headers from `glslang` (see Shader compilation below).

**Shader compilation:**

- `glslang` / `glslangValidator`, located via `find_program('glslang', 'glslangValidator')` in `meson.build`.
- Arguments: `--target-env vulkan1.3`, depfile output, `-gVS` in debug builds.
- Output: one `.h` per shader, consumed directly from C++.

## Libraries and Dependencies

**Core (in-tree subprojects, git submodules):**

- `dxbc-spirv` (`subprojects/dxbc-spirv`, https://github.com/doitsujin/dxbc-spirv.git) - DXBC/DXIL-to-SPIR-V shader translation. Linked as `dxbc_spirv_dep` in `src/dxvk/meson.build`, `src/d3d9/meson.build`, `src/d3d11/meson.build`, `src/d3d8/meson.build`.
- `libdisplay-info` (`subprojects/libdisplay-info`, branch `dxvk`, https://github.com/doitsujin/libdisplay-info.git) - EDID parsing for monitor info. Used by `src/wsi/wsi_edid.cpp`. Meson `dependency('libdisplay-info', fallback: ['libdisplay-info', 'di_dep'])` with static default.

**Headers (git submodules under `include/`):**

- Vulkan-Headers (`include/vulkan`, https://github.com/KhronosGroup/Vulkan-Headers) - Vulkan API, C and C++ bindings.
- SPIRV-Headers (`include/spirv`, https://github.com/KhronosGroup/SPIRV-Headers.git) - `spirv/unified1/spirv.hpp`.
- mingw-directx-headers (`include/native/directx`, https://github.com/Joshua-Ashton/mingw-directx-headers) - D3D headers for non-Windows builds.
- Vendored in-tree headers: `include/openvr/openvr.hpp` (+ LICENSE). OpenXR has no header under `include/`; its runtime glue is in `src/dxvk/dxvk_openxr.cpp`.
- Native WSI headers: `include/native/wsi/` (`native_sdl2.h`, `native_sdl3.h`, `native_glfw.h`, `native_xcb.h`, `native_wayland.h`).
- Windows compatibility headers: `include/native/windows/` (used on non-Windows builds).

**Optional native-build libraries (DXVK Native, Linux):**

- SDL3 / SDL2 - `dependency('sdl3')`, `dependency('sdl2')` in `meson.build`; loaded at runtime via `dlopen` in `src/wsi/sdl3/wsi_platform_sdl3.cpp`, `src/wsi/sdl2/wsi_platform_sdl2.cpp`.
- GLFW 3 - `dependency('glfw3')`; loaded at runtime in `src/wsi/glfw/wsi_platform_glfw.cpp`.
- XCB and Wayland - gated by `native_xcb` / `native_wayland`; code under `src/wsi/xcb/` and `src/wsi/wayland/`.

**Windows system libraries (linked by Meson):**

- `d3d9`, `d3d11`, `dxgi`, `gdi32`, `version` (`cpp.find_library` in `meson.build`).
- `setupapi` for device enumeration (`src/wsi/meson.build`).
- `dl` on non-Windows, `threads` via `dependency('threads')` (`src/dxvk/meson.build`, `src/vulkan/meson.build`).

**Testing:**

- No unit-test framework detected. No `tests/` directory exists in the checkout. CI validates builds only (see Platform Requirements).

**Key runtime-loaded DLLs / libraries (`src/vulkan/vulkan_loader.cpp`):**

- Vulkan loader search order: `winevulkan.dll`, `vulkan-1.dll` on Windows; `libvulkan.so` and `libvulkan.so.1` on Linux.
- OpenVR: `openvr_api_dxvk.dll` loaded in `src/dxvk/dxvk_openvr.cpp`.
- OpenXR: `wineopenxr.dll` loaded in `src/dxvk/dxvk_openxr.cpp`.
- D3D9 helpers: `d3dx9.dll` / `d3dx9_43.dll` in `src/d3d9/d3d9_util.cpp`.
- Intel UMD path: `src/d3d11/d3d11_device.cpp`.
- D3D12 interop (D3D9-on-12): `src/d3d9/d3d9_on_12.cpp` / `d3d9_on_12.h` use `ID3D12*` interfaces.

## Configuration

**Build-time configuration:**

- Meson options from `meson_options.txt` (see Build System).
- Cross files: `build-win64.txt`, `build-win32.txt`, `build-arm64x.txt`.
- Submodules must be initialised before building (`git submodule update --init --recursive`). The checkout used for this analysis has empty `subprojects/dxbc-spirv/`, `subprojects/libdisplay-info/` and `include/` submodule directories, so the build will fail until they are populated.

**Runtime configuration:**

- Config file: `dxvk.conf` at repo root (738 option lines). Loaded from `$DXVK_CONFIG_FILE`, or `dxvk.conf` in the working directory (`src/util/config/config.cpp`).
- Inline overrides: `DXVK_CONFIG` environment variable (parsed in `src/util/config/config.cpp`).
- Environment variables read through `env::getEnvVar` (`src/util/util_env.cpp`) include `DXVK_LOG_PATH`, `DXVK_LOG_LEVEL`, `DXVK_HUD`, `DXVK_SHADER_CACHE`, `DXVK_SHADER_CACHE_PATH`, `DXVK_SHADER_DUMP_PATH`, `DXVK_FILTER_DEVICE_NAME`, `DXVK_FILTER_DEVICE_UUID`, `DXVK_WSI_DRIVER`, `DXVK_HDR`, `DXVK_NO_VR`, `DXVK_ENABLE_NVAPI`. `VK_INSTANCE_LAYERS` is read by the Vulkan loader, not DXVK.
- Per-DLL option files: `d3d9_options.cpp`, `d3d11_options.cpp`, `dxgi_options.cpp` (each parses its own namespace from the config).

**Feature flags:**

- Build: `enable_d3d8`, `enable_d3d9`, `enable_d3d10`, `enable_d3d11`, `enable_dxgi` (Meson). `d3d11` requires `dxgi`, `d3d10` requires `d3d11`, `d3d8` requires `d3d9`.

## Platform Requirements

**Development:**

- Linux or Windows host. Cross-compilation for Windows needs MinGW-w64 (GCC or LLVM-mingw) plus `meson >= 0.58`, `glslang` (or `glslangValidator`), `ninja`, and `git` (for `vcs_tag`).
- Native Windows: Visual Studio 2022 with the NativeDesktop workload, `meson`, and `glslangValidator.exe` on PATH (see `.github/workflows/test-build-windows.yml`).
- D3D8 headers for MSVC builds are downloaded in CI from `NovaRain/DXSDK_Collection` into `include/`.
- Submodules must be initialised recursively.

**Production / runtime:**

- Windows 10 or later (`-D_WIN32_WINNT=0xa00`), or Wine 10.0+ on Linux/macOS hosts.
- GPU driver with Vulkan 1.3 support. README recommends current drivers; NVIDIA 595.84+ is noted in `FORK-PLAN.md` for descriptor heaps.
- Optional Vulkan validation layer: `VK_LAYER_KHRONOS_validation` (requires Vulkan SDK on host).
- ABI: Windows DLLs are statically linked against libgcc/libstdc++ (MinGW). Native Linux `.so` files use `dxvk_so_version` with ABI version `0`.

## CI/CD Build Matrix

Defined in `.github/workflows/`:

- `artifacts.yml`:
  - `artifacts-mingw-w64` (Arch Linux container, `mingw-w64-gcc` + LLVM-mingw ARM64X).
  - `artifacts-steamrt-sniper` (Steam Runtime Sniper SDK container, native Linux 32/64-bit).
  - `merge-artifacts` combines outputs.
- `test-build-windows.yml`: MSVC x86 and x64 builds with VS2022 backend.

**Fork note:** `FORK-PLAN.md` (untracked in this working tree) describes a SWTOR-specific fork built on DXVK 3.0, while `RELEASE` and `meson.build` report `3.2.1`. Confirm the baseline version before rebasing.

---

_Stack analysis: 2026-12-20_
