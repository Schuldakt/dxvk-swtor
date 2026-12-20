# Codebase Structure

**Analysis Date:** 2026-12-20

## Directory Layout

```text
dxvk-swtor/
├── .github/                  # CI workflows (Windows test build, artifacts), issue/PR templates
├── include/                  # Vendored headers (submodules + native Windows shims)
│   ├── native/               # Non-Windows shims: windows/, directx/, wsi/ headers
│   ├── vulkan/               # Vulkan-Headers submodule
│   ├── spirv/                # SPIRV-Headers submodule
│   └── openvr/               # openvr.hpp (single header) + LICENSE
├── src/                      # All implementation (C++ and some C)
│   ├── dxvk/                 # DXVK runtime core (Vulkan device, context, pipelines, presenter)
│   │   ├── hud/              # On-screen HUD + hud/shaders/
│   │   └── shaders/          # Present, cursor, mipgen, dummy shaders (GLSL / .frag/.vert/.comp)
│   ├── d3d9/                 # Direct3D 9 front-end (primary SWTOR path)
│   │   └── shaders/          # Format converters (*.comp), fixed-function GLSL
│   ├── d3d8/                 # Direct3D 8 front-end (bridges to d3d9)
│   ├── d3d10/                # Direct3D 10 front-end (wraps d3d11)
│   ├── d3d11/                # Direct3D 11 front-end, incl. d3d11_cuda, d3d11_on_12, d3d11_video
│   │   └── shaders/          # D3D11-side GLSL/shader sources
│   ├── dxgi/                 # DXGI factory, adapter, output, swapchain
│   ├── util/                 # Shared utilities (com/, config/, log/, rc/, sha1/, sync/, util_*.h)
│   ├── spirv/                # SPIR-V code buffer and instruction helpers
│   ├── vulkan/               # Vulkan loader, name tables, vulkan_util.h
│   ├── wsi/                  # Window-system integration
│   │   ├── win32/            # Windows WSI
│   │   ├── sdl2/ sdl3/ glfw/ xcb/ wayland/   # Native (non-Windows) WSI backends
│   ├── meson.build           # Subdirectory orchestration + enable_* gates
│   └── (per-module meson.build in each directory above)
├── subprojects/              # Git submodules: dxbc-spirv, libdisplay-info
├── AGENTS.md                 # Contributor/agent rules for upstream-facing work
├── FORK-PLAN.md              # SWTOR fork development plan (untracked)
├── README.md                 # Upstream readme
├── RELEASE                   # Version string file
├── VP_DXVK_requirements.json # Requirements manifest
├── buildenv.h.in             # Template for generated buildenv.h
├── version.h.in              # Template for generated version.h (git describe)
├── dxvk.conf                 # Default runtime configuration (documents all keys)
├── meson.build               # Top-level build definition (project 'dxvk', version 3.2.1)
├── meson_options.txt         # enable_dxgi/d3d8/d3d9/d3d10/d3d11, native_* WSI features
├── build-win32.txt           # Meson cross file: 32-bit Windows (MinGW)
├── build-win64.txt           # Meson cross file: 64-bit Windows (MinGW)
├── build-arm64x.txt          # Meson cross file: ARM64X
├── package-release.sh        # Release packaging script
├── package-native.sh         # Native (Linux) packaging script
├── .gitmodules               # Submodule definitions
└── LICENSE
```

## Directory Purposes

**`src/dxvk/`:**

- Purpose: Vulkan runtime shared by all Direct3D front-ends.
- Contains: Headers and sources, one class family per file (`dxvk_<name>.{h,cpp}`). Sources are listed in `src/dxvk/meson.build` (`dxvk_src`).
- Key files: `src/dxvk/dxvk_device.h`, `src/dxvk/dxvk_context.h`, `src/dxvk/dxvk_cs.h`, `src/dxvk/dxvk_options.h`, `src/dxvk/dxvk_pipemanager.h`, `src/dxvk/dxvk_presenter.h`, `src/dxvk/dxvk_shader_ir.h`.

