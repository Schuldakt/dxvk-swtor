<!-- refreshed: 2026-12-20 -->

# Architecture

**Analysis Date:** 2026-12-20

## System Overview

```text
┌──────────────────────────────────────────────────────────────────────────┐
│                  Game process (SWTOR, Windows)                           │
│          calls Direct3D 8 / 9 / 10 / 11 / DXGI entry points              │
└────────┬───────────────┬───────────────────┬────────────────┬────────────┘
         │               │                   │                │
┌────────▼─────┐ ┌───────▼───────┐ ┌─────────▼──────┐ ┌───────▼────────┐
│  D3D8 front  │ │  D3D9 front   │ │  D3D11 front   │ │  DXGI front    │
│ `src/d3d8/`  │ │ `src/d3d9/`   │ │ `src/d3d11/`   │ │ `src/dxgi/`    │
│ (bridges to  │ │ (primary path │ │ + D3D10 on top │ │ factory, swap  │
│  D3D9 via    │ │  for SWTOR)   │ │ `src/d3d10/`   │ │ chain, outputs │
│  bridge.h)   │ │               │ │                │ │                │
└──────┬───────┘ └───────┬───────┘ └────────┬───────┘ └───────┬────────┘
       └──────────┬──────┴──────────────────┴─────────────────┘
                  │  translate API state / commands to Vulkan
┌─────────────────▼────────────────────────────────────────────────────────┐
│                   DXVK core runtime  `src/dxvk/`                         │
│  DxvkDevice · DxvkContext · DxvkCsThread · DxvkPipelineManager          │
│  DxvkPresenter · DxvkShader · DxvkMemoryAllocator · DxvkHud             │
│  Options / config: `src/dxvk/dxvk_options.*`, `src/util/config/`        │
└──────┬───────────────────────────┬──────────────────────────┬────────────┘
       │ shader IR / SPIR-V        │ Vulkan calls              │ WSI
┌──────▼─────────────────┐ ┌───────▼──────────────────┐ ┌──────▼───────────┐
│ dxbc-spirv (subproject)│ │ Vulkan loader + headers  │ │ `src/wsi/` win32 │
│ `subprojects/dxbc-spirv│ │ `src/vulkan/`, `include/ │ │ (native: sdl2/3, │
│  ` via dxvk_shader_ir  │ │  vulkan/`                │ │  glfw, xcb, wayl)│
└────────────────────────┘ └──────────────────────────┘ └──────────────────┘
       Shared infrastructure everywhere: `src/util/` (COM, sync, logging,
       config, RC pointers, env), `src/spirv/` (SPIR-V code buffer)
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

**Overall:** Layered API translation. Each Direct3D front-end (D3D8, D3D9, D3D10, D3D11, DXGI) is a separate static module that implements COM interfaces and forwards work into one shared Vulkan runtime (`src/dxvk/`). Front-ends are compiled into separate DLLs; the runtime is a static library linked into each.

**Key Characteristics:**

- Each API front-end is an independent meson subdirectory (`src/d3d8/`, `src/d3d9/`, `src/d3d10/`, `src/d3d11/`, `src/dxgi/`) that builds its own DLL, controlled by `enable_*` options in `meson_options.txt`.
- All COM objects derive from `ComObjectClamp` / `DxgiObject` / `D3D9DeviceChild`-style bases in `src/util/com/` and the per-API `*_device_child.h` / `*_include.h` headers.
- Command recording is asynchronous: D3D9 calls are packed into `DxvkCsChunk` objects via `EmitCs` / `EmitCsCmd` (`src/d3d9/d3d9_device.h:1228-1269`) and executed on `DxvkCsThread` (`src/dxvk/dxvk_cs.h:513`), which drives a `DxvkContext`.
- Runtime configuration is a flat key/value `Config` (`src/util/config/config.cpp`) read once per process; each front-end converts it into a typed options struct (`D3D9Options` in `src/d3d9/d3d9_options.h`, `DxvkOptions` in `src/dxvk/dxvk_options.h`, `D3D11Options`, `DxgiOptions`, `D3D8Options`).
- Shaders: D3D9 bytecode and fixed-function state are translated to SPIR-V; the D3D11 path and parts of the shader pipeline use the `dxbc-spirv` subproject (`subprojects/dxbc-spirv`, wrapped in `src/dxvk/dxvk_shader_ir.h`).
- Static linking: on Windows the DLLs link `-static -static-libgcc -static-libstdc++` (`meson.build`), so each DLL carries its own runtime.

## Layers

**API front-ends (per Direct3D version):**

- Purpose: Implement the public COM interfaces the game calls and validate arguments.
- Public interface: `src/d3d9/d3d9_interface.h`, `src/d3d9/d3d9_device.h`, `src/dxgi/dxgi_interfaces.h`, `src/d3d11/d3d11_interfaces.h`.
- Implementation: `src/d3d9/`, `src/d3d8/`, `src/d3d10/`, `src/d3d11/`, `src/dxgi/`.
- Depends on: DXVK runtime (`src/dxvk/`), util (`src/util/`).
- Used by: The game, through exported DLL entry points (`src/d3d9/d3d9.def`, `src/d3d11/d3d11.def`, `src/dxgi/dxgi.def`).

**DXVK runtime:**

- Purpose: Vulkan device lifetime, command recording, pipeline and shader management, presentation, memory, HUD.
- Public interface: `src/dxvk/dxvk_instance.h`, `src/dxvk/dxvk_adapter.h`, `src/dxvk/dxvk_device.h`, `src/dxvk/dxvk_context.h`, `src/dxvk/dxvk_presenter.h`, `src/dxvk/dxvk_options.h`.
- Implementation: `src/dxvk/*.cpp`, `src/dxvk/hud/`.
- Depends on: `src/vulkan/`, `src/spirv/`, `src/wsi/`, `src/util/`, `subprojects/dxbc-spirv`, `include/vulkan/`.
- Used by: All front-ends.

**Platform & utilities:**

- Purpose: Window systems, Vulkan loading, COM plumbing, sync primitives, logging, config.
- Implementation: `src/wsi/`, `src/vulkan/`, `src/util/`, `src/spirv/`.
- Depends on: Windows SDK / native headers in `include/native/`.

## Data Flow

### Primary Execution Path (D3D9 draw)

1. Game calls `Direct3DCreate9Ex` exported from `src/d3d9/d3d9_main.cpp` (the `extern "C"` block).
2. `dxvk::CreateD3D9` allocates `D3D9InterfaceEx` (`src/d3d9/d3d9_main.cpp`, `src/d3d9/d3d9_interface.cpp`), which builds `D3D9Adapter` objects over `DxvkAdapter`/`DxvkInstance`.
3. `CreateDeviceEx` constructs `D3D9DeviceEx` (`src/d3d9/d3d9_device.cpp`), which owns a `DxvkDevice`, a `DxvkContext`, a `DxvkCsThread` (`src/d3d9/d3d9_device.h:1659`), and a `D3D9Options` instance.
4. `DrawPrimitive` / `DrawIndexedPrimitive` (`src/d3d9/d3d9_device.h:515`) set dirty flags (`D3D9DeviceDirtyFlag`) and call `PrepareDraw` (`src/d3d9/d3d9_device.h:1027`) to bind state, upload VBOs/IBOs, and resolve shaders.
5. The draw is packed into a `DxvkCsChunk` via `EmitCsCmd(D3D9CmdType::Draw, ...)` (`src/d3d9/d3d9_device.h:1246`).
6. `DxvkCsThread` (`src/dxvk/dxvk_cs.h`) pops chunks and calls `DxvkContext::draw` (`src/dxvk/dxvk_context.h:682`) and related methods on its own thread.
7. `DxvkContext` records into a `DxvkCommandList` (`src/dxvk/dxvk_cmdlist.h:243`); `DxvkQueue` submits to Vulkan (`src/dxvk/dxvk_queue.h`).
8. `Present` on `D3D9SwapChainEx` (`src/d3d9/d3d9_swapchain.h`) hands the image to `Presenter` (`src/dxvk/dxvk_presenter.h:156`), which applies present interval, frame latency, and frame-rate limits (`D3D9Options`, `src/d3d9/d3d9_options.h`).

### Shader Path

1. Application sets a D3D9 VS/PS bytecode; `D3D9Shader` (`src/d3d9/d3d9_shader.*`) analyses and validates it (`src/d3d9/d3d9_shader_analysis.*`, `src/d3d9/d3d9_shader_validator.*`).
2. Fixed-function states route through `src/d3d9/d3d9_fixed_function.cpp` with GLSL sources in `src/d3d9/shaders/`.
3. The runtime compiles shaders into `DxvkShader` objects (`src/dxvk/dxvk_shader.h:233`); `DxvkPipelineManager` (`src/dxvk/dxvk_pipemanager.h:162`) builds and caches `VkPipeline`s, optionally through a state cache (`src/dxvk/dxvk_shader_cache.*`).

### Config Load Path

1. `Config` reads `DXVK_CONFIG_FILE`, else `dxvk.conf` in the working directory, then `DXVK_CONFIG` inline overrides (`src/util/config/config.cpp:1753-1758`).
2. Each front-end's options struct reads its own prefix: `d3d9.*` (`src/d3d9/d3d9_options.cpp:32-55`), `dxvk.*` (`src/dxvk/dxvk_options.cpp`), `d3d11.*`, `dxgi.*`, `d3d8.*`.

### Secondary Flow: D3D8 via D3D9

1. `src/d3d8/d3d8_include.h` defines `DXVK_D3D9_NAMESPACE`, so D3D8 code includes the D3D9 headers under a namespace.
2. `src/d3d8/d3d8_device.cpp` holds an `IDxvkLegacyD3DDeviceBridge` obtained from the D3D9 device (`src/d3d9/d3d9_bridge.h`) and calls `CopyRects` / `IsSupportedSurfaceFormat`.
3. `D3D8` also sets compatibility mode through `IDxvkLegacyD3DInterfaceBridge::SetD3DCompatibility` (`src/d3d9/d3d9_bridge.h`).

**State / Ownership Model:**

- COM objects are reference counted via `ComObjectClamp` / `RcObject` (`src/util/rc/`, `src/util/com/com_object.h`). Runtime objects use `Rc<T>` (`src/util/rc/util_rc_ptr.h`).
- Device state lives in `D3D9DeviceEx` and is mirrored into a `D3D9StateBlock` / `D3D9State` (`src/d3d9/d3d9_state.h`) on the app thread; the CS thread receives snapshots via command chunks.
- GPU memory is owned by `DxvkMemoryAllocator` (`src/dxvk/dxvk_memory.h`) and reference-counted resources; staging via `DxvkStagingBuffer` (`src/dxvk/dxvk_staging.h`).

## Key Abstractions

**D3D9DeviceEx:**

- Purpose: The central D3D9 device: state, draws, resource creation, present plumbing.
- Declared in: `src/d3d9/d3d9_device.h` (class `D3D9DeviceEx final`).
- Pattern: Monolithic COM object with a command-stream emitter; `friend` access for `D3D9SwapChainEx`, `D3D9ConstantBuffer`, `D3D9UserDefinedAnnotation`.

**DxvkDevice / DxvkContext:**

- Purpose: `DxvkDevice` owns the `VkDevice`, queues, memory, pipeline manager, presenter factory. `DxvkContext` records GPU work for one thread.
- Declared in: `src/dxvk/dxvk_device.h`, `src/dxvk/dxvk_context.h`.
- Pattern: Device-plus-context split (mirrors D3D11 immediate/deferred contexts).

**DxvkCsChunk / DxvkCsThread:**

- Purpose: Batch API commands and execute them asynchronously.
- Declared in: `src/dxvk/dxvk_cs.h`.
- Pattern: Typed command objects (`DxvkCsTypedCmd<T>`, `DxvkCsDataCmd`) stored inline in chunks from a `DxvkCsChunkPool`.

**D3D9Options / DxvkOptions:**

- Purpose: Typed snapshot of configuration.
- Declared in: `src/d3d9/d3d9_options.h`, `src/dxvk/dxvk_options.h`.
- Pattern: Constructed from `Config` once per device/instance; read by hot paths as plain bools/ints.

**IDxvkLegacyD3DDeviceBridge / IDxvkLegacyD3DInterfaceBridge:**

- Purpose: Stable COM-style interface for D3D8 to reach D3D9 internals without including D3D9 implementation headers.
- Declared in: `src/d3d9/d3d9_bridge.h`.
- Pattern: Custom IID via `MIDL_INTERFACE` and `__CRT_UUID_DECL`.

**DxvkPresenter:**

- Purpose: Present queue, swapchain recreation, latency and timing feedback.
- Declared in: `src/dxvk/dxvk_presenter.h`.
- Pattern: Platform-agnostic presenter fed by a WSI platform (`src/wsi/wsi_platform.h`).

## Entry Points

**D3D9 DLL exports:**

- Location: `src/d3d9/d3d9_main.cpp` (`extern "C"` block), exports listed in `src/d3d9/d3d9.def`.
- Triggers: Game `LoadLibrary("d3d9.dll")` then `Direct3DCreate9` / `Direct3DCreate9Ex`.
- Responsibilities: Construct `D3D9InterfaceEx`; expose `D3DPERF_*` annotation shims and legacy stubs.

**D3D11 / DXGI DLL exports:**

- Location: `src/d3d11/d3d11_main.cpp`, `src/dxgi/dxgi_main.cpp`; exports in `src/d3d11/d3d11.def`, `src/dxgi/dxgi.def`.
- Triggers: `D3D11CreateDevice`, `CreateDXGIFactory*`.

**D3D8 DLL exports:**

- Location: `src/d3d8/d3d8_main.cpp`; exports in `src/d3d8/d3d8.def`.

**D3D10 DLL exports:**

- Location: `src/d3d10/d3d10_core.cpp`; exports in `src/d3d10/d3d10core.def`.

**Build entry:**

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

**What happens:** `src/d3d9/d3d9_device.cpp` is 9357 lines and `src/d3d9/d3d9_device.h` is 1717 lines, covering draws, state, resource creation, FFP, presentation, and cursor handling in one class.
**Why it's wrong:** Large edits touch many concerns, and rebases against upstream DXVK conflict easily. Dirty-flag logic is spread across the file.
**Do this instead:** Put new D3D9 feature logic in a focused helper file, as `src/d3d9/d3d9_fixed_function.cpp`, `src/d3d9/d3d9_swvp_emu.cpp`, and `src/d3d9/d3d9_constant_copy.cpp` already do, and call it from `D3D9DeviceEx`. Add the option key to `D3D9Options` (`src/d3d9/d3d9_options.cpp`).

### Config keys read outside the options structs

**What happens:** Options are normally read once into `D3D9Options` / `DxvkOptions` (`src/d3d9/d3d9_options.cpp`, `src/dxvk/dxvk_options.cpp`), which is the intended pattern.
**Why it's wrong:** A key read at a call site is missing from the central struct and is easy to miss when auditing `dxvk.conf`.
**Do this instead:** Add a typed member to the relevant `*Options` struct and document the key in `dxvk.conf`.

## Error Handling

**Strategy:** COM `HRESULT` returns at the API boundary (`D3D_OK`, `D3DERR_*`, `DXGI_ERROR_*`); internal failures are logged and mapped to HRESULTs. Device-lost handling is tracked with `D3D9DeviceLostState` in `src/d3d9/d3d9_device.h`. Vulkan helpers live in `src/vulkan/vulkan_util.h`.

**Patterns:**

- Argument validation at the COM boundary returns `D3DERR_INVALIDCALL` (see `CreateD3D9` in `src/d3d9/d3d9_main.cpp`).
- Logging through `Logger` (`src/util/log/log.h`), one log file per DLL (e.g. `d3d9.log`).
- Device hang detection in `src/dxvk/dxvk_hang.*`.

## Cross-Cutting Concerns

**Logging:** `src/util/log/log.h` provides `Logger` with per-module instance (`Logger::s_instance("d3d9.log")`). Debug-only logging in `src/util/log/log_debug.h`.
**Validation:** Argument and state validation in front-ends (`ValidatePresentationParameters*` in `src/d3d9/d3d9_interface.h`); shader validation in `src/d3d9/d3d9_shader_validator.*`.
**Resource management:** RAII plus intrusive refcounting. Raw `new` is used at COM creation (`ref(new D3D9InterfaceEx(...))` in `src/d3d9/d3d9_main.cpp`). `Rc<T>` and `ComPtr`-style wrappers (`src/util/rc/`, `src/util/com/com_pointer.h`) manage the rest.
**Profiling / HUD:** `src/dxvk/hud/` renders frame timing and stats; `src/d3d9/d3d9_hud.*` integrates with the D3D9 present path. Annotations via `src/d3d9/d3d9_annotation.*`.

---

_Architecture analysis: 2026-12-20_
