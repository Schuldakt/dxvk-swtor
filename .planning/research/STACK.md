# Technology Stack

**Project:** SWTOR DXVK fork (DXVK 3.2.1, D3D9 front end)
**Researched:** 2026-12-20
**Scope:** Build toolchain, measurement, profiling and diagnosis tooling. DXVK's own runtime stack is in `.planning/codebase/STACK.md` and is not repeated here.
**Method note:** `foundry-tools` was not on PATH, so the research-plan and cache seams were not used. Tree facts come from reading files in this repo. External facts come from WebSearch and WebFetch. Confidence tags are my own judgment, using the source hierarchy: tree file = HIGH, official release page = HIGH/MEDIUM, search snippet or mirror = MEDIUM, inference = LOW.

## Verdict on WSL2 + MinGW-w64

Workable. Nothing in the tree blocks it. The tree has, however, five concrete traps that FORK-PLAN.md Phase 1 does not mention (see "Phase 1 corrections"). Two of them will stop the first build attempt:

1. The `.sh` files in the Windows checkout have CRLF line endings, and `core.autocrlf=true` is set. `package-release.sh` fails under WSL bash with `\r` errors.
2. The submodules are empty. `include/vulkan`, `include/spirv`, `subprojects/dxbc-spirv` and `subprojects/libdisplay-info` contain nothing, so `meson setup` fails.

The WSL distro already exists (Ubuntu 26.04.1, WSL2), but no build tools are installed in it yet (verified: `meson`, `g++-mingw`, `glslang` all missing).

## Recommended Stack

### Build toolchain (WSL2 Ubuntu 26.04)

| Technology | Version | Purpose | Why | Confidence |
| ---------- | ------- | ------- | --- | ---------- |
| Ubuntu on WSL2 | 26.04.1 (already installed) | Build host | Already present. Its apt candidates all clear the tree's minimums by a wide margin. | HIGH |
| `g++-mingw-w64-x86-64-posix` + `gcc-mingw-w64-x86-64-posix` | 13.2.0 (apt candidate) | Cross compiler for `x64/d3d9.dll` | `meson.build` sets `cpp_std=c++17`, and gcc 13 handles it. Upstream release builds use mingw GCC, so this is the closest match to the official DLL you compare against. The posix thread model is mandatory (README "Build troubleshooting"). | HIGH |
| `mingw-w64` (headers/CRT) | 13.0.0 (apt candidate) | Windows headers and CRT | README requires >= 10.0. | HIGH |
| `meson` | 1.10.1 (apt candidate) | Build system | The tree's own floor is `>= 0.58` (`meson.build` line 1). 1.10.1 is far above it. Re-check `meson_version` in the subprojects after submodule init. They are empty now, so I could not verify them. | HIGH (tree), LOW (subprojects) |
| `ninja-build` | 1.13.2 (apt candidate) | Meson backend | Standard. | HIGH |
| `glslang-tools` | 16.2.0 (apt candidate) | Compiles the built-in GLSL shaders (`src/dxvk/shaders`, `src/d3d9/shaders`) | `meson.build` calls `find_program('glslang','glslangValidator')` with `--target-env vulkan1.3` and `--depfile`. The shaders use `GL_EXT_spirv_intrinsics`, `GL_EXT_buffer_reference2`, `GL_EXT_subgroup_uniform_control_flow` and `GL_EXT_null_initializer`. No minimum version is stated in the tree. I infer that anything before about glslang 14 is risky, but 16.2.0 makes this moot. | HIGH (available), LOW (inferred floor) |
| `hwdata` | apt candidate | PNP id database for `libdisplay-info` | `meson.build` builds libdisplay-info with `pnp-ids=auto`. Upstream CI installs `hwdata` explicitly (`.github/workflows/artifacts.yml`). FORK-PLAN's package list omits it. | MEDIUM |
| `git`, `python3`, `pkg-config` | apt | `vcs_tag`, Meson runtime | `version.h` is generated with `git describe --dirty=+`. | HIGH |

Exact install line:

