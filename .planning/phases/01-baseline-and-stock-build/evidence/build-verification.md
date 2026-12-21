# Build verification (plan 01-07, closed as deferred by the author)

Date: 2026-12-20. Only one launch was made for this plan (session `v07`). The Fleet pairs v01 to v06, the debugoptimized launch, `results-build02.*` and `env-build02.*` were deferred by the author and do not exist. Nothing below is measured performance.

## Which DLL loaded (BUILD-04)

Sessions under `D:\dxvk-swtor-data\evidence\phase01\sessions\`. Active DLL and sha256 come from `session.json`; `DXVK:` and `Build:` are the first such lines in `swtor_d3d9.log`; expected values from `D:\dxvk-swtor-data\builds\manifest.json` `expect_log`.

| Session | DLL (session.json) | sha256 (first 12) | DXVK line | Build line | Manifest expects | Match |
| ------- | ------------------ | ----------------- | --------- | ---------- | ---------------- | ----- |
| `20261220_smoke-b2_B` | `official-3.2.1` | 4dfa75535232 | `3.2.1` | `x86_64 gcc 16.2.0` | `3.2.1`, `gcc 16.2.0` | yes |
| `20261220_smoke-b_B` | `probe-renderdoc-v3.2.1` | d6ad73fd8a5e | `v3.2.1-1-g5f44cb22` | `x86_64 gcc 13.0.0` | `v3.2.1-1-g5f44cb22`, `gcc 13.2.0` | DXVK yes; Build no (manifest wrong) |
| `20261220_base01-aa-all_B` | `probe-renderdoc-v3.2.1` | d6ad73fd8a5e | `v3.2.1-1-g5f44cb22` | `x86_64 gcc 13.0.0` | same as above | DXVK yes; Build no (manifest wrong) |
| `20261220_v07_B` | `self-v3.2.1-release` | e127956ba53e | `v3.2.1` | `x86_64 gcc 13.0.0` | `v3.2.1`, `gcc 13.0.0` | yes |
| (never launched) | `self-v3.2.1-debugoptimized` | 6e200fe3ed71 | - | - | `v3.2.1`, `gcc 13.0.0` | not verified |

The probe's Build mismatch is the manifest entry's typo (`13.2.0` against a real `13.0.0`), already listed as an open item in 01-06; the DLL identity is not in doubt, since the DXVK line and sha256 agree.

`v07` (the self-built release) shows `DXVK: v3.2.1`, so the tag was not lost (D-20). Its log also shows `Binding model: Descriptor heap` and four `CreateShaderModule: Invalid VS float constant index 305` errors; the official log has the same four errors.

Limit of the log: release and debugoptimized builds of the same commit print the same `DXVK:` and `Build:` lines, so the log cannot tell that pair apart. Only the sha256 that `swap_dll.py` records in `session.json` does (D-19). The debugoptimized DLL has never been loaded by the game, so nothing here shows that it starts.

The plan's table asked for seven rows (v01 to v07). Only v07 was made; the rows above add the three earlier sessions that loaded the official and probe DLLs.

## Startup log comparison

Official (`smoke-b2`, conf B) against self-built release (`v07`, conf B), with the timestamp prefix removed and hex addresses masked (`diff` on the normalised files). Differing lines:

- `DXVK:` line, both occurrences: `3.2.1` against `v3.2.1`.
- `Build:` line, both occurrences: `x86_64 gcc 16.2.0` against `x86_64 gcc 13.0.0`.
- Shader cache: the official log has `Cache: 1920 shaders (26.7 MB)`; the self-built log has `warn: Cache was created with DXVK version 3.2.1, but current version is v3.2.1. Discarding old cache.` then `Created cache file: ...ee7b4deb088c01f4.dxvk.bin`. The version string differs, so DXVK discarded the cache and started a new one. The first launch of each DLL build therefore recompiles shaders, which matters for any timing taken on a first launch.
- Tail: the official log continues with seven `D3D9DeviceEx::ResetSwapChain` blocks (3440x1440, A8R8G8B8, D24S8, windowed) after line 404; the `v07` log ends sooner because that launch stopped at the character screen. This is run length, not configuration.

Identical: `Binding model: Descriptor heap`; the instance extension list; the device extension list (diffed on its own); the `Effective configuration` block (`d3d9.samplerAnisotropy = 16`); device and driver lines (RTX 4080, NVIDIA 621.47.0). The `DXVK:` and `Build:` lines differ as expected; the cache line differs as a consequence of the version string and is the only other difference before the run-length tail. This is a startup-log comparison only and says nothing about rendering or speed.

## Fleet comparison (BUILD-02)

Not run. Deferred by the author on 2026-12-20, together with the baseline whose pooled noise it needs. No ratio, band or verdict exists. BUILD-02 ("matches configuration B within measured noise") is not met.

## Agent reading

The log tells official, probe and self-built release apart by their `DXVK:` and `Build:` lines and by the recorded sha256, and the self-built release logs exactly the manifest's expected lines. The debugoptimized DLL was never loaded and cannot be told from release by its log. No performance claim is supported.

## BUILD-02 decision (author)

BUILD-02 decision (author): DEFERRED, 2026-12-20. The author's words: "Okay I did the quick launch and I ran the ingest_capture.py. Defer All of 01-07." The Fleet comparison and the debugoptimized launch are left for later; no accept or investigate call was made.
