# Building DXVK in WSL2 (as run, 2026-12-20)

This is the procedure that produced the unmodified 3.2.1 release and debugoptimized `d3d9.dll`. Every command below is in the build transcript (`D:\dxvk-swtor-data\evidence\phase01\build\transcript.txt`) or in a build log (`~/dxvk-out/logs/<outname>.log`). Machine: Ubuntu 26.04.1 LTS in WSL2. The record of both builds is `.planning/phases/01-baseline-and-stock-build/evidence/build-record.md`.

Builds only ever contain committed code. The Windows working tree is never read by a build: a WSL clone fetches the commit, and `tools/swtor/build_dll.sh` refuses a dirty or half-checked-out tree.

## Prerequisites

The author runs this once in the Ubuntu terminal (it needs `sudo`). Do not install the `mingw-w64` metapackage: it brings the Windows-thread compilers as the default.

```text
sudo apt update && sudo apt install meson ninja-build glslang-tools hwdata pkg-config gcc-mingw-w64-x86-64-posix g++-mingw-w64-x86-64-posix
```

Check, as run:

```text
$ x86_64-w64-mingw32-g++ -v 2>&1 | grep -E "Thread model|gcc version"
Thread model: posix
gcc version 13-posix (GCC)
$ meson --version
1.10.1
$ ninja --version
1.13.2
$ glslang --version | head -1
Glslang Version: 11:16.2.0
$ test -f /usr/share/hwdata/pnp.ids && echo "pnp.ids present"
pnp.ids present
```

`Thread model: posix` is mandatory (DXVK needs C++ threading). `build_dll.sh` checks it again before every build.

## One-time clone

On this machine the clone `~/dxvk-swtor-build` already existed from the BASE-01 probe build (`tools/swtor/build_probe.sh`). It was reused: the probe's leftovers (`out-probe/`, `build-probe.log`) were moved to `~/dxvk-probe-archive/` (nothing deleted), `subprojects/.wraplock` was removed, and the clone-local probe tag was deleted so that the repo's own `v3.2.1` could be fetched. On a machine without a clone:

```text
git clone /mnt/c/Users/Schuldakt/Documents/dxvk-swtor ~/dxvk-swtor-build
git -C ~/dxvk-swtor-build fetch origin --tags
git -C ~/dxvk-swtor-build show origin/swtor:tools/swtor/build_dll.sh > ~/build_dll.sh
```

`build_dll.sh` is taken with `git show` from the committed blob, never from `/mnt/c`, so it has LF line endings. Re-take it after every commit that changes it. The build clone's `origin` is the Windows repo through `/mnt/c`; nothing is pushed anywhere. Submodules are fetched from their upstream URLs during the first build (`git submodule update --init --recursive`).

## Line endings

Decision: no `.gitattributes` rule is added.

- The Windows checkout has `core.autocrlf=true`, which is why shell scripts there show CRLF. Builds never read that working copy.
- The WSL clone is made by Linux git, which checks out the committed LF blobs unchanged. Recorded in the transcript from this clone: `grep -c $'\r' ~/dxvk-swtor-build/package-release.sh` printed `0`, and `grep -c $'\r' ~/build_dll.sh` printed `0`.
- `build_dll.sh` fails the build (check 4) if a CR ever reaches `package-release.sh`.
- A root `.gitattributes` would be a fork-only file in the upstream tree, carried by every rebase, and it would renormalise the Windows working copy.

Revisit only if check 4 ever fails.

## Tagging

Upstream's `v3.2.1` tag points at `83247ae0`, "[meta] Release 3.2.1". The repo had no such tag, and DXVK takes its version string from `git describe --dirty=+` (Meson runs it without `--tags`), so a local annotated tag marks the release commit:

```text
git tag -a v3.2.1 83247ae0 -m "DXVK 3.2.1 release commit, local marker"
git cat-file -t v3.2.1                    # tag
git rev-parse --short=8 'v3.2.1^{commit}' # 83247ae0
git describe swtor                        # v3.2.1-51-g2c9d4e84 when it was made
```

The tag must be annotated. With a lightweight tag `git describe` finds nothing and the build silently reports the official `3.2.1`, which makes a self-built DLL look like the official one. The tag is local; do not push it. A later `git fetch upstream --tags --force` replaces it with upstream's signed tag on the same commit.

## Release build (BUILD-01)

```text
bash ~/build_dll.sh v3.2.1 release v3.2.1-stock --expect-describe v3.2.1
```

It fetches, checks out `v3.2.1` detached, updates submodules, then runs five checks and stops at the first failure: (1) `git describe --dirty=+` equals `v3.2.1`; (2) `git status --porcelain` is empty; (3) no `git submodule status` line starts with `+`, `-` or `U`; (4) no CR in `package-release.sh`; (5) `Thread model: posix`. Then it runs the upstream path with no extra options:

```text
bash ./package-release.sh v3.2.1-stock /home/schuldakt/dxvk-out --no-package --64-only
```

Result: `~/dxvk-out/dxvk-v3.2.1-stock/x64/d3d9.dll`, 7,122,944 bytes, sha256 `e127956b...fbbb5`, 89 s. All five checks passed (see the record).

