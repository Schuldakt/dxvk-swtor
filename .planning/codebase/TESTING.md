# Testing Patterns

**Analysis Date:** 2026-12-20

## Summary

This repository has **no automated unit or integration test suite**. There is no test framework dependency, no `test/` or `tests/` directory, no `add_test`/`ctest` wiring, and no `meson test` target. Verification is done by:

1. Compiling the project in CI on Windows with MSVC (`.github/workflows/test-build-windows.yml`) and packaging it on Linux (`.github/workflows/artifacts.yml`).
2. Running the built DLLs or native library against real applications and games, using the runtime diagnostics the codebase provides (logging, HUD, debug flags).

Do not add a test framework as a side effect of a feature change. If a phase requires automated tests, plan that setup explicitly.

## Test Framework

**Framework:** None detected.

- Searches for `gtest`, `gmock`, `catch2`, `doctest`, `boost/test`, `CppUnit`, `add_test`, `ctest`, and `meson test` across the tracked tree returned no matches outside `subprojects/`.
- Submodules under `subprojects/` (`dxbc-spirv`, `libdisplay-info`) are third-party dependencies, not test harnesses.

**Test Driver:** Not applicable.

**Build system:** Meson (`meson.build`, `meson_options.txt`). Tests are not declared in any `meson.build` file.

## CI Verification

**Windows build check** (`.github/workflows/test-build-windows.yml`, named "Test Builds on Windows"):

- Triggers: `push`, `pull_request`, `workflow_dispatch`
- Runner: `windows-latest`
- Steps: checks out with recursive submodules, installs Meson via pip, locates Visual Studio via `VsDevCmd.bat`, downloads D3D8 SDK headers into `include/`, then builds both architectures:

```bash
meson --buildtype release --backend vs2022 build-msvc-x86
msbuild -m build-msvc-x86/dxvk.sln

meson --buildtype release --backend vs2022 build-msvc-x64
msbuild -m build-msvc-x64/dxvk.sln
```

- The job only compiles. It does not execute any test binary.

**Release packaging** (`.github/workflows/artifacts.yml`):

- Runs on `ubuntu-latest`. Installs `meson`, `mingw-w64-gcc`, `glslang`, and `hwdata` in an Arch-based container for the Windows package.
- Produces Windows (`dxvk-win-*`) and native (`dxvk-native-*`) artifacts. No test step.

**Cross-compile configuration:**

- `build-win64.txt`, `build-win32.txt`, and `build-arm64x.txt` are Meson cross files for MinGW-w64 and ARM64X builds. Use them with `meson setup --cross-file build-win64.txt <builddir>`.
- These files set `needs_exe_wrapper = true`, so the build will not attempt to run produced binaries.

**Consequence:** A green CI run means the code compiles with MSVC. It does not mean the code behaves correctly. Runtime behavior must be checked manually.

## Runtime Verification Tools

The codebase has built-in diagnostics that serve as the practical test harness. Use them when validating a change.

**Logging:**

- `dxvk::Logger` (`src/util/log/log.h`, `src/util/log/log.cpp`) writes a text log per DLL.
- Log path override: `DXVK_LOG_PATH` (read in `src/util/log/log.cpp`). Without an override, the file is placed next to the game executable on Windows (see `.github/ISSUE_TEMPLATE/bug_report.yml`).
- Use `Logger::err`/`Logger::warn` output as the primary failure signal when reproducing a bug.

**Configuration:**

- `dxvk.conf` at the repository root is the sample configuration. `src/util/config/config.cpp` loads `$DXVK_CONFIG_FILE` or `dxvk.conf` from the working directory, and accepts inline overrides via `DXVK_CONFIG`.
- Use a config file or `DXVK_CONFIG` to change options for a reproduction, and record the exact settings in the bug report.

**HUD:**

- `DXVK_HUD` environment variable enables the on-screen HUD (`src/dxvk/hud/dxvk_hud_item.cpp`, `src/dxvk/hud/dxvk_hud.h`). Use it to check frame timing, memory, and pipeline state visually.

