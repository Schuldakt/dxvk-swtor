# Coding Conventions

**Analysis Date:** 2026-12-20

## Naming Patterns

**Files:**

- Lowercase `snake_case` with a subsystem prefix, paired header/source: `src/dxvk/dxvk_buffer.h` ↔ `src/dxvk/dxvk_buffer.cpp`
- Prefixes map to modules: `dxvk_*` (`src/dxvk/`), `d3d11_*` (`src/d3d11/`), `d3d9_*`, `d3d8_*`, `d3d10_*`, `dxgi_*`, `util_*` (`src/util/`), `wsi_*` (`src/wsi/`), `spirv_*` (`src/spirv/`)
- Headers use `.h` (not `.hpp`) for all DXVK-owned code. Sources use `.cpp`. The only C source is `src/util/sha1/sha1.c`.
- Shaders: `src/dxvk/shaders/*.comp` use `snake_case` function names (e.g. `process_mips` in `src/dxvk/shaders/dxvk_mipgen.comp`)
- Subdirectories group a component, e.g. `src/util/sync/`, `src/util/com/`, `src/util/log/`, `src/dxvk/hud/`

**Classes / structs / enums:**

- `PascalCase` with a module prefix. DXVK core: `DxvkBuffer`, `DxvkBufferView`, `DxvkBufferCreateInfo` (`src/dxvk/dxvk_buffer.h`). D3D11: `D3D11Device`, `D3D11Buffer`, `D3D11ContextObjectForwarder` (`src/d3d11/`).
- Scoped enums (`enum class`) with `PascalCase` enumerators: `LogLevel::Trace`, `LogLevel::Error` (`src/util/log/log.h`), `ThreadPriority::Normal` (`src/util/thread.h`)
- Utility templates are unprefixed: `Rc<T>` (`src/util/rc/util_rc_ptr.h`), `Com<T>` (`src/util/com/com_pointer.h`), `Singleton<T>` (`src/util/util_singleton.h`)
- Exception type: `DxvkError` (`src/util/util_error.h`)

**Functions and methods:**

- `camelCase` for DXVK-owned code: `getDescriptor`, `elementCount`, `getSliceInfo` (`src/dxvk/dxvk_buffer.h`), `registerResource`, `allocateStorage`
- Queries and factories commonly use `get*`, `create*`, `try*`, `is*`, `has*`
- Exception: the primitives in `dxvk::sync` (`src/util/sync/`) use `snake_case` (`try_lock` in `src/util/sync/sync_recursive.h`, `src/util/sync/sync_spinlock.h`, `src/util/sync/sync_ticketlock.h`) so they satisfy the standard `Lockable` concept. Keep `snake_case` for any type that must match a standard concept.
- COM interface methods (`CreateBuffer`, `GetDesc`, `Map`, `QueryInterface`) keep their Windows SDK `PascalCase` names. Do not rename them. See `src/d3d11/d3d11_device.cpp`.

**Variables:**

- Data members: `m_` prefix, `camelCase` after it: `m_vkd`, `m_properties`, `m_shaderStages`, `m_sharingMode`, `m_info` (`src/dxvk/dxvk_buffer.cpp`). The `m_` prefix appears on roughly 15,000 lines across `src/`.
- Static class members: `s_` prefix: `s_instance` (`src/util/log/log.h`). About 80 occurrences.
- Locals and parameters: `camelCase`: `createInfo`, `importInfo`, `allocator`, `memFlags`
- Win32 API parameters keep their SDK names with a `p`/`pp` prefix (`pDesc`, `ppBuffer`, `ppTexture1D`). Keep these names in COM entry points.
- Compile-time constants: `PascalCase` (`static constexpr uint32_t InvalidTid` in `src/util/sync/sync_scoped.h`, `constexpr uint32_t Bits` in `src/util/util_bit.h`, `MaxDebugBufferLength` in `src/util/log/log.cpp`). Macros and preprocessor names are `UPPER_SNAKE` (`DXVK_WSI_WIN32`, `NOMINMAX`).

**Namespaces:**

- Everything lives in `namespace dxvk { ... }`. Contents are indented one level. Utilities go in nested namespaces such as `dxvk::util` (`util::shaderStages` in `src/dxvk/dxvk_buffer.cpp`), `dxvk::str` (`str::format` in `src/util/util_string.h`), and `dxvk::sync` (`src/util/sync/`).

## Code Style

**Formatting:**

- No `.clang-format`, `.clang-tidy`, or `.editorconfig` file is committed. Formatting is hand-maintained and not enforced by tooling. Match the surrounding file.
- Indentation: 2 spaces. Only 2 files under `src/` contain tab characters.
- Braces: opening brace on the same line as the signature or control statement. `} else {` on one line. Constructors place the member initializer list on continuation lines beginning with `:`, with members aligned (see the constructors in `src/dxvk/dxvk_buffer.cpp`).
- Initializer lists and aligned declarations are column-aligned with spaces (for example `m_vkd           (device->vkd()),`). Keep the alignment when editing these blocks.
- Use `nullptr`, not `NULL` (about 1,980 `nullptr` uses versus 48 `NULL`).