```bash
sudo apt install -y meson ninja-build glslang-tools hwdata git python3 pkg-config \
  mingw-w64 gcc-mingw-w64-x86-64-posix g++-mingw-w64-x86-64-posix
# Select the posix variant, then verify. The output must say "Thread model: posix".
sudo update-alternatives --config x86_64-w64-mingw32-gcc
sudo update-alternatives --config x86_64-w64-mingw32-g++
x86_64-w64-mingw32-g++ -v 2>&1 | grep -i "thread model"
```

Skip the `i686-*` packages. SWTOR is 64-bit, and the plan only needs `x64/d3d9.dll`.

### Source layout

| Decision | Recommendation | Why |
| -------- | -------------- | --- |
| Where to build | Clone into WSL's ext4 filesystem (`~/dxvk-swtor-build`), not `/mnt/c/...`. | Builds on `/mnt/c` are slow because of 9p I/O. The CRLF problem disappears, because a WSL-side checkout is LF. |
| Relationship to the Windows repo | Treat the WSL clone as a build mirror. Run `git clone /mnt/c/Users/Schuldakt/Documents/dxvk-swtor ~/dxvk-swtor-build`, then `git pull` from the Windows repo before each build. Edit only on the Windows side. | Keeps `.planning/`, the agent tooling and `swtor` branch history in one place. |
| If the build must run from `/mnt/c` | Add a `.gitattributes` with `*.sh text eol=lf`, or set `core.autocrlf=input` and re-checkout. | The script is currently CRLF (`git ls-files --eol`: `i/lf w/crlf`). |
| Submodules | `git submodule update --init --recursive` in the build clone. | All four submodule dirs are empty. This needs network access to GitHub for the clone only. |
| Version string | `git tag v3.2.1-swtor.0` on the fork's base commit, locally. | `git describe` currently fails with "No names found" (there are no tags). `vcs_tag` then falls back to the bare version `3.2.1`. A local tag makes `DXVK_HUD=version` and the log header show which build is running, which matters when comparing against the official DLL. |

### Build commands (corrected)

Release build, 64-bit only, matches the official packaging path:

```bash
./package-release.sh 3.2.1-swtor ~/out --no-package --64-only --dev-build
# DLL: ~/out/dxvk-3.2.1-swtor/x64/d3d9.dll  (also builds d3d8/d3d10core/d3d11/dxgi; ignore them)
```

`--dev-build` keeps the build dir and skips `--strip`, so later rebuilds are `cd ~/out/dxvk-3.2.1-swtor/build.win64 && meson install --skip-subprojects`. That is a real iteration loop.

For a faster D3D9-only loop, set up manually. The meson options `enable_d3d8/10/11` and `enable_dxgi` exist, but `d3d9` needs `dxgi`'s sources only at link time on Windows, so test `-Denable_d3d8=false -Denable_d3d10=false -Denable_d3d11=false` first and keep `enable_dxgi=true`. Compile-time savings are likely, but I did not verify that the combination links. LOW.

Debug-symbol build. `package-release.sh` cannot make this, because it hard-codes `--buildtype release`:

```bash
meson setup --cross-file build-win64.txt --buildtype debugoptimized \
  --prefix ~/out/dbg --bindir x64 --libdir x64 -Db_ndebug=if-release -Dbuild_id=true ~/out/build.dbg
cd ~/out/build.dbg && meson install --skip-subprojects
```

What `debugoptimized` changes in this tree (all from `meson.build`):
- `get_option('debug')` is true, so `-gdwarf-4` is added. The comment says Wine's backtraces only work with DWARF 4.
- `--disable-long-section-names` is *not* applied, so the `.debug_*` sections survive in the PE. That is required for `cv2pdb` and `addr2line`.
- glslang gets `-gVS`.
- `-Dbuild_id=true` adds `-Wl,--build-id`. It is optional but cheap and helps match symbols to the DLL.

### Measurement stack (Windows host)

