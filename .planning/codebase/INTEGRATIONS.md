# External Integrations

**Analysis Date:** 2026-12-20

DXVK is a translation layer. It has no network services, databases, auth providers, or webhooks. Its external integrations are the graphics driver stack it sits on, the Windows and Wine APIs it hooks, optional windowing libraries, VR runtimes, and CI/CD infrastructure.

## Graphics Driver and Loader Integration

**Vulkan (primary backend):**

- Vulkan 1.3 is the minimum version (`src/dxvk/dxvk_instance.h`, `DxvkVulkanApiVersion = VK_API_VERSION_1_3`).
- Headers: `include/vulkan/include/vulkan/vulkan.h` (submodule), wired via `dxvk_include_dirs` in `meson.build`.
- Loader: `src/vulkan/vulkan_loader.cpp` loads `vkGetInstanceProcAddr` from the first library found:
  - Windows: `winevulkan.dll`, `vulkan-1.dll`.
  - Linux: `libvulkan.so`, `libvulkan.so.1`.
- Wrapper code: `src/vulkan/` (`vulkan_loader.cpp`, `vulkan_loader.h`, and per-extension tables).
- Validation: Optional, enabled by `VK_INSTANCE_LAYERS=VK_LAYER_KHRONOS_validation` (documented in `README.md`).
- Vulkan extensions and features are queried in `src/dxvk/dxvk_device_info.cpp`, the largest file in this area.

**Shader compiler (build time):**

