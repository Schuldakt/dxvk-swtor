# Build record: unmodified DXVK 3.2.1 at v3.2.1 (plan 01-06)

Built 2026-12-20 in WSL2 (Ubuntu 26.04.1 LTS) with `tools/swtor/build_dll.sh`, in the clone `~/dxvk-swtor-build` (origin: the Windows repo through `/mnt/c`). Source: the annotated local tag `v3.2.1` on `83247ae03db742faee609d31619a86dcdbfe0a3e` ("[meta] Release 3.2.1"). Transcript: `D:\dxvk-swtor-data\evidence\phase01\build\transcript.txt`; logs: `~/dxvk-out/logs/v3.2.1-stock.log`, `~/dxvk-out/logs/v3.2.1-dbg.log`.

## Common to both builds

| Item | Value |
| ---- | ----- |
| Commit | 83247ae03db742faee609d31619a86dcdbfe0a3e |
| `git describe --dirty=+` | `v3.2.1` |
| Tag | `v3.2.1`, annotated (`git cat-file -t` prints `tag`), peels to 83247ae0 |
| Compiler | `x86_64-w64-mingw32-g++ (GCC) 13-posix`, Thread model: posix; Meson reports it as gcc 13.0.0 |
| Meson / Ninja | 1.10.1 / 1.13.2 |
| glslang | 11:16.2.0 |
| Submodule pins (all clean, no `+`, `-` or `U`) | include/native/directx 9df86f23 (heads/main); include/spirv 04f10f65 (1.5.4.raytracing.fixed-461-g04f10f6); include/vulkan 6802bb47 (v1.4.363); subprojects/dxbc-spirv 2ecf5bc9 (heads/main); subprojects/dxbc-spirv/submodules/spirv_headers c8ad050f (1.5.4.raytracing.fixed-435-gc8ad050); subprojects/libdisplay-info e3183192 (heads/dxvk) |

## The five unmodified-build checks

| Check | Release (`v3.2.1-stock`) | Debugoptimized (`v3.2.1-dbg`) |
| ----- | ------------------------ | ----------------------------- |
| 1 `git describe --dirty=+` equals `v3.2.1` | passed: `check 1 ok: describe = v3.2.1` | passed: same line |
| 2 `git status --porcelain` empty | passed: `check 2 ok: git status --porcelain is empty` | passed on the second attempt (see note) |
| 3 submodules at their pins | passed: `check 3 ok: submodules at their pins` | passed |
| 4 no CR in `package-release.sh` | passed: `check 4 ok: grep -c CR package-release.sh = 0` | passed: same line |
| 5 posix thread model | passed: `check 5 ok: Thread model: posix` | passed |

Note: the first debugoptimized attempt failed check 2 with `?? subprojects/.wraplock`, a Meson lock file left by the release build. `build_dll.sh` was changed to remove it before the check (committed, refetched), then the build ran from the same clean tag. No tracked file was changed in the clone. The release DLL was built with the earlier script revision, which differs only by that one line.

## Release build

| Item | Value |
| ---- | ----- |
| Command | `bash ./package-release.sh v3.2.1-stock /home/schuldakt/dxvk-out --no-package --64-only` |
| Output | `~/dxvk-out/dxvk-v3.2.1-stock/x64/d3d9.dll` |
| sha256 | e127956ba53e89c675414eea69ec6f591bec840fd856ae756d6198eee44fbbb5 |
| Size | 7,122,944 bytes |
| Duration | 89 s |
| Manifest entry | `self-v3.2.1-release`, expect `DXVK: v3.2.1`, `Build: x86_64 gcc 13.0.0` |

## Debugoptimized build

| Item | Value |
| ---- | ----- |
| Command | `meson setup --cross-file build-win64.txt --buildtype debugoptimized --prefix /home/schuldakt/dxvk-out/dxvk-v3.2.1-dbg --bindir x64 --libdir x64 -Db_ndebug=if-release -Dbuild_id=true /home/schuldakt/dxvk-out/build.v3.2.1-dbg` then `meson install -C /home/schuldakt/dxvk-out/build.v3.2.1-dbg --skip-subprojects` |
| Output | `~/dxvk-out/dxvk-v3.2.1-dbg/x64/d3d9.dll` (build directory kept) |
| sha256 | 6e200fe3ed718fd9d56fa2d7059498db58e0a78803c7c8112ce9b26ba758149f |
| Size | 339,579,247 bytes (symbols kept) |
| Duration | 107 s |
| Manifest entry | `self-v3.2.1-debugoptimized`, expect `DXVK: v3.2.1`, `Build: x86_64 gcc 13.0.0` |

Both sha256 values equal the manifest entries (`adopt` was run with `--expect-sha256`, exit 0 both times) and differ from each other and from the official DLL (4dfa7553...b3db, 7,532,544 bytes) and from the probe DLL (d6ad73fd...fb8d).

## Byte-identity with the official DLL

Not possible and not expected. The official DLL comes from upstream's GCC 16.2.0 with UCRT; these builds use Ubuntu's GCC 13 posix MinGW. The release DLL is 409,600 bytes smaller than the official one. The check that the pipeline adds nothing is behavioural (BUILD-02, protocol section 11), not a hash comparison.

## Open items

- The `Build:` log line `x86_64 gcc 13.0.0` is taken from the probe DLL's observed log and from Meson's compiler line in these builds. Neither stock DLL has been loaded by the game, so it is unverified for them.
- The manifest entry `probe-renderdoc-v3.2.1` has `expect_log.Build` = `x86_64 gcc 13.2.0`, but the probe's real line is `x86_64 gcc 13.0.0`. `swap_dll.py adopt` has no way to correct it (same hash: "nothing to do"); the manifest was not edited by hand.
- Relation to the probe clone: the clone was reused. Probe leftovers moved to `~/dxvk-probe-archive/`; the clone-local probe tag (was 17aafd66) was deleted so the repo's `v3.2.1` (peels to 83247ae0) is the one the builds used. The probe commit 5f44cb22 remains reachable only through the clone's reflog.
- The Windows repo's `swtor` tip is not an unmodified tree (the author's commit 29706d6e and 11 upstream commits beyond 3.2.1); the stock builds are made at the tag. Rebasing `swtor` onto the tag is pending for Phase 2.