| Technology | Version | Purpose | Why | Confidence |
| ---------- | ------- | ------- | --- | ---------- |
| PresentMon (CLI) | 2.6.1 (GitHub release, Dec; 2.5.0 was pulled, use 2.5.1 or later) | Scripted, repeatable frame-time capture for configs A/B/C and every milestone check | A fixed CLI invocation (process name, 60 s timer, CSV out) removes operator variance between captures. | MEDIUM |
| CapFrameX | 1.9.1 stable (1.9.2 beta bundles PresentMon 2.6.1) | Analysis and comparison of captures: average fps, 1% and 0.1% lows, frame-time graphs, A/B overlay | It has a purpose-built compare view. Use it either to capture directly, via hotkey, or to analyse PresentMon CSVs. | MEDIUM |
| `DXVK_HUD=fps,frametimes,compiler,pipelines,version,devinfo` | built in | Live view; confirms DXVK is active and which build | `compiler` is the key stutter-attribution signal (README "Graphics Pipeline Library"). `version` plus the local git tag proves the DLL under test is the intended one. | HIGH |
| `DXVK_LOG_LEVEL=info` (the default) | built in | Log written next to the exe as `swtor_d3d9.log` | The default is already `info` (`log.cpp`: `getMinLogLevel` falls back to `Info`). The log is written beside the exe on Windows. You do not need a debug build for this. | HIGH |
| Windows Performance Toolkit (WPR/WPA) | already installed (`C:\Program Files (x86)\Windows Kits\10\Windows Performance Toolkit` is on PATH) | CPU sampling plus context-switch/thread timeline | Already on the machine. It is the right tool for "where does the main thread's time go while a spike happens", and it needs no code changes. WPA only resolves PDB symbols. | HIGH |
| RenderDoc | 1.45 (SourceForge mirror, 2026-07-02; renderdoc.org may lag) | Frame capture of DXVK's Vulkan output for the Phase 2 frame map | RenderDoc has no D3D9 support, but it captures the Vulkan calls DXVK emits. | MEDIUM |
| Vulkan SDK | 1.4.350.0 (already installed, `C:\VulkanSDK\1.4.350.0`) | Validation layer, `vulkaninfo`, `vkconfig` | `DXVK_DEBUG=validation` plus `VK_INSTANCE_LAYERS=VK_LAYER_KHRONOS_validation` per README. Use it on the debug build only, never in measured runs. | HIGH |

### CPU profiling of a MinGW-built DLL: DWARF vs PDB

The tree emits DWARF-4 inside the PE, not PDB (`meson.build`: PDB/`/Z7` is MSVC-only). The Windows tools differ in what they can read:

| Tool | Reads DWARF-in-PE from MinGW? | Reads PDB? | Note |
| ---- | ----------------------------- | ---------- | ---- |
| WPA / WPR | No | Yes | HIGH. WPA symbol loading is PDB-only. |
| Superluminal | Not confirmed. Its docs only show PDB flows. | Yes | LOW. Treat it as PDB-only until you test one capture. |
| Visual Studio profiler, WinDbg | No (WinDbg has limited DWARF support aimed at Linux targets) | Yes | MEDIUM |
| Intel VTune | Historically no for PE | Yes | MEDIUM. Current docs describe PDB on Windows. |
| `x86_64-w64-mingw32-addr2line` (WSL) | Yes | n/a | HIGH. Works on the debug DLL directly. |

Recommended approach, in order. Spike #1 first, because it decides everything else:

1. **Zero-tooling fallback: WPA samples plus `addr2line`.** Record with WPR (CPU sampling, plus the "Generic events"/ThreadPriority-free profile; fixed duration), open in WPA, and filter to `d3d9.dll`. Unsymbolised frames show as `d3d9.dll+0xRVA`. Resolve in WSL with the matching debug DLL:
   `x86_64-w64-mingw32-addr2line -e d3d9.dll -f -C -p 0x<ImageBase+RVA>`
   Get `ImageBase` from `x86_64-w64-mingw32-objdump -p d3d9.dll | grep ImageBase`. This is clunky for a full flame graph but answers the one question that matters: which DXVK function dominates the spikes. Confidence: HIGH that it works, because it needs only binutils.