**`src/dxvk/hud/`:**

- Purpose: HUD rendering (`DXVK_HUD`).
- Contains: `dxvk_hud*.{h,cpp}`, `dxvk_hud_font.*`, and HUD shaders under `hud/shaders/`.
- Key files: `src/dxvk/hud/dxvk_hud.h`, `src/dxvk/hud/dxvk_hud_renderer.h`.

**`src/d3d9/`:**

- Purpose: Direct3D 9 / 9Ex implementation. The SWTOR path.
- Contains: 96 tracked files. Sources listed in `src/d3d9/meson.build` (`d3d9_src`). Export list: `src/d3d9/d3d9.def` (Windows) and `src/d3d9/d3d9.sym` (Linux).
- Key files: `src/d3d9/d3d9_main.cpp` (exports), `src/d3d9/d3d9_interface.*`, `src/d3d9/d3d9_device.*`, `src/d3d9/d3d9_options.*`, `src/d3d9/d3d9_swapchain.*`, `src/d3d9/d3d9_bridge.*`, `src/d3d9/d3d9_fixed_function.*`, `src/d3d9/d3d9_swvp_emu.*`.
- Resource files: `src/d3d9/version.rc`.

**`src/d3d9/shaders/`:**

- Purpose: GLSL/compute shaders for format conversion and fixed-function pipelines.
- Contains: `d3d9_convert_*.comp` (YUV, NV12, YV12, packed formats), `d3d9_fixed_function_{vert,frag}.*`, `d3d9_fixed_function_common.glsl`, `d3d9_convert_common.h`.

**`src/d3d8/`:**

- Purpose: Direct3D 8 front-end, compiled with `DXVK_D3D9_NAMESPACE`.
- Contains: `d3d8_*.{h,cpp}`, `d3d8.def`, `d3d8.sym`, `version.rc`.
- Key files: `src/d3d8/d3d8_main.cpp`, `src/d3d8/d3d8_device.*`, `src/d3d8/d3d8_include.h`.

**`src/d3d10/`:**

- Purpose: Direct3D 10 / 10.1 front-end layered over D3D11.
- Contains: `d3d10_*.{h,cpp}`, `d3d10core.def`, `d3d10core.sym`, `version10_core.rc`.
- Key files: `src/d3d10/d3d10_core.cpp`, `src/d3d10/d3d10_device.*`.

**`src/d3d11/`:**

- Purpose: Direct3D 11 front-end.
- Contains: 88 tracked files including contexts (`d3d11_context*.{h,cpp}`), view types (`d3d11_view_{srv,uav,rtv,dsv}.*`), state objects (`d3d11_state_object.*`), and extensions (`d3d11_cuda.*`, `d3d11_on_12.*`, `d3d11_video.*`, `d3d11_gdi.*`, `d3d11_interop.*`).
- Key files: `src/d3d11/d3d11_main.cpp`, `src/d3d11/d3d11_device.*`, `src/d3d11/d3d11_interfaces.h`, `src/d3d11/d3d11_options.*`, `src/d3d11/d3d11.def`.

**`src/dxgi/`:**

- Purpose: DXGI factory, adapters, outputs, swapchains used by D3D10/D3D11.
- Contains: `dxgi_*.{h,cpp}`, `dxgi.def`, `dxgi.sym`, `version.rc`.
- Key files: `src/dxgi/dxgi_main.cpp`, `src/dxgi/dxgi_factory.*`, `src/dxgi/dxgi_swapchain.*`, `src/dxgi/dxgi_interfaces.h`.

**`src/util/`:**

