# Walking Skeleton — SWTOR DXVK Fork

**Phase:** 1
**Generated:** 2026-12-20

## Capability Proven End-to-End

The author builds `x64/d3d9.dll` from committed code in a WSL2 ext4 clone, places it (or the official 3.2.1 DLL) in SWTOR's `retailclient` folder with one hash-checked command, launches the game, and gets from one script run both "which DLL loaded" (from `swtor_d3d9.log`) and committed frame-time tables (average fps, P1, pooled noise) from raw CapFrameX captures.

This is the path every later milestone reuses: build, swap, run, identify, measure, compare.

## Architectural Decisions

| Decision | Choice | Rationale |
| -------- | ------ | --------- |
| Build & toolchain | WSL2 Ubuntu 26.04, posix MinGW-w64 GCC (`gcc/g++-mingw-w64-x86-64-posix` only, never the `mingw-w64` metapackage), Meson + Ninja, upstream `package-release.sh` for release builds and a manual `meson setup --buildtype debugoptimized` for the symbol build | CLAUDE.md fixes the WSL2 + MinGW path; upstream's release script is the tested route; the script hard-codes `release`, so the debug build needs its own setup line |
| Build location | Separate clone at `~/dxvk-swtor-build` on WSL ext4, `origin` = the Windows repo through `/mnt/c`, fetched before every build (D-17); output in `~/dxvk-out/`, never inside the clone | Builds only ever contain committed code; ext4 avoids CRLF and 9p slowness; no `.gitattributes` edit needed |
| Build driver | `tools/swtor/build_dll.sh <ref> <release\|debugoptimized> <outname>`, read from the committed blob (`git show origin/swtor:tools/swtor/build_dll.sh`) and run with `bash` | The script itself is committed code; reading the blob avoids CRLF in the Windows checkout |
| Version identity | Annotated local tag `v3.2.1` on `83247ae0` (D-20); later milestone tags `swtor-mN`, always annotated | Meson `vcs_tag` runs `git describe --dirty=+` without `--tags`; a lightweight tag silently yields the official DLL's own version string |
| "Unmodified 3.2.1" | Built at `v3.2.1` with `git describe --dirty=+` = `v3.2.1`, clean `git status`, clean submodules, `package-release.sh` with no extra options | The `swtor` branch base is 3.2.1 plus 11 upstream commits; only the tag is stock 3.2.1 |
| Script language | Python 3 standard library only, run as `python -I tools/swtor/<script>.py`, 2-space indentation, each script standalone (no imports of sibling files, because `-I` does not put the script folder on `sys.path`); bash only for WSL build steps; one `.cmd` launcher | One language on the Windows host; no PowerShell execution-policy or encoding issues |
| DLL management | `tools/swtor/swap_dll.py` with a hash manifest at `D:\dxvk-swtor-data\builds\manifest.json`; the author runs `use`/`native`/`conf`; the agent runs only `status`, `init`, `adopt`, `--dry-run` and `selftest` (D-19) | Every DLL that reaches the game folder is hash-allowlisted; the agent never writes into the game folder |
| Config variants | `tools/swtor/conf/{B,C,R}.conf` copied into `builds\conf\` and managed by the swap script: B = `d3d9.samplerAnisotropy = 16`; C = B + `d3d9.forceSampleRateShading = True`; R = B + `dxvk.enableDescriptorHeap = False` + `dxvk.enableDescriptorBuffer = False` (RenderDoc runs only) | D-02 configurations, switchable without hand-editing the game folder |
| Data layout | Raw evidence and DLLs outside the repo under `D:\dxvk-swtor-data\` (override `SWTOR_DATA_ROOT`); small summaries committed under `.planning/phases/<phase>/evidence/` (D-13) | Large `.rdc`, capture JSON, screenshots and clips stay out of git |
| Measurement | CapFrameX hotkey captures, 60 s, `MsBetweenPresents`; average fps = frames x 1000 / sum(ms); 1% low = P1, the R-8 quantile of per-frame fps at 0.01 (D-09); pooled relative SD across (config, spot) groups with a two-sided 95% t band | Same numbers as CapFrameX shows; one definition for every milestone |
| Capture hygiene | `tools/swtor/launch-measure.cmd` sets `DISABLE_CAPFRAMEX_VULKAN_LAYER=1`, `DISABLE_VULKAN_OBS_CAPTURE=1`, clears `DXVK_HUD`; uncapped, V-Sync off (D-10); borderless fullscreen for A, B and C; Latin-square session order | Implicit Vulkan layers only load for DXVK and would bias B and C |
| Identification | Log lines `DXVK:` and `Build:` (official: `3.2.1`, `x86_64 gcc 16.2.0`; self-built at the tag: `v3.2.1` plus the Ubuntu compiler) plus the swap script's sha256 record for release versus debugoptimized of the same commit | The log alone cannot tell release from debugoptimized of one commit |
| Commit policy | Brief why-focused messages, no tool or model trailers, branch `swtor` only, `FORK-PLAN.md` stays untracked | `AGENTS.md`, CLAUDE.md |

## Directory Layout

```
tools/swtor/          swap_dll.py  ingest_capture.py  analyze_captures.py  env_record.py
                      rd_list_targets.py  build_dll.sh  launch-measure.cmd  conf/{B,C,R}.conf