2. **PDB via `cv2pdb`.** Run `cv2pdb64.exe` on the debug DLL to produce a CodeView-bearing DLL and a PDB. Latest is 0.54 (22 Aug), which has DWARF 5 and GNU CFA fixes. It finds `mspdb140.dll` through `vswhere`, and Visual Studio 18 is installed on this machine, so that dependency is satisfied. `meson.build` already keeps DWARF-4 and the long section names in debug builds, which is what it reads. Risk: DXVK is a template-heavy C++ DLL, and `cv2pdb` has a history of choking on very large debug info (0.52 "clipped" an over-64 kB struct fix). Treat as MEDIUM-LOW until one conversion succeeds. Profile the *converted* DLL. Do not ship it.
3. **Native PDB via clang: `llvm-mingw` (fallback if cv2pdb fails).** Compile with `-g -gcodeview` and link with `-Wl,--pdb=`. `meson.build` already tolerates clang-style arguments through `get_supported_arguments`, and upstream CI already builds ARM64X with llvm-mingw, tag `20260908` (`artifacts.yml`). Current llvm-mingw is `20261215` (LLVM 23.1.8). Caveats: x86_64 clang is not in upstream CI. `-static-libstdc++` assumes libstdc++, and llvm-mingw defaults to libc++, so the link args are filtered out as unsupported. Behaviour differs from the official GCC DLL, so never use this build for A/B performance numbers. LOW-MEDIUM. Use it only for symbolised profiling.
4. Superluminal. Do not buy or set it up for this. Revisit only if (2) or (3) produces a PDB and WPA proves too clumsy.

Rule that follows from this: the build used for *performance numbers* must be the GCC release build. Symbolised builds are for attribution only, and a spike seen in one should be re-measured in the other.

### RenderDoc with D3D9 launched through a launcher

| Item | Recommendation | Confidence |
| ---- | -------------- | ---------- |
| How to attach | Use Launch Application with "Capture Child Processes" enabled (off by default). Point it at the launcher. The child `swtor.exe` that creates the Vulkan swapchain appears in the Child Processes list. Open that connection and capture. Fallback from the plan: launch `swtor.exe` directly with the launcher's arguments. | MEDIUM |
| Why Vulkan works with D3D9 | DXVK creates its `VkInstance` through `vulkan-1.dll`, so RenderDoc's implicit Vulkan layer, registered by its installer, sees it. RenderDoc does not need to understand D3D9. | MEDIUM |
| Names in the capture | Set `DXVK_DEBUG=capture` (or `ENABLE_VULKAN_RENDERDOC_CAPTURE=1`). That sets `DxvkDebugFlag::Capture` and gives named objects and render-pass labels (`dxvk_instance.cpp`). | HIGH |
| `DXVK_CAPTURE_FRAMES=first[:count]` | Parsed in `dxvk_context.cpp`. It only inserts a `capture-marker,begin_capture` debug label, which is the Mesa-style capture convention, not a RenderDoc API call. Do not rely on it to trigger RenderDoc. Use RenderDoc's hotkey or "Capture after N seconds". | MEDIUM |
| Descriptor model under capture | Force the legacy path for capture runs: `DXVK_CONFIG="dxvk.enableDescriptorHeap = False; dxvk.enableDescriptorBuffer = False"`. RenderDoc strips extensions it does not know, so DXVK should fall back automatically, but forcing it removes the uncertainty. I did not verify RenderDoc 1.45's coverage of `VK_EXT_descriptor_heap`. The fallback changes pipeline-creation behaviour, so never compare perf across a capture run. | LOW-MEDIUM |
| Overhead | `DXVK_DEBUG` and RenderDoc both add overhead, and DXVK logs "Debug Utils are enabled. May affect performance." Captures are for structure, never for timing. | HIGH |
| Alternative | NVIDIA Nsight Graphics for Vulkan frame debugging and GPU trace, if RenderDoc fails on the launcher. Not researched in depth. | LOW |

### DXVK's built-in diagnostics: what each one is for, and the traps