- Purpose: Cross-cutting helpers used by every module.
- Contains: Subdirectories `com/` (COM object, GUID, pointers, private data), `config/` (`Config`, `config.cpp`), `log/` (`Logger`), `rc/` (intrusive `Rc<T>`), `sha1/`, `sync/` (spinlocks, ticketlocks, recursive, signal), plus flat `util_*.h` helpers (`util_bit.h`, `util_flags.h`, `util_small_vector.h`, `util_lru.h`, `util_string.*`, `util_env.*`, `util_file.*`, `util_gdi.*`, `util_win32_compat.h`).
- Key files: `src/util/config/config.h`, `src/util/log/log.h`, `src/util/rc/util_rc_ptr.h`, `src/util/com/com_object.h`, `src/util/thread.h`.

**`src/spirv/`:**

- Purpose: SPIR-V emission utilities.
- Contains: `spirv_code_buffer.*`, `spirv_instruction.h`, `spirv_include.h`.

**`src/vulkan/`:**

- Purpose: Vulkan dynamic loading and name/string tables.
- Contains: `vulkan_loader.*`, `vulkan_names.*`, `vulkan_util.h`.

**`src/wsi/`:**

- Purpose: Presentation surfaces, monitors, EDID.
- Contains: Shared (`wsi_platform.*`, `wsi_window.h`, `wsi_monitor.h`, `wsi_edid.*`) plus per-backend directories `win32/`, `sdl2/`, `sdl3/`, `glfw/`, `xcb/`, `wayland/`.
- Key files: `src/wsi/win32/wsi_platform_win32.cpp`, `src/wsi/wsi_platform.h`.

**`include/native/`:**

- Purpose: Non-Windows compatibility headers (Windows ABI types, WSI native headers). Only added to include paths when `platform != 'windows'` (`meson.build`).
- Contains: `windows/` (`windows.h`, `ole2.h`, `unknwn.h`, `rpc.h`, etc.), `directx/` (submodule, `mingw-directx-headers`), `wsi/native_*.h`, and `meson.build`.

**`include/vulkan/`, `include/spirv/`:**

- Purpose: Vulkan and SPIR-V headers as submodules. `meson.build` adds `include/vulkan/include` and `include/spirv/include` if present; otherwise it falls back to system headers.

**`subprojects/`:**

- Purpose: Meson subprojects for `dxbc-spirv` (DXBC to SPIR-V, used by `src/dxvk/dxvk_shader_ir.h`) and `libdisplay-info` (EDID parsing, `dependency('libdisplay-info', fallback: ...)`).
- Generated: No. Committed: Submodule pointers only.

**`.github/`:**

- Purpose: CI and templates.
- Contains: `workflows/test-build-windows.yml` (builds on `windows-latest` with Meson and Visual Studio), `workflows/artifacts.yml`, `ISSUE_TEMPLATE/`, `PULL_REQUEST_TEMPLATE/`.

## Key File Locations

**Entry Points:**

- `src/d3d9/d3d9_main.cpp`: `Direct3DCreate9`, `Direct3DCreate9Ex`, `D3DPERF_*` exports.
- `src/d3d11/d3d11_main.cpp`: D3D11 exports.
- `src/dxgi/dxgi_main.cpp`: `CreateDXGIFactory*` exports.
- `src/d3d8/d3d8_main.cpp`: D3D8 exports.

**Public Headers / API:**

- `src/d3d9/d3d9_interface.h`, `src/d3d9/d3d9_device.h`: D3D9 implementation classes.
- `src/d3d9/d3d9_bridge.h`: D3D8 to D3D9 bridge interfaces.
- `src/d3d9/d3d9_interop.h`: Vulkan interop for D3D9 applications.
- `src/dxgi/dxgi_interfaces.h`, `src/d3d11/d3d11_interfaces.h`: DXGI and D3D11 interface lists.
- `include/openvr/openvr.hpp`: OpenVR header used by `src/dxvk/dxvk_openvr.*`.

**Core Logic:**

