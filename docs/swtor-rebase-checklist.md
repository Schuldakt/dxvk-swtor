# Rebase checklist (BUILD-05)

Moves the `swtor` branch onto a new upstream DXVK release `vX.Y.Z`. Run it from the Windows repo; builds run in WSL as in `docs/swtor-build.md`. Fork commits keep new code in new files and hook sites to single lines, so a rebase should be small. Target: under one hour.

1. Record the starting point.
   Commands: `git rev-parse swtor`, `git describe swtor`, `git submodule status`.
   Expected: a commit hash, `v3.2.1-N-g<hash>` (or the tag of the last rebase plus a suffix) and six clean submodule lines. Write the three outputs into the rebase log notes; they are the baseline for steps 4 and 5.

2. Get the new release.
   Commands: first time only `git remote add upstream https://github.com/doitsujin/dxvk.git`; then `git fetch upstream --tags --force`; optionally `git verify-tag vX.Y.Z` after importing the maintainer key.
   Expected: `vX.Y.Z` appears in `git tag -l`. `--force` replaces the local marker tag `v3.2.1` with upstream's signed tag on the same commit; `git rev-parse --short=8 'v3.2.1^{commit}'` still prints `83247ae0`.

3. Read the upstream diff before rebasing.
   Command: `git diff v3.2.1..vX.Y.Z --stat -- src/d3d9 src/util/config src/dxvk/dxvk_graphics.* src/dxvk/dxvk_shader*.* src/dxvk/dxvk_context.cpp src/dxvk/dxvk_device_info.cpp`, then grep the same diff for the tripwire names (see Tripwires): `git diff v3.2.1..vX.Y.Z | grep -nE "UpdateAlphaToCoverangeAndAlphaTest|D3D9ShaderOptions|InitShaderOptions|DxvkShaderHash|g_profiles|enableDescriptorHeap|m_hasMeshShaderDerivatives|samplerLodBias"`.
   Expected: a short stat of files the fork touches. Any tripwire hit is read in full before step 4 and noted in the log.

4. Rebase.
   Commands: `git config rerere.enabled true`; `git rebase --onto vX.Y.Z <old base> swtor`; then `git range-diff <old base>..swtor@{1} vX.Y.Z..swtor`. `<old base>` is the upstream commit the fork currently sits on: `v3.2.1` after the move-to-tag, or `104cf5c7` while the base choice in `evidence/go-no-go.md` is keep-base.
   Expected: the rebase finishes without conflicts, or with conflicts only in hook sites; every fork commit maps with `=` or an understood `!` in the range-diff. A commit that shows `<` or `>` only is read before going on.

5. Submodules.
   Commands: `git submodule update --init --recursive`, then `git submodule status`, compared with step 1.
   Expected: no `+`, `-` or `U` lines. If dxbc-spirv or shader-hash code changed, say so in the log: hash lists from Phase 4 onward may need regeneration.

6. Rebuild release and debugoptimized per `docs/swtor-build.md` (fetch the clone, check out the rebased tip, run `build_dll.sh` for each build type with `--expect-describe` set to the expected `vX.Y.Z-N-g<hash>`).
   Command: `git describe swtor`.
   Expected: `vX.Y.Z-N-g<hash>`; both builds pass the five checks and stage a DLL and `build-info.json`.

7. Keys-unset comparison against the official DLL of the new release.
   Commands: download the release tarball from GitHub and compare its sha256 with the GitHub asset digest; adopt its `d3d9.dll` with `python -I tools/swtor/swap_dll.py adopt ...`; run one launch with the official DLL and one with the fork build, `swap_dll.py conf none` in both, so no fork keys are set; diff the two `swtor_d3d9.log` startup sections.
   Expected: the only differences are the `DXVK:` and `Build:` lines; `Binding model` and the enabled-extension list are identical; there is no `Effective configuration:` block because no `dxvk.conf` is present.

8. Fleet capture: protocol section 11, with the fork build in place of Bs and the new official DLL as B.
   Command: the section 11 launches, then `analyze_captures.py compare` as written there.
   Expected: within the pooled noise of the current baseline. The baseline noise has to be measured first (protocol section 8); until it exists this step has no yardstick, and the log says so.

9. Tag and record.
   Commands: `git tag -a swtor-mN -m "<one line>"` (D-20, local, annotated; N counts rebases or milestones), adopt the fork DLLs into the manifest with `swap_dll.py adopt`, append a row to the Rebase log below.
   Expected: `git describe swtor` reports `swtor-mN`; `python -I tools/swtor/swap_dll.py status` lists the new entries.

## Tripwires

Names whose presence in the upstream diff means a fork hook site may have moved:

- `UpdateAlphaToCoverangeAndAlphaTest` (D3D9 alpha test and alpha-to-coverage state)
- `D3D9ShaderOptions`
- `InitShaderOptions`
- `DxvkShaderHash`
- `g_profiles` (per-game config profiles)
- `enableDescriptorHeap`
- `m_hasMeshShaderDerivatives`
- `samplerLodBias`

## Time box

Target under one hour for steps 1 to 6 and 9 (QA-05); the two launch sets of steps 7 and 8 are timed separately. If steps 3 to 5 alone exceed an hour, stop and record why: the diff size of the fork has grown.

## Rebase log

| Date | From tag | To tag | Elapsed | Outcome |
| ---- | -------- | ------ | ------- | ------- |
| | | | | |

Upstream communication (issues, pull requests, their descriptions) is for humans only; nothing in this procedure writes to upstream (AGENTS.md).