| Facility | Use | Trap | Confidence |
| -------- | --- | ---- | ---------- |
| `DXVK_HUD` | `fps,frametimes` for live smoothness. `compiler` and `pipelines` for compile-stutter attribution. `drawcalls`, `cs`, `samplers`, `swvp` (D3D9 only) for a cheap classifier sanity check. `full` enables everything. | The HUD is drawn by DXVK. Keep it off during PresentMon A/B runs, or use it identically on all DXVK runs. | HIGH |
| `DXVK_SHADER_DUMP_PATH=<dir>` | Writes `<stage>_<hash>.sm3_dxbc` (raw D3D9 bytecode) and `.spv` per shader. The name is `DxvkShaderHash::toString()`. This is the stable material ID for the frame map. | Setting it disables the on-disk shader cache. `dxvk_device.cpp` line 39 only creates the cache if the dump path is empty. A run with dumping on is therefore *not* representative of stutter behaviour. Do dump runs and measurement runs separately. | HIGH |
| Internal shader cache (`DXVK_SHADER_CACHE`, `DXVK_SHADER_CACHE_PATH`; default `%LOCALAPPDATA%\dxvk`) | Persists compiled shaders between sessions. | This is new in 3.x, and the plan does not mention it. It decides whether "first pass" in the stutter diagnosis is truly first-pass. For cold-cache runs, point `DXVK_SHADER_CACHE_PATH` at an empty directory each time (or use `DXVK_SHADER_CACHE=0`). For warm runs, reuse a populated one. Record which mode every capture used. Graphics pipeline libraries also keep their own driver-side cache; the NVIDIA shader cache survives too. Clearing it is a separate step. | HIGH (cache exists), MEDIUM (driver cache interaction) |
| `DXVK_LOG_LEVEL`, `DXVK_LOG_PATH` | `info` is the default. `debug` or `trace` for diagnosis. `DXVK_LOG_PATH=none` disables the file. | Verbose levels slow the main thread. Use them only in diagnosis runs. | HIGH |
| `DXVK_DEBUG=capture\|markers\|hang\|validation` | `hang` logs failing commands on device loss. `markers` forwards app-supplied debug markers. `validation` needs the Vulkan SDK layer. | Adds overhead and some games break under it. Never in measured runs. | HIGH |
| `DXVK_CONFIG="k = v; k2 = v2"` and `DXVK_CONFIG_FILE` | Per-run overrides without editing `dxvk.conf`. Ideal for the A/B/C matrix and for re-adding config lines one at a time. | On Windows launched from a launcher, environment variables must be set where the process inherits them (system or user env, or a wrapper). `dxvk.conf` next to the exe is simpler for repeatability. | HIGH |

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
| -------- | ----------- | ----------- | ------- |
| Compiler for numbers | mingw GCC 13 (posix) | llvm-mingw clang | Not what upstream ships for x86_64, so it is not comparable with the official DLL. Fine for symbolised profiling builds. |
| Symbolising | WPA + addr2line, then cv2pdb | Superluminal | PDB-only as far as I could confirm. It needs a PDB pipeline first, so it adds cost without removing the DWARF problem. |
| Frame-time tool | CapFrameX 1.9.1 + PresentMon CLI | Nvidia FrameView, OCAT | Not researched. CapFrameX gives the compare view and percentile definitions you need, and it bundles PresentMon. |
| Debugger | Logs, HUD, addr2line, WPA | Stepping debugger on the DWARF DLL | The project constraint already says debugging is through logs and profilers. llvm-mingw ships lldb, and the VS Code CodeLLDB extension is already on PATH, so DWARF-in-PE stepping is feasible later. LOW. Not worth planning for. |
| Build location | WSL ext4 clone | `/mnt/c` directly | CRLF scripts and slow 9p I/O. |
| Heavy instrumentation | Hand-rolled `QueryPerformanceCounter` scoped timer in a new file, only if the profile cannot answer "does the classifier cost CPU" | Tracy profiler | Tracy adds a dependency and diff lines in upstream files, which breaks the small-diff, rebase-in-an-hour constraint. The 10% 1%-low rule can be checked with PresentMon alone. |

## Phase 1 corrections to FORK-PLAN.md