- `src/dxvk/dxvk_context.cpp`, `src/dxvk/dxvk_device.cpp`: Command recording and device management.
- `src/dxvk/dxvk_cs.cpp`: Command stream thread.
- `src/d3d9/d3d9_device.cpp`: D3D9 device implementation (largest file in the repo at 9357 lines).
- `src/d3d9/d3d9_swvp_emu.cpp`, `src/d3d9/d3d9_fixed_function.cpp`: Emulation layers.

**Configuration:**

- `dxvk.conf`: Default runtime configuration; documents `d3d9.*`, `d3d11.*`, `dxgi.*`, `dxvk.*` keys.
- `src/util/config/config.cpp`: Loads `DXVK_CONFIG_FILE` or `dxvk.conf`, applies `DXVK_CONFIG`.
- `src/dxvk/dxvk_options.{h,cpp}`, `src/d3d9/d3d9_options.{h,cpp}`: Typed option structs.

**Build / Toolchain:**

- `meson.build`: Top-level project, compiler flags, Windows/non-Windows link setup, GLSL compile generator.
- `src/meson.build`: Subdirectory order and `enable_*` dependency checks.
- `meson_options.txt`: Build options.
- `build-win64.txt`, `build-win32.txt`, `build-arm64x.txt`: Cross-compilation files.
- `src/<module>/meson.build`: Per-module source lists and `.def`/`.sym` wiring.

**Testing:**

- No unit test directory is tracked. The only test-like artifact is `.github/workflows/test-build-windows.yml`, which runs a build.

## Naming Conventions

**Files:**

- Headers: `.h` (no `.hpp` in `src/`; `openvr.hpp` is the only vendored `.hpp`).
- Sources: `.cpp`. Pure C only in `src/util/sha1/sha1.c`.
- Module prefix: every file in a front-end starts with its module name (`d3d9_`, `d3d11_`, `dxgi_`, `dxvk_`, `wsi_`, `util_`, `vulkan_`, `spirv_`).
- Per-feature suffixes: `*_device.{h,cpp}`, `*_interface.{h,cpp}`, `*_view_{srv,uav,rtv,dsv}.{h,cpp}`, `*_options.{h,cpp}`, `*_meta_{blit,clear,copy,mipgen,resolve}.{h,cpp}`.
- Shaders: `.vert`, `.frag`, `.comp` (GLSL source), `.glsl` (shared includes). Build output is generated as `<basename>.h` by `glsl_generator` in `meson.build`.
- Module definition files: `<api>.def` (Windows), `<api>.sym` (Linux version script).

**Header/source pairing:**

- `foo.h` pairs with `foo.cpp` (e.g. `src/dxvk/dxvk_context.h` ↔ `src/dxvk/dxvk_context.cpp`). Pure header-only helpers have no `.cpp` (`src/dxvk/dxvk_hash.h`, `src/util/util_bit.h`).

**Include guards / pragma:**

- `#pragma once` is used in most headers. Some use include guards instead, such as `src/util/util_lru.h`, `src/util/util_luid.h`, `src/util/util_ratio.h`, `src/d3d9/d3d9_names.h`, `src/util/sha1/sha1.h`, and the `*_funcs.h` WSI loader headers. Follow the style of the neighbouring file.

**Namespaces:**

- `namespace dxvk` for runtime and front-end code (`src/d3d9/d3d9_main.cpp`, `src/dxvk/*.h`). D3D9 public types live in `namespace d3d9` (`src/d3d9/d3d9_include.h`).
- Macros: `DXVK_D3D9_NAMESPACE` controls D3D8 namespace use (`src/d3d8/d3d8_include.h:81`).

**Classes:**

- `Dxvk*` for runtime types, `D3D9*` / `D3D11*` / `Dxgi*` for front-end types, `Wsi*` for WSI backends.

## Where to Add New Code

**New D3D9 feature (e.g. a rendering option, state handling):**

