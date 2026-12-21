---
phase: 01-baseline-and-stock-build
plan: 06
subsystem: build
tags: [toolchain, wsl, mingw, build, rebase]

requires:
  - phase: 01-baseline-and-stock-build
    provides: "go-no-go.md (GO WITH CONDITIONS, move-to-tag), swap_dll.py adopt and manifest (01-01), capture protocol (01-04)"
provides:
  - "tools/swtor/build_dll.sh: build driver with five unmodified-build checks"
  - "Annotated local tag v3.2.1 on 83247ae0"
  - "Manifest entries self-v3.2.1-release and self-v3.2.1-debugoptimized"
  - "docs/swtor-build.md, docs/swtor-rebase-checklist.md, protocol section 11, evidence/build-record.md"
affects: [01-07, BUILD-02, 02-01]

tech-stack:
  added: []
  patterns: ["builds only from a WSL ext4 clone of committed code, gated by five checks"]

key-files:
  created:
    - tools/swtor/build_dll.sh
    - docs/swtor-build.md
    - docs/swtor-rebase-checklist.md
    - .planning/phases/01-baseline-and-stock-build/evidence/build-record.md
  modified:
    - docs/swtor-capture-protocol.md

key-decisions:
  - "No .gitattributes rule: the WSL clone checks out LF blobs and build_dll.sh fails on a CR in package-release.sh (recorded in docs/swtor-build.md)"
  - "The probe's clone ~/dxvk-swtor-build was reused after moving its output to ~/dxvk-probe-archive and removing its local probe tag"

requirements-completed: [BUILD-01, BUILD-03, BUILD-05]

duration: one session
completed: 2026-12-20
status: complete
---

# Phase 1 Plan 06: Stock builds, build procedure and rebase checklist Summary

**Unmodified DXVK 3.2.1 release and debugoptimized x64 `d3d9.dll` built at the annotated `v3.2.1` tag with posix MinGW GCC 13 in WSL2, adopted into the hash-checked builds folder, with the build procedure, BUILD-02 protocol section and rebase checklist written from what ran.**

## What happened

- Task 1 (author's `sudo apt` step) was done before this run. Re-checked: Thread model posix, gcc 13-posix, Meson 1.10.1, Ninja 1.13.2, glslang 11:16.2.0, `/usr/share/hwdata/pnp.ids` present (Ubuntu 26.04.1 LTS).
- `build_dll.sh` committed (2c9d4e84), then the annotated tag `v3.2.1` created on 83247ae0 (`git cat-file -t` prints `tag`; `git describe swtor` printed `v3.2.1-51-g2c9d4e84`).
- The existing probe clone was reused (see Deviations). Release build `v3.2.1-stock`: 89 s, 7,122,944 bytes, sha256 `e127956b...fbbb5`. Debugoptimized `v3.2.1-dbg`: 107 s, 339,579,247 bytes, sha256 `6e200fe3...9f`. Both adopted (exit 0) with `expect_log` `DXVK: v3.2.1`, `Build: x86_64 gcc 13.0.0`.
- Docs: `docs/swtor-build.md` and `evidence/build-record.md` written from the transcript and logs; protocol section 11 and `docs/swtor-rebase-checklist.md` written without any baseline number (the pooled noise does not exist yet, and both documents say it must be measured first).

## Acceptance evidence

- Unmodified checks, both builds (from the logs): `check 1 ok: describe = v3.2.1`, `check 2 ok: git status --porcelain is empty`, `check 3 ok: submodules at their pins`, `check 4 ok: grep -c CR package-release.sh = 0`, `check 5 ok: Thread model: posix`.
- The CR check in the clone: `grep -c $'\r' package-release.sh` printed `0`.
- Manifest: four DLLs; the two new entries have `expect_log.DXVK = v3.2.1`, sha256 values differ from each other, the official DLL (4dfa7553...) and the probe (d6ad73fd...). The debugoptimized DLL is larger than the release one.
- Transcript `D:/dxvk-swtor-data/evidence/phase01/build/transcript.txt` holds the commands and outputs.
- `git log` shows no tool or model trailer in the build_dll.sh commit messages. The task commits carry none either.
- Docs greps: `## Line endings`, `Thread model: posix`, `git tag -a v3.2.1`, `--buildtype debugoptimized`, `swap_dll.py adopt`, `git range-diff`, `git fetch upstream --tags`, `Effective configuration`, `section 11`, `swtor-mN`, the eight tripwire names, `## Time box`, `## Rebase log` all present.
- Not run (by design): protocol section 11 itself, which is plan 01-07's BUILD-02 work and needs the baseline noise.

## Deviations from Plan

**1. [Rule 3 - Blocking] Reused the probe clone instead of making a fresh one.** `~/dxvk-swtor-build` already existed from `build_probe.sh`, detached on the probe commit with untracked `out-probe/` and `build-probe.log` and a clone-local `v3.2.1` tag that would have clashed with the fetch. The leftovers were moved (not deleted) to `~/dxvk-probe-archive/`, the clone-local tag (17aafd66) removed, and origin's tag fetched. The probe DLL and its manifest entry are untouched. Commits: none (WSL only).

**2. [Rule 1 - Bug] `build_dll.sh` check 2 failed on Meson's `subprojects/.wraplock`.** The release build leaves this untracked lock file, so a second build in the same clone failed the clean-tree check. The script now removes that file before the check. Commit b50886c3. The release DLL was built with the earlier revision, which differs only by that line; the checks it ran are identical.

**3. Mis-quoted CR check.** A first `grep -c $"\r"` in the transcript counted the letter r (65 and 40). The correct check (`$'\r'`) was re-run and printed 0; the transcript says to discard the first two lines.

## Open items

- Manifest entry `probe-renderdoc-v3.2.1` says `Build: x86_64 gcc 13.2.0`; the real line is `13.0.0`. `swap_dll.py adopt` offers no correction (same hash is a no-op) and the manifest was not hand-edited.
- `Build: x86_64 gcc 13.0.0` for the stock DLLs comes from the probe's observed log and Meson's compiler line; unverified until a stock DLL is loaded by the game.
- The debugoptimized DLL is 340 MB (unstripped DWARF); a `use` copies that into the game folder.
- `swtor` is not yet rebased onto the tag (Phase 2); the stock builds are from the tag, not the tip. Nothing was pushed and the `v3.2.1` tag is local.
- Baseline noise is still unmeasured, so protocol section 11 and checklist step 8 have no yardstick yet.

## Known Stubs

None.

## Threat Flags

None. The only new trust crossing is the WSL-to-Windows DLL copy, which `adopt --expect-sha256` re-checks (T-01-22).

## Self-Check: PASSED

Files exist: `tools/swtor/build_dll.sh`, `docs/swtor-build.md`, `docs/swtor-rebase-checklist.md`, `evidence/build-record.md`. Commits exist: 2c9d4e84, b50886c3, 36023ff2, 88f237de. Manifest entries present.