docs/                 swtor-capture-protocol.md  swtor-build.md  swtor-rebase-checklist.md
.planning/phases/01-baseline-and-stock-build/evidence/
                      base01-msaa-premise.md  smoke-test.md  results-*.{md,csv,json}  env-*.{md,json}
                      base04-visual.md  go-no-go.md  build-record.md  build-verification.md
                      client_settings/<session>.ini
D:\dxvk-swtor-data\   builds\{manifest.json, <dll-name>\d3d9.dll, conf\, swap-log.txt}
                      evidence\phase01\{base01, captures\inbox, captures, sessions, screenshots, clips, nip}
WSL                   ~/dxvk-swtor-build (clone)   ~/dxvk-out/ (build output and logs)
```

## Stack Touched in Phase 1

- [ ] Scaffold: `tools/swtor/` and `docs/` created as new top-level folders; no upstream file edited, no DXVK source change
- [ ] Entry point: `swap_dll.py status|use|native|conf|adopt|init|selftest`, `ingest_capture.py session|selftest`, `analyze_captures.py metrics|report|compare|selftest`, `env_record.py`
- [ ] Persistence/IO: reads CapFrameX JSON, `swtor_d3d9.log`, `client_settings.ini`; writes manifest, sidecars, session folders and committed tables
- [ ] Interface: printed swap status and Markdown/CSV result tables the author reads to decide
- [ ] Build & run: `build_dll.sh` produces release and debugoptimized `x64/d3d9.dll`; the author swaps it in and the log check confirms which one loaded

## Out of Scope (Deferred to Later Slices)

- Any change to DXVK source, fork config keys, option logging, state trace or shader identifiers (Phase 2)
- Stutter diagnosis and the one-at-a-time config matrix (Phase 2)
- A build from the `swtor` tip ("base build") and the keys-unset comparison of the fork (CFG-01, Phase 2)
- Frame map and RenderDoc captures beyond the BASE-01 sample-count sweep (Phase 3)
- Exclusive-fullscreen comparison runs (STUT-02 tests fullscreen mode in Phase 2)
- OBS, recording and streaming checks (dropped by PROJECT.md)

## Subsequent Slice Plan

- Phase 2: the author plays on a tagged M0 build with no DXVK-only stutter, and with keys unset it matches stock 3.2.1 by the same capture-and-compare pipeline
- Phase 3: the author has a frame map and turns on forced alpha-to-coverage for foliage (M1)
- Phase 4: the author turns on scene-only supersampling with untouched UI text (M2)
- Phase 5: the author installs the fork with no `dxvk.conf` and gets the tested combined look, rebasable in under an hour (M3 + M4)