**Debug flags:**

- `DXVK_DEBUG` is parsed in `src/dxvk/dxvk_instance.cpp`. Flags are represented by `DxvkDebugFlag` values, including `Capture` (assigns debug names to Vulkan objects, see `src/dxvk/dxvk_buffer.cpp`) and `Hang` (enables checkpoints, see `src/dxvk/dxvk_device.h`).
- `DxvkDebugFlag::Capture` is needed when you want named objects in a RenderDoc or validation-layer capture.

**Bug reports:** `.github/ISSUE_TEMPLATE/bug_report.yml` asks reporters to attach `DXVK` logs, Proton/Wine logs, and the game and driver details. Use the same artifacts when reproducing a reported issue.

## Test File Organization

**Location:** Not applicable. There are no test sources in the repository.

**Naming:** Not applicable. If tests are introduced, follow the module prefix convention used by source files (`dxvk_`, `d3d11_`, `util_`) and place them in a new top-level `test/` directory wired through `meson.build`.

**Build wiring:** None. Meson's `test()` function and `subdir()` pattern (see `src/meson.build`, which uses `subdir()` for each module) would be the natural way to add a test target.

## Test Structure

**Suite organization:** Not applicable. No suite exists.

**Assertions:** The codebase does not use `assert` (0 occurrences under `src/`). Failure handling uses `HRESULT` returns and `DxvkError` exceptions (see `CONVENTIONS.md`, "Error Handling"). Do not add `assert` expecting it to run in release builds, since `meson --buildtype release` compiles it out unless `NDEBUG` is absent.

## Mocking & Test Doubles

**Framework:** None. No mocking library and no fake-device layer exists.

**Patterns in the codebase:** Not applicable. Real Vulkan and D3D objects are created in production code paths, and the D3D9/D3D11 entry points are tested only by running them against real applications.

**Guidance for new code:** If you need to exercise logic without a GPU, put the pure computation in a function that takes plain data (for example the format and descriptor logic in `src/dxvk/dxvk_format.cpp` or the allocation logic in `src/dxvk/dxvk_allocator.cpp`) so it can be tested later without a Vulkan device. Do not introduce a mocking framework without a plan.

## Fixtures and Test Data

**Test data:** None in the repository.

**Shader inputs:** Shaders are compiled at build time. Built-in shaders live in `src/dxvk/shaders/` and `src/d3d9/shaders/`. Validate shader changes by building, then rendering a scene that exercises the change.

**Third-party data:** `include/` contains Vulkan and SPIR-V headers (git submodules), and `build-*.txt` contain toolchain settings. `hwdata` is installed in CI for PCI ID data.

## Coverage

**Tooling:** None enforced. No `gcov`, `lcov`, `llvm-cov`, or coverage flags appear in `meson.build`.

**Requirements:** None.

## Test Types

**Unit tests:** None.

**Integration tests:** None automated. Integration validation is manual, using a real game or application with the built DLLs.

**Sanitizer and fuzz runs:** Not used. No `-fsanitize` flags appear in the build configuration. Use an ad-hoc sanitizer build if investigating memory errors in the native (`dxvk-native`) build path.

**Manual validation checklist for a change:**

1. Build for the target architecture (`meson --buildtype release` with the appropriate backend or cross file).
2. Confirm no new compiler warnings are introduced under `warning_level=2` (see `meson.build`).
3. Run an application that exercises the changed path, with `DXVK_HUD` enabled if performance or memory is affected.
4. Check the DXVK log for `Logger::err` and `Logger::warn` entries added or changed by the change.
5. For a regression, bisect the commits and compare logs, following `AGENTS.md`.

## Common Patterns

**Parameterized tests:** Not applicable.

**Death / error testing:** Not applicable. Error paths are observable only through returned `HRESULT` values and logged `DxvkError` messages.

---

_Testing analysis: 2026-12-20_