## Debugoptimized build (BUILD-03)

```text
bash ~/build_dll.sh v3.2.1 debugoptimized v3.2.1-dbg --expect-describe v3.2.1
```

Same five checks, then a manual Meson setup (`package-release.sh` cannot make this build type):

```text
meson setup --cross-file build-win64.txt --buildtype debugoptimized --prefix /home/schuldakt/dxvk-out/dxvk-v3.2.1-dbg --bindir x64 --libdir x64 -Db_ndebug=if-release -Dbuild_id=true /home/schuldakt/dxvk-out/build.v3.2.1-dbg
meson install -C /home/schuldakt/dxvk-out/build.v3.2.1-dbg --skip-subprojects
```

Result: 339,579,247 bytes (DWARF symbols, not stripped; about 48 times the release DLL, so a swap into the game folder copies 340 MB), sha256 `6e200fe3...9f`, 107 s. The build directory `~/dxvk-out/build.v3.2.1-dbg` is kept for profilers.

The script's first debugoptimized attempt stopped at check 2: the release build left `subprojects/.wraplock` (a Meson lock file) in the clone. The script now removes that file before the check; the second attempt ran with the corrected script. The release DLL was built with the earlier script revision, which differs only by that line.

## Register in the builds folder

`build_dll.sh` writes `x64/build-info.json` next to the DLL (commit, describe, submodule pins, compiler, tool versions, command, sha256, size, duration, `expect_log`) and copies both to `D:\dxvk-swtor-data\builds\incoming\<outname>\`. On Windows:

```text
python -I tools/swtor/swap_dll.py adopt --name self-v3.2.1-release --file D:/dxvk-swtor-data/builds/incoming/v3.2.1-stock/d3d9.dll --expect-sha256 e127956ba53e89c675414eea69ec6f591bec840fd856ae756d6198eee44fbbb5 --expect-dxvk v3.2.1 --expect-build "x86_64 gcc 13.0.0" --source "self-built at v3.2.1 (83247ae0), release, WSL posix MinGW"
python -I tools/swtor/swap_dll.py adopt --name self-v3.2.1-debugoptimized --file D:/dxvk-swtor-data/builds/incoming/v3.2.1-dbg/d3d9.dll --expect-sha256 6e200fe3ed718fd9d56fa2d7059498db58e0a78803c7c8112ce9b26ba758149f --expect-dxvk v3.2.1 --expect-build "x86_64 gcc 13.0.0" --source "self-built at v3.2.1 (83247ae0), debugoptimized, WSL posix MinGW"
```

`adopt` re-checks the sha256 in Windows (WSL computes it first). Use the DLL with `swap_dll.py use <name>`, which the author runs.

## Identification

| DLL | `DXVK:` log line | `Build:` log line |
| --- | ---------------- | ----------------- |
| official 3.2.1 | `DXVK: 3.2.1` | `Build: x86_64 gcc 16.2.0` |
| self-built at the tag (release or debugoptimized) | `DXVK: v3.2.1` | `Build: x86_64 gcc 13.0.0` (expected, see below) |
| self-built from the `swtor` tip | `DXVK: v3.2.1-N-g<hash>` | same |

The `Build:` expectation for the stock DLLs comes from the probe DLL's observed log (`Build: x86_64 gcc 13.0.0`) and from the compiler version Meson printed in these builds (`C++ compiler for the host machine: x86_64-w64-mingw32-g++ (gcc 13.0.0 ...)`). The stock DLLs have not been loaded by the game yet, so the line is unverified for them. Open: the manifest entry of the probe (`probe-renderdoc-v3.2.1`) still says `x86_64 gcc 13.2.0`, which is wrong; `swap_dll.py adopt` reports "already adopted with this hash; nothing to do" and has no way to correct it.

The release and debugoptimized DLLs of one commit print the same two lines. They are told apart only by sha256 and size, through `python -I tools/swtor/swap_dll.py status`.

## Troubleshooting

- `Thread model: win32` (check 5 fails): the `mingw-w64` metapackage was installed. Run `update-alternatives --display x86_64-w64-mingw32-g++`, select the posix alternative, or install the two `-posix` packages from Prerequisites.
- `DXVK: 3.2.1` in a self-built DLL's log: the tag is missing or lightweight, so `git describe` found nothing. Recreate it as annotated (Tagging).
- `FAIL check 4`: a CR reached `package-release.sh`. The clone was made or edited by a Windows git; remake it in WSL.
- Meson stops on a missing `pnp.ids`: install `hwdata`.
- `Build directory ... already exists` or `FAIL: ... already exists`: remove `~/dxvk-out/dxvk-<outname>` and `~/dxvk-out/build.<outname>` of that build, then re-run.
- `FAIL check 2` with `?? subprojects/.wraplock`: use the current `build_dll.sh`; older revisions did not remove it.
- Compiler difference: official DLLs come from upstream's GCC 16.2.0 with UCRT; these builds use Ubuntu's GCC 13 posix MinGW. The DLLs are therefore never byte-identical to the official one, and a DLL from this toolchain is compared to the official one by behaviour (protocol section 11), not by hash.