- `glslang` / `glslangValidator` compiles GLSL to SPIR-V with `--target-env vulkan1.3`. Configured in `meson.build` (`glsl_generator`).
- Shader translation from D3D bytecode to SPIR-V uses the in-tree submodule `dxbc-spirv` (`subprojects/dxbc-spirv`, https://github.com/doitsujin/dxbc-spirv.git).
- Shader cache: on-disk SPIR-V and pipeline cache, controlled by `DXVK_SHADER_CACHE`, `DXVK_SHADER_CACHE_PATH`, `DXVK_SHADER_DUMP_PATH` (`src/dxvk/dxvk_shader_cache.cpp`, `src/dxvk/dxvk_shader.cpp`).

**GPU vendor extensions:**

- NVAPI: `DXVK_ENABLE_NVAPI` toggles NVIDIA-specific paths, read in `src/dxgi/dxgi_options.cpp`.
- Intel driver workarounds: `D3D11DXGIDevice::initVendorHacks()` in `src/d3d11/d3d11_device.cpp` loads `igd10iumd64.dll` from the Windows DriverStore via `LoadLibraryA` when the adapter vendor is Intel.
- Vendor ID and device identification: `src/dxvk/dxvk_device_info.cpp`, `src/dxvk/dxvk_adapter.cpp`.

## Host Platform APIs

**Windows (native DLL mode):**

- Win32 base: `GetProcAddress`, `LoadLibraryA`, `GetEnvironmentVariableW`. Used throughout `src/util/` and `src/dxvk/`.
- DirectX system DLLs linked at build time for the proxy DLLs:
  - `d3d9`, `d3d11`, `dxgi` (`src/d3d9/meson.build`, `src/d3d11/meson.build`, `src/dxgi/meson.build`).
  - `gdi32` (`meson.build`).
  - `version` (`src/dxgi/meson.build`, for version resource queries).
  - `setupapi` (`src/wsi/meson.build`, device enumeration for WSI).
- D3D9 helper: `d3dx9.dll` or `d3dx9_43.dll` loaded at runtime in `src/d3d9/d3d9_util.cpp`.
- D3D11 annotation: `src/d3d11/d3d11_annotation.cpp` loads `d3d9.dll` at runtime (`src/d3d11/d3d11_annotation.cpp`).
- Windows Display (DXGI) enumeration and monitor info: `src/wsi/win32/wsi_monitor_win32.cpp`, `src/wsi/win32/wsi_window_win32.cpp`, `src/wsi/win32/wsi_platform_win32.cpp`.
- Environment and file system: `src/util/util_env.cpp` (`GetEnvironmentVariableW`).
- Hotpatching: `src/util/util_hotpatch.h` provides inline patching helpers, used by DXGI factory and swapchain code (`src/dxgi/dxgi_factory.h`, `src/dxgi/dxgi_swapchain.h`).

**Wine / POSIX (non-Windows builds):**

- `src/util/util_win32_compat.h` maps `LoadLibraryA` to `dlopen(..., RTLD_NOW)` and `GetProcAddress` to `dlsym` for DXVK Native.
- Wine detection: `env::isWineVulkan()` checks `GetModuleHandleA("winevulkan.dll")` (`src/util/util_env.cpp`). Wine-specific code paths are gated on this.
- Linux paths: `src/util/util_env.cpp` uses `/proc/self/exe` (Linux), `sysctl` (FreeBSD), `_NSGetExecutablePath` (macOS) to locate the running executable for `DXVK_LOG_PATH` file naming.
- Windows compatibility headers: `include/native/windows/` (provides `windows.h` replacements on non-Windows builds).

## Windowing / WSI (Window System Integration)

**Platform backends (`src/wsi/`):**

| Backend | Platform | Source | Loaded by | Enable with |
| ------- | -------- | ------ | --------- | ----------- |
| Win32 | Windows | `src/wsi/win32/` | Compiled in (`-DDXVK_WSI_WIN32`) | Always on Windows |
| SDL3 | Linux native | `src/wsi/sdl3/` | `dlopen` at runtime (`wsi_platform_sdl3.cpp`) | `-Dnative_sdl3=enabled` |
| SDL2 | Linux native | `src/wsi/sdl2/` | `dlopen` at runtime (`wsi_platform_sdl2.cpp`) | `-Dnative_sdl2=enabled` |
| GLFW 3 | Linux native | `src/wsi/glfw/` | `dlopen` at runtime (`wsi_platform_glfw.cpp`) | `-Dnative_glfw=enabled` |
| XCB | Linux native | `src/wsi/xcb/` | Compiled in (`-DDXVK_WSI_XCB`) | `-Dnative_xcb=enabled` |
| Wayland | Linux native | `src/wsi/wayland/` | Compiled in (`-DDXVK_WSI_WAYLAND`) | `-Dnative_wayland=enabled` |

- Native SDL/GLFW libraries are loaded through `LoadLibraryA` with the soname hard-coded. The source contains `FIXME: Get soname as string from meson` in `src/wsi/sdl2/wsi_platform_sdl2.cpp`, `src/wsi/sdl3/wsi_platform_sdl3.cpp`, and `src/wsi/glfw/wsi_platform_glfw.cpp`.
- Public headers installed for consumers: `include/native/wsi/native_wsi.h`, `native_sdl2.h`, `native_sdl3.h`, `native_glfw.h`, `native_xcb.h`, `native_wayland.h` (`include/native/meson.build`).

**Display / EDID:**

- `libdisplay-info` (static, `subprojects/libdisplay-info`) parses EDID for HDR and monitor capabilities. Used in `src/wsi/wsi_edid.cpp` (`#include "libdisplay-info/info.h"`, `edid.h`).
- Installed/fallback: `dependency('libdisplay-info', fallback: ['libdisplay-info', 'di_dep'])` in `meson.build`. Native packaging forces the fallback via `--force-fallback-for=libdisplay-info` in `package-native.sh`.
- PCI/hardware ID data: CI installs the `hwdata` package (`.github/workflows/artifacts.yml`). libdisplay-info is configured with `pnp-ids=auto` (`meson.build`). The runtime link to that data was not verified in `src/`.

## VR and Other Runtime Plugins

**OpenVR (SteamVR):**

- Header: `include/openvr/openvr.hpp` (vendored, with `LICENSE`).
- Runtime load: `openvr_api_dxvk.dll` via `::LoadLibrary` in `src/dxvk/dxvk_openvr.cpp` (line 314). Source list entry in `src/dxvk/meson.build` (line 93).
- Disabled by `DXVK_NO_VR`.

**OpenXR:**

- No header under `include/`. Runtime glue in `src/dxvk/dxvk_openxr.cpp`.
- Loads `wineopenxr.dll` via `::LoadLibrary` (line 150), which is the Wine-side OpenXR bridge.
- Instance hook: `src/dxvk/dxvk_instance.cpp` references OpenXR during instance creation.

**Direct3D 12 interop:**

- `src/d3d9/d3d9_on_12.cpp` / `d3d9_on_12.h` implement the D3D9-on-D3D12 path. It exposes `ID3D12Device`, `ID3D12CommandQueue`, `ID3D12Fence` through `GetD3D12Device` and `UnwrapUnderlyingResource`. This is an interop surface only. DXVK does not talk to a D3D12 runtime over the network or IPC.
- Built only when `src/d3d9/meson.build` includes it (line 50).

## Data Storage

**Databases:** None.

**File storage (local only):**

- Shader cache: `DXVK_SHADER_CACHE_PATH`, defaulting under the user cache directory (`README.md`: `%LOCALAPPDATA%`-style on Windows, `$XDG_CACHE_HOME` or `$HOME/.cache` on Linux).
- Log files: `DXVK_LOG_PATH` writes `<exe-name>_<api>.log` (for example `app_d3d11.log`) to the given directory.
- Shader dump: `DXVK_SHADER_DUMP_PATH` writes compiled shader artifacts for inspection.
- Config file: `dxvk.conf`, from `DXVK_CONFIG_FILE` or the working directory (`src/util/config/config.cpp`).

**Caching:**

- Pipeline cache and shader cache are on disk. No external cache service.

## Network

**Outbound network calls:** None in the runtime code. No socket, HTTP, or DNS usage was found in `src/`.

**Inbound network:** None.

**Remote services:** None.

## Monitoring and Observability

**Logging:**

- In-tree logger: `src/util/log/log.cpp`. Output goes to `stderr` under Wine, and to `DXVK_LOG_PATH` log files when set. Levels controlled by `DXVK_LOG_LEVEL`.
- Debug markers forwarded to Vulkan through `VK_EXT_debug_utils`, enabled by the `markers` debug mode documented in `README.md`.

**HUD / metrics:**

- In-process HUD: `src/dxvk/hud/` (`dxvk_hud.h`, `dxvk_hud_item.cpp`), drawn with in-tree shaders in `src/dxvk/hud/shaders/`. Enabled by `DXVK_HUD` (for example `DXVK_HUD=fps,frametimes`).
- No external telemetry, error tracking, or APM service.

**Error tracking:** None.

## Continuous Integration

**GitHub Actions (`.github/workflows/`):**

- `artifacts.yml` (triggered on push, PR, and manual dispatch):
  - Container `archlinux/archlinux:base-devel` with `pacman` packages: `git meson mingw-w64-gcc glslang hwdata`.
  - LLVM-mingw toolchain downloaded from `https://github.com/mstorsjo/llvm-mingw/releases/download/20260908/llvm-mingw-20260908-ucrt-ubuntu-22.04-x86_64.tar.xz`.
  - Container `registry.gitlab.steamos.cloud/steamrt/sniper/sdk:beta` for native Linux packages.
  - Uploads via `actions/upload-artifact@v7` and merges via `actions/upload-artifact/merge@v7`.
  - Third-party actions: `actions/checkout@v6`, `Joshua-Ashton/gcc-problem-matcher@master`.
- `test-build-windows.yml` (triggered on push, PR, and manual dispatch):
  - `windows-latest` runner with Visual Studio 2022 NativeDesktop workload.
  - Downloads `glslangValidator.exe` from `HansKristian-Work/vkd3d-proton-ci` (raw GitHub URL).
  - Downloads D3D8 headers (`d3d8.h`, `d3d8types.h`, `d3d8caps.h`) from `NovaRain/DXSDK_Collection`.
  - Installs Meson via `pip`.
- Unpinned third-party action refs: `Joshua-Ashton/gcc-problem-matcher@master` is pinned to a branch, not a SHA.

**Packaging:**

- Release tarballs: `dxvk-<version>.tar.gz` (Windows, from `package-release.sh`) and `dxvk-native-<version>.tar.gz` (Linux, from `package-native.sh`). No registry or publish step is defined in the workflows.

## Git Submodules (Source Dependencies)

Declared in `.gitmodules`. All are required for a build but are empty in the current checkout.

| Path | Upstream | Branch / Notes |
| ---- | -------- | -------------- |
| `include/native/directx` | https://github.com/Joshua-Ashton/mingw-directx-headers | Default branch |
| `include/vulkan` | https://github.com/KhronosGroup/Vulkan-Headers | Default branch |
| `include/spirv` | https://github.com/KhronosGroup/SPIRV-Headers.git | Default branch |
| `subprojects/libdisplay-info` | https://github.com/doitsujin/libdisplay-info.git | `dxvk` |
| `subprojects/dxbc-spirv` | https://github.com/doitsujin/dxbc-spirv.git | Default branch |

Initialise with `git submodule update --init --recursive`. Without them, `meson setup` fails at `subproject('dxbc-spirv')` and at the Vulkan and SPIRV header checks in `meson.build`.

## Environment Configuration

**Required env vars (runtime):**

- None are strictly required at runtime. `package-release.sh` sets `WINEARCH` and `WINEPREFIX` during its build step.

**Optional env vars (runtime):**

- `DXVK_CONFIG`, `DXVK_CONFIG_FILE`: config override.
- `DXVK_HUD`, `DXVK_LOG_PATH`, `DXVK_LOG_LEVEL`: diagnostics.
- `DXVK_SHADER_CACHE`, `DXVK_SHADER_CACHE_PATH`, `DXVK_SHADER_DUMP_PATH`: shader cache.
- `DXVK_FILTER_DEVICE_NAME`, `DXVK_FILTER_DEVICE_UUID`: GPU selection.
- `DXVK_WSI_DRIVER`: WSI backend selection.
- `DXVK_HDR`, `DXVK_NO_VR`, `DXVK_ENABLE_NVAPI`: feature toggles.
- `VK_INSTANCE_LAYERS`: Vulkan layer injection (read by the loader).

**Build-time env vars:**

- `CC`, `CXX` (read by `package-native.sh`).
- `VERSION_NAME`, `PATH` (set by `artifacts.yml`).
- `WINEARCH`, `WINEPREFIX` (set by `package-release.sh` for each build step).

**Secrets location:**

- No secrets are used in the source tree or CI. The workflows use only public, unauthenticated downloads.
- Not applicable: no `.env`, credentials, or keystore files were found. Forbidden file patterns (`.env`, `*.pem`, `*.key`, etc.) were not opened.

---

_Integration audit: 2026-12-20_