**Static Analysis / Warnings:**

- Build warnings are set in `meson.build` via `warning_level=2` and an explicit `compiler_args` list. That list adds `-Wimplicit-fallthrough` and suppresses a small set of known-noisy warnings (`-Wno-unused-parameter`, `-Wno-missing-field-initializers`, `-Wno-cast-function-type` for `GetProcAddress`, plus several clang-only suppressions). Do not add new blanket `-Wno-*` flags.
- `-Werror` is not set. Warnings do not fail the build, so fix any new warning you introduce.
- No clang-tidy checks are configured.

## Language Usage

**Standard:** C++17 (`cpp_std=c++17` in `meson.build`). The codebase uses C++17 features: `if constexpr` (about 50 uses), `std::optional` (about 50), `std::string_view` (about 16), `= default` and `= delete` (about 60 and 25 uses), and `explicit` (about 40). Do not use C++20 or later features without updating `meson.build`.

**Idioms observed:**

- **Intrusive reference counting, not smart pointers.** Most Vulkan- and D3D-facing objects use `Rc<T>` (`src/util/rc/util_rc_ptr.h`, ~1,200 matching lines) and `Com<T>` (`src/util/com/com_pointer.h`, ~280 matching lines). Raw `new` (about 135 occurrences) is still used for COM objects whose lifetime is managed through `AddRef`/`Release`. `std::unique_ptr` is rare (about 9 uses). `std::shared_ptr` is not used.
- **Value-initialized Vulkan structs.** Initialize Vulkan and D3D structs with their `sType` and zero-initialization: `VkBufferCreateInfo info = { VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO };` and `DxvkAllocationInfo allocationInfo = { };` (`src/dxvk/dxvk_buffer.cpp`).
- **Structs for configuration.** Create-info and key types are plain structs with default member initializers, passed by `const&`: `DxvkBufferCreateInfo` in `src/dxvk/dxvk_buffer.h`.
- **Const-correctness.** Accessors are `const`: `DxvkBufferView::elementCount() const`, `info() const`.
- **Explicit enum types.** Enums specify their underlying type: `enum class LogLevel : uint32_t`.
- **`[[nodiscard]]` is not used** (0 occurrences under `src/`). Handle return values at the call site.
- **Locking.** Use the aliases `dxvk::mutex`, `dxvk::recursive_mutex`, `dxvk::shared_mutex`, and `dxvk::condition_variable` from `src/util/thread.h` (they alias the `std::` types). The lower-level primitives (spinlock, ticketlock, recursive, scoped helpers) live in `dxvk::sync` under `src/util/sync/`. `std::lock_guard` and `std::unique_lock` appear in about 257 lines for simple scopes.

**Include ordering:**

Observed pattern (not enforced by tooling):

1. In a `.cpp`, the corresponding header first: `#include "dxvk_buffer.h"` (`src/dxvk/dxvk_buffer.cpp`)
2. Project headers, using quoted includes, often relative to the module: `#include "../dxvk/dxvk_adapter.h"` (`src/d3d11/d3d11_context.h`)
3. Standard library headers in angle brackets: `#include <algorithm>`

In headers, standard library headers commonly come first, then project headers (`src/d3d11/d3d11_context.h`, `src/util/thread.h`). Keep the group order of the file you are editing.

**Include guards:**

- `#pragma once` in every header (262 of 262 headers under `src/` that use a guard). Do not add `#ifndef` guards.

**Forward declarations:**

- Forward-declare classes at the top of the namespace to break include cycles: `class DxvkBuffer;` in `src/dxvk/dxvk_buffer.h`, `class D3D11DeferredContext;` in `src/d3d11/d3d11_context.h`.
- No pImpl pattern is used in the DXVK core.

**Platform macros:**

- Guard Windows-only code with `#ifdef _WIN32` (for example `PFN_wineLogOutput` in `src/util/log/log.h`). Use the `dxvk_is_msvc` check in `meson.build` when a flag differs between GCC/Clang and MSVC.

## Error Handling

**Strategy:** Two layers, depending on the boundary.

1. **Internal code throws `DxvkError`.** Defined in `src/util/util_error.h` as a class carrying `std::string m_message` with a `message()` accessor. Build messages with `str::format(...)`:

   ```cpp
   throw DxvkError(str::format("D3D11: Unhandled query type: ", desc.Query));
   ```

   Examples: `src/d3d11/d3d11_query.cpp`, `src/d3d11/d3d11_shader.cpp`. About 100 throw sites under `src/`.