| FORK-PLAN.md says | Reality in this tree | Action |
| ----------------- | -------------------- | ------ |
| Check out `v3.0` tag; clone with `--recursive` | The tree is already 3.2.1 on branch `swtor`, with no tags, and its submodules are empty. | Build from the existing tree. Run `git submodule update --init --recursive`. Add a local tag. Read "3.0" as "3.2.1" everywhere, including the official comparison DLL. |
| Packages: `meson`, `ninja-build`, `glslang-tools`, `mingw-w64`, `git` | Also needs the posix-variant g++/gcc packages explicitly selected via `update-alternatives`, and `hwdata`. | Use the install line above. |
| Run `package-release.sh` for a release build | The script is CRLF in the Windows checkout, and it needs `<version> <destdir>` arguments. `--64-only` skips the 32-bit build, and `--dev-build` keeps the build dir. | Use the commands above. Build in the WSL clone. |
| "Debug build: second build with `--buildtype=debugoptimized`" | `package-release.sh` hard-codes `--buildtype release`. `--dev-build` does not add symbols. | Run `meson setup ... --buildtype debugoptimized` manually (see above). |
| "`DXVK_LOG_LEVEL=info` so `swtor_d3d9.log` is written. This build is for Phase 2 and development only." | `info` is the default level, and the log file is written next to the exe in any build. The debug build is not needed for logging. Its value is symbols for profiling. | Use the release build for logs. Use the debug build for profiling only. |
| "Verify: results should match configuration B within noise" | Official 3.2.1 DLLs are built by upstream's CI with a different mingw version. They will not be bit-identical, and descriptor-model choice depends on the driver. | Compare behaviour, not hashes. Confirm with `DXVK_HUD=devinfo,version`, and check that the log's "binding model" line (`logBindingModel`) matches between official and self-built DLLs. |
| "Open question: native MSVC build for Visual Studio stepping" | Already decided as MinGW. MSVC would give native PDBs, and VS 18 is installed, but upstream CI treats MSVC as compile-only. | Closed. Use cv2pdb or llvm-mingw for symbols instead. |
| Stutter diagnosis: "first pass vs second pass without restarting" | There is now a persistent on-disk DXVK shader cache and a driver cache. A second launch is not cold. | Define cold and warm runs by cache state (see Traps). Record which one each capture used. |
| Phase 0: "NVIDIA driver 595.84 or newer so DXVK uses descriptor heaps" | The codebase map notes descriptor heaps are force-disabled on Blackwell in this tree (`dxvk_device_info.cpp`). `dxvk.enableDescriptorHeap = True` overrides it. | Confirm GPU generation. If it is a 50-series card, record the descriptor model in the baseline, since it changes CPU cost. |
| `DXVK_SHADER_DUMP_PATH` "writes every shader DXVK compiles to disk, named by hash" | True, but it also disables the shader cache. Output is `.sm3_dxbc` (raw bytecode) and `.spv`. | Dump in dedicated runs only. |

## Installation

```bash
# One-time, in WSL (Ubuntu 26.04)
sudo apt update
sudo apt install -y meson ninja-build glslang-tools hwdata git python3 pkg-config \
  mingw-w64 gcc-mingw-w64-x86-64-posix g++-mingw-w64-x86-64-posix
sudo update-alternatives --config x86_64-w64-mingw32-gcc   # choose *-posix
sudo update-alternatives --config x86_64-w64-mingw32-g++   # choose *-posix

# Build mirror
git clone /mnt/c/Users/Schuldakt/Documents/dxvk-swtor ~/dxvk-swtor-build
cd ~/dxvk-swtor-build && git checkout swtor && git submodule update --init --recursive
git tag v3.2.1-swtor.0   # local only, so `git describe` works

# Release (GCC) build for performance numbers
./package-release.sh 3.2.1-swtor ~/out --no-package --64-only --dev-build
cp ~/out/dxvk-3.2.1-swtor/x64/d3d9.dll /mnt/c/<swtor>/retailclient/d3d9.dll
```

```powershell
# Windows host: measurement and symbols
winget install CapFrameX            # verify the package id first; or download from the project
# PresentMon 2.6.1: download PresentMon-<ver>-x64.exe from the GameTechDev/PresentMon release page
# RenderDoc 1.45: install, then enable "Capture Child Processes" in the launch dialog
# cv2pdb 0.54: download cv2pdb zip from rainers/cv2pdb releases (needs Visual Studio installed)
```

## What NOT to use