- Option key: add a typed member to `D3D9Options` in `src/d3d9/d3d9_options.h`, parse it in `src/d3d9/d3d9_options.cpp`, and document it in `dxvk.conf`.
- Logic: a new `src/d3d9/d3d9_<feature>.{h,cpp}` pair, following `d3d9_fixed_function.*` or `d3d9_swvp_emu.*`.
- Device hook: call into the new class from `src/d3d9/d3d9_device.cpp`. Add any dirty flag to `D3D9DeviceDirtyFlag` in `src/d3d9/d3d9_device.h`.
- Register the source: add the file to `d3d9_src` in `src/d3d9/meson.build`.
- Shaders: put GLSL in `src/d3d9/shaders/` and add it to `d3d9_shaders` in `src/d3d9/meson.build`.

**New runtime (DXVK) feature shared by all APIs:**

- Header and source: `src/dxvk/dxvk_<name>.{h,cpp}`.
- Register the source: add to `dxvk_src` in `src/dxvk/meson.build`. Add any new shaders to `dxvk_shaders` in the same file.
- Options: add to `DxvkOptions` in `src/dxvk/dxvk_options.h` and document in `dxvk.conf`.

**New HUD element:**

- `src/dxvk/hud/dxvk_hud_item.*` plus shader files in `src/dxvk/hud/shaders/`. Register in `src/dxvk/meson.build`.

**New Direct3D front-end method:**

- Modify the interface class in the front-end directory (e.g. `src/d3d11/d3d11_device.cpp`). Keep the COM signature in the matching `*_interfaces.h` file.

**New WSI backend:**

- `src/wsi/<backend>/wsi_platform_<backend>.{h,cpp}`, `wsi_window_<backend>.cpp`, `wsi_monitor_<backend>.cpp`. Gate with a `native_<backend>` option in `meson_options.txt` and a `-DDXVK_WSI_<BACKEND>` define in `meson.build`.

**New utility:**

- Header-only helpers: `src/util/util_<name>.h`. Compiled helpers: add `util_<name>.cpp` and list it in `src/util/meson.build`.

**New subproject or vendored header:**

- Submodule: add to `.gitmodules` and place under `subprojects/` (for Meson subprojects) or `include/` (for header trees).

**Tests:**

- No test tree exists. A new test target would go under `tests/` and be wired through a new `meson.build` `test()` call from the top-level `meson.build`.

## Include Path Strategy

**Style:**

- Quoted includes for project-local headers (`#include "d3d9_device.h"`, `#include "../dxvk/dxvk_device.h"`). Relative paths up the tree are common in front-ends (`"../dxvk/dxvk_instance.h"`, `"../util/config/config.h"`).
- Angle brackets for Vulkan, SPIR-V, and dxbc-spirv headers (`<vulkan/vulkan.h>`, `<spirv/unified1/spirv.hpp>`, `<dxbc/dxbc_api.h>`, `<ir/ir_builder.h>`).
- Front-end common header per API: `src/d3d9/d3d9_include.h`, `src/d3d11/d3d11_include.h`, `src/dxgi/dxgi_include.h`, `src/d3d8/d3d8_include.h`, `src/d3d10/d3d10_include.h`. Include these first in new front-end sources.

**Include directories (from `meson.build`):**

- `./include` (project root for shared includes)
- `./include/vulkan/include` and `./include/spirv/include` when the submodules are present
- Non-Windows only: `./include/native`, `./include/native/windows`, `./include/native/directx`

## Special Directories

**`include/native/`:**

- Purpose: Windows ABI shims for Linux builds.
- Generated: No. Committed: Yes (with `directx` as a submodule).

**`subprojects/`:**

- Purpose: Meson subprojects. `dxbc-spirv` and `libdisplay-info` are submodules.
- Generated: No. Committed: Submodule pointers.

**`.planning/`:**

- Purpose: Planning and codebase analysis output (this directory). Not part of the build.
- Generated: Yes (by mapping commands). Committed: Not tracked in git at present.

**Build output (`build/`, `build-*/`):**

- Not tracked. Generated by Meson. Excluded from analysis.

---

_Structure analysis: 2026-12-20_