2. **COM/Win32 boundary catches and converts to `HRESULT`.** Public D3D entry points catch `DxvkError`, log it through `Logger::err`, and return an `HRESULT`:

   ```cpp
   try {
     // ... create object
     *ppBuffer = buffer.ref();
     return S_OK;
   } catch (const DxvkError& e) {
     Logger::err(e.message());
     return E_INVALIDARG;
   }
   ```

   Source: `src/d3d11/d3d11_device.cpp` (the pattern repeats near lines 116, 162, and 250). About 55 `catch (const DxvkError&)` sites.

**Validation pattern in COM entry points:**

- Initialize out-pointers first, then check arguments and return the matching `HRESULT` for simple invalid inputs:

  ```cpp
  InitReturnPtr(ppBuffer);
  if (!pDesc)
    return E_INVALIDARG;
  ```

  Source: `src/d3d11/d3d11_device.cpp`. `InitReturnPtr` is defined in `src/util/com/com_object.h`. Call it before any early return so out-pointers are always initialized.
- `HRESULT` returns in `src/d3d11/` and `src/dxgi/` are the main form: `S_OK` (about 340 sites), `E_INVALIDARG` (about 300), and `S_FALSE` for optional outputs that are absent (`if (!ppBuffer) return S_FALSE;`).

**Rules to follow:**

- Do not let exceptions cross the COM boundary. Every `throw` from internal code must be caught in the entry point.
- Log every caught `DxvkError` before returning a failure code. The message is the only diagnostic, so keep it specific.
- Use `throw DxvkError` for internal invariant failures and unsupported paths. Use an `HRESULT` for anything an application can trigger.

## Logging

**Framework:** Custom logger in `src/util/log/log.h` (`dxvk::Logger`). One logger instance per DLL, writing a text file.

**API:**

- Static methods: `Logger::trace`, `Logger::debug`, `Logger::info`, `Logger::warn`, `Logger::err`, plus `Logger::log(LogLevel, msg)`.
- Levels (`LogLevel`): `Trace`, `Debug`, `Info`, `Warn`, `Error`, `None`. The minimum level is resolved when the logger is initialized.
- About 980 `Logger::` calls across `src/`.

**Patterns:**

- Use `Logger::err` for failures that return an error code to the application (see the catch blocks above).
- Use `Logger::warn` for recoverable conditions and unsupported-but-tolerated features.
- Use `Logger::info` for one-time setup facts (adapter, driver, extension selection). Keep per-frame or per-draw paths silent or at `Trace`/`Debug`.
- Pass `std::string` messages. Format with `str::format` before logging.

## Comments

**When to comment:**

- Document public API types and non-obvious behavior, especially Vulkan and Direct3D workarounds. Explain why a workaround exists, naming the affected driver or game when relevant.
- Commit messages carry most of the "why" history. Apply the same principle in code comments: explain the reason, not the mechanics.

**Doxygen:**

- Use `/** ... */` blocks with `\brief` as the summary tag. Used in about 147 files (`src/util/thread.h`, `src/dxvk/dxvk_buffer.h`, `src/util/util_error.h`).
- Use `\param [in]` and `\returns` for functions with non-trivial contracts. Example: `getDescriptor` in `src/dxvk/dxvk_buffer.h`.
- `///` single-line comments document members in the same headers (for example `/// Size of the buffer, in bytes` in `src/dxvk/dxvk_buffer.h`). Both styles coexist. Match the file.
- Document the members of public create-info structs with `///`.

## Function & Type Design

**Functions:**

- Pass structs by `const&` and scalars by value. Use `T*` for out-parameters and optional inputs (`const T*` when read-only).
- Keep trivial accessors inline in the header. Put non-trivial logic in the `.cpp`.
- Trailing return types are rare (2 occurrences under `src/`). Use the leading return type.

**Types:**

- Plain structs for POD data and create-info; classes with private `m_` members for stateful objects.
- Use `explicit` on single-argument constructors where implicit conversion would be unsafe (about 40 uses under `src/`).
- `= delete` (about 25 uses) and `= default` (about 60 uses) are used to define copy and move behavior. Resource owners such as `Rc<T>` and `Com<T>` manage copies explicitly. Follow that pattern for new reference-counted types.
- Simple value structs rely on the compiler-generated special members (rule of zero).

## Commit Messages

**Format observed in `git log`:**

```text
[subsystem] Short imperative subject
```

Examples from this repo: `[dxvk] Avoid returning a null handle when a fast pipeline becomes ready`, `[d3d9] Tighten up StretchRect conditions`, `[util] Ignore default buffer lock range for Halo 2 Vista`, `[meta] Update dxbc-spirv`.

Subsystem tags seen: `dxvk`, `d3d8`, `d3d9`, `d3d11`, `hud`, `util`, `meta` (release and submodule bumps), `vkd3d`.

**Rules (from `AGENTS.md`):**

- Keep messages brief. Explain why the change is needed, not what the code does.
- Do not add `Assisted-by:`, `Co-authored-by:`, or similar trailers naming a tool or model.
- Remind the author to disclose AI assistance in the merge request description.

---

_Convention analysis: 2026-12-20_