| Tool | Why |
| ---- | --- |
| `/mnt/c` as the build root | CRLF breaks `package-release.sh`. 9p I/O makes full builds slow. |
| The `win32` thread-model mingw variant | README documents the `std::cv_status` and threading errors it produces. |
| The 32-bit build (`build-win32.txt`, `i686-*`) | SWTOR is 64-bit. It doubles build time and adds `-mpreferred-stack-boundary=2` risk for nothing. |
| `package-release.sh` for the debug build | Hard-coded to `release`. |
| Any `DXVK_DEBUG` mode, `DXVK_SHADER_DUMP_PATH`, RenderDoc or the validation layer during measured runs | Each changes timing or disables the shader cache. |
| Unsymbolised flame graphs from stripped release DLLs | The release path (`--strip`) removes symbols. Use the debug build or `--dev-build` plus a separate `.debug` copy. |
| Comparing numbers across different frame-time tools | Percentile and "1% low" definitions differ between tools. Fix one tool and one metric definition. |
| PresentMon 2.5.0 | The release was pulled. Use 2.5.1 or later. |
| Assuming Superluminal reads MinGW DWARF | Not confirmed. |
| Tracy or other in-tree profiler hooks | They enlarge the diff against upstream. |

## Open items for the roadmap

- Confirm during Phase 1 that PresentMon tracks DXVK's Vulkan swapchain on this driver and reports a sensible `PresentRuntime`. I could not verify it. If it does not, use CapFrameX's capture path or `DXVK_HUD=frametimes` for DXVK runs, and check that native DX9 and DXVK frame times are measured at the same point in the pipeline. LOW.
- Subproject `meson_version` and glslang floors cannot be checked until submodules are initialised.
- Whether `-Denable_d3d8/10/11=false` still links with D3D9 only.
- Whether the SWTOR launcher or patcher overwrites or removes a custom `d3d9.dll` on repair. Not researched. Keep a copy.
- RenderDoc 1.45's behaviour with `VK_EXT_descriptor_heap`. Test with the legacy fallback forced.

## Sources

- Tree (HIGH): `meson.build`, `meson_options.txt`, `package-release.sh`, `build-win64.txt`, `build-arm64x.txt`, `README.md`, `dxvk.conf`, `src/dxvk/dxvk_instance.cpp`, `src/dxvk/dxvk_device.cpp`, `src/dxvk/dxvk_context.cpp`, `src/dxvk/dxvk_shader_ir.cpp`, `src/d3d9/d3d9_shader.cpp`, `src/util/log/log.cpp`, `.github/workflows/artifacts.yml` (via `.planning/codebase/STACK.md`), `.gitmodules`, `git ls-files --eol`, and `apt-cache policy` output from the WSL distro.
- [PresentMon releases](https://github.com/GameTechDev/PresentMon/releases) (MEDIUM; the page omits years)
- [CapFrameX releases](https://github.com/CXWorld/CapFrameX/releases/) and [1.9.2 beta notes](https://newreleases.io/project/github/CXWorld/CapFrameX/release/v1.9.2_beta) (MEDIUM)
- [llvm-mingw releases](https://github.com/mstorsjo/llvm-mingw/releases) (MEDIUM) and the llvm-mingw README guidance on `-gcodeview` and `-Wl,--pdb=` (MEDIUM, via search summary)
- [cv2pdb releases](https://github.com/rainers/cv2pdb/releases) (MEDIUM)
- [Superluminal documentation](https://superluminal.eu/docs/documentation.html) (LOW for DWARF: the relevant sections were truncated)
- [RenderDoc capture dialog docs](https://renderdoc.org/docs/window/capture_attach.html) and [RenderDoc Vulkan support](https://renderdoc.org/docs/behind_scenes/vulkan_support.html) (MEDIUM); the RenderDoc 1.45 date is from a [SourceForge mirror listing](https://sourceforge.net/projects/renderdoc.mirror/files/v1.45/) (MEDIUM)
- [Intel VTune on MinGW/DWARF discussion](https://community.intel.com/t5/Analyzers/MinGW-exes-with-DWARF-debug-info-quot-cannot-locate-debugging/m-p/1143416) (LOW, dated)
