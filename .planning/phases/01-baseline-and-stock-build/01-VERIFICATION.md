---
phase: 01-baseline-and-stock-build
verified: 2026-12-20T00:00:00Z
status: passed
score: 3/5 roadmap success criteria met or mostly met (SC1 met with caveats, SC3 partly, SC4 mostly); SC2 and SC5 unmet
behavior_unverified: 0
overrides_applied: 4
overrides:
  - must_have: "SC2: A capture set exists for A, B and C at three spots, 3+ interleaved runs each, plus C screenshots and an environment record per set (BASE-02, BASE-03, BASE-04)"
    reason: "Baseline deferred: to be captured before the first feature milestone needs a before-number. Deferred by the author on 2026-12-20 to proceed to feature work; tracked in STATE.md Deferred Items and evidence/go-no-go.md conditions. Verifier's original status was gaps_found."
    accepted_by: "Schuldakt (author)"
    accepted_at: "2026-12-21T04:00:13Z"
  - must_have: "SC5 / BUILD-02: A Fleet capture on the self-built unmodified DLL falls within measured noise of configuration B"
    reason: "Fleet comparison deferred with the baseline, which supplies its noise band. Deferred by the author on 2026-12-20 to proceed to feature work; tracked in STATE.md Deferred Items and evidence/go-no-go.md conditions. Verifier's original status was gaps_found."
    accepted_by: "Schuldakt (author)"
    accepted_at: "2026-12-21T04:00:13Z"
  - must_have: "SC4 / BUILD-04: author swaps official and any fork build and confirms from the log which one loaded (release AND debugoptimized)"
    reason: "Release build identified by log; the debugoptimized launch is deferred until that build is first needed. Deferred by the author on 2026-12-20 to proceed to feature work; tracked in STATE.md Deferred Items and evidence/go-no-go.md conditions. Verifier's original status was gaps_found."
    accepted_by: "Schuldakt (author)"
    accepted_at: "2026-12-21T04:00:13Z"
  - must_have: "SC3: A written go/no-go decision citing those numbers exists before any fork code is written"
    reason: "Go decision made by the author without baseline numbers, setting aside the Phase 0 gate. Deferred by the author on 2026-12-20 to proceed to feature work; tracked in STATE.md Deferred Items and evidence/go-no-go.md conditions. Verifier's original status was gaps_found."
    accepted_by: "Schuldakt (author)"
    accepted_at: "2026-12-21T04:00:13Z"
re_verification: null
gaps:
  - truth: "SC2: A capture set exists for A, B and C at three spots, 3+ interleaved runs each, plus C screenshots and an environment record per set (BASE-02, BASE-03, BASE-04)"
    status: failed
    reason: "Deferred by the author (01-05, 2026-12-20). No baseline sessions were run. Only four Fleet smoke captures exist (two pairs, one run each; the first pair is mislabelled). No C capture, no foliage or combat spot, no noise figure, no BASE-04 stills, no env-baseline record."
    artifacts:
      - path: ".planning/phases/01-baseline-and-stock-build/evidence/go-no-go.md"
        issue: "States plainly that results-baseline.*, env-baseline.*, base04-visual.md and s01-s09.ini were not produced"
    missing:
      - "Nine baseline sessions (A/B/C x fleet/dummy/foliage, three interleaved rounds)"
      - "env-baseline record"
      - "C stills of UI text, reflective floor, foliage"
  - truth: "SC5 / BUILD-02: A Fleet capture on the self-built unmodified DLL falls within measured noise of configuration B"
    status: failed
    reason: "Deferred by the author (01-07). No Fleet capture exists on the self-built DLL, and there is no noise band to compare against."
    artifacts:
      - path: ".planning/phases/01-baseline-and-stock-build/evidence/build-verification.md"
        issue: "Says 'BUILD-02 is not met'"
    missing:
      - "Fleet pairs on self-built release vs official, judged against baseline pooled noise"
  - truth: "SC4 / BUILD-04: author swaps official and any fork build and confirms from the log which one loaded (release AND debugoptimized)"
    status: partial
    reason: "Official, probe and self-built release were each identified by log plus session.json sha256. The debugoptimized DLL (339 MB) has never been loaded by the game, so it is not shown to start. Release and debugoptimized print identical DXVK/Build lines; only sha256 distinguishes them."
    artifacts:
      - path: "D:/dxvk-swtor-data/builds/self-v3.2.1-debugoptimized/d3d9.dll"
        issue: "Adopted into manifest, sha256 matches, never launched"
    missing:
      - "One launch with the debugoptimized DLL"
  - truth: "SC3: A written go/no-go decision citing those numbers exists before any fork code is written"
    status: partial
    reason: "A written decision exists (GO WITH CONDITIONS, author, 2026-12-20) but it cites no baseline numbers, because none exist. It rests on the author's stated preference. The record itself says it 'makes no recommendation' and that no FORK-PLAN decision row can be assigned. The decision is recorded; the 'citing those numbers' part is unmet."
    artifacts:
      - path: ".planning/phases/01-baseline-and-stock-build/evidence/go-no-go.md"
        issue: "Decision present; measured basis absent"
    missing:
      - "Baseline numbers before the first feature milestone needs a before-number (condition 1 of the record)"
deferred: []
human_verification: []
---

# Phase 01: Baseline and Stock Build Verification Report

**Phase Goal:** The author knows from measured evidence that the fork is viable (multisampled scene targets exist, baseline numbers recorded, go decision made) and has a self-built, unmodified DXVK 3.2.1 DLL that matches the official release.
**Verified:** 2026-12-20
**Status:** gaps_found
**Re-verification:** No, initial verification
**Mode:** mvp (the goal is not in "As a ..., I want ..., so that ..." form; verified against the ROADMAP success criteria rather than a user-flow table)

## Verdict

The phase goal is only partly achieved. Two of its three measurement clauses are unmet: the multisampled targets are shown to exist, but no baseline numbers were recorded and the go decision rests on no measurement. The build half is largely delivered: a self-built DLL exists and is identified by its log. The Fleet comparison that would show it "matches the official release" never ran.

Deferrals by the author are reported as not satisfied. The override mechanism needs a recorded `overrides:` entry matching a must-have, and none was accepted, so none is applied. The author may add overrides if they want these accepted formally; I did not invent any.

## Roadmap Success Criteria

| # | Success criterion | Status | Evidence |
|---|-------------------|--------|----------|
| 1 | Author can state which render targets are multisampled at each AA level on the official 3.2.1 DLL, evidence saved | VERIFIED WITH CAVEATS | `evidence/base01-msaa-premise.md`: 4x 3440x1440 B8G8R8A8 colour and D24S8 depth at High and Very High; Off and Medium have none (listings + 8 screenshots). Caveats the evidence itself records: run on the probe DLL (3.2.1 release commit plus an 8-line RenderDoc marker switch), not the official DLL; scene was not Fleet; Very High capture is byte-identical to High so it is unproven that Very High applied; resolve destination is inferred, not seen. Author gate: "Pass". Gate outcome (multisampled targets exist) is sound; the literal wording "on the official DLL" is not met. |
| 2 | Capture set A/B/C, three spots, 3+ interleaved runs, C screenshots, environment record per set | FAILED (deferred by author) | Only `captures/` holds 4 Fleet smoke JSONs (A_fleet_r01/r02, B_fleet_r01/r02), one run each, first pair mislabelled. No C, no foliage or combat spot, no stills, no env-baseline (only `env-smoke.*` and `env-base01.*`). |
| 3 | Written go/no-go citing those numbers, before fork code | PARTIAL | `go-no-go.md` records "GO WITH CONDITIONS" with the author's reason. It cites only the smoke pair, which it itself labels not a baseline. No numbers support the decision. No fork code exists yet, so the ordering condition holds trivially, but the CLAUDE.md Phase 0 gate ("baseline measured, then go/no-go") was set aside by the author, as recorded. |
| 4 | Follow a written procedure to build release and debugoptimized d3d9.dll in WSL2 posix MinGW, swap with official, log shows which loaded | MOSTLY MET | Procedure `docs/swtor-build.md` (131 lines) and `tools/swtor/build_dll.sh`. Both DLLs exist on disk with sha256 matching `build-record.md` and `manifest.json` (e127956b..., 6e200fe3...; I recomputed them). Release loaded: `sessions/20261220_v07_B` log shows `DXVK: v3.2.1`, `Build: x86_64 gcc 13.0.0`, `session.json` records `self-v3.2.1-release` and its sha256. Official and probe identified in earlier sessions. Debugoptimized never loaded (gap above). |
| 5 | Fleet capture on self-built DLL within measured noise of B; rebase checklist exists | PARTIAL | Rebase checklist exists (`docs/swtor-rebase-checklist.md`, 64 lines: range-diff, keys-unset log comparison, Fleet capture, each with command and expected result). Fleet comparison not run, no noise figure exists. |

## Requirements Coverage (all 10 IDs from the ROADMAP and plans, cross-checked with REQUIREMENTS.md)

| Requirement | Status | Evidence / note |
|-------------|--------|-----------------|
| BASE-01 | SATISFIED with caveats | Premise table above. Met on the probe build and a non-Fleet scene, not the official DLL at Fleet. The REQUIREMENTS.md checkbox ticks it; the traceability row says "met on the probe build". Accurate. |
| BASE-02 | NOT SATISFIED (deferred by author) | Only `env-smoke.*` and `env-base01.*` exist, covering two of the capture sets, none for a baseline. Checkbox correctly unticked. |
| BASE-03 | NOT SATISFIED (deferred by author) | No three-spot A/B/C set; no C capture at all. |
| BASE-04 | NOT SATISFIED (deferred by author) | No stills or clips. |
| BASE-05 | RECORDED, not measurement-backed | A recorded decision exists and the requirement text ("recorded go/no-go decision from the baseline numbers") is only half met: the decision exists, the baseline numbers it was meant to rest on do not. REQUIREMENTS.md ticks it ("go recorded with the baseline deferred"). I treat this as satisfied as an author decision checkpoint, but flag that the "from the baseline numbers" clause is unmet. |
| BUILD-01 | SATISFIED | Documented, repeatable procedure; DLL built and hash-verified. |
| BUILD-02 | NOT SATISFIED (deferred by author) | No Fleet comparison. |
| BUILD-03 | SATISFIED as built; never run | 339,579,247-byte debugoptimized DLL exists, manual `meson setup` documented. |
| BUILD-04 | PARTIAL | Three DLLs identified by log; debugoptimized never loaded. REQUIREMENTS.md checkbox is unticked and the traceability row says Partial. Accurate. |
| BUILD-05 | SATISFIED | Checklist exists with commands and expected results. |

Orphaned requirements: none. REQUIREMENTS.md maps exactly these ten IDs to Phase 1.

## "Unmodified" claim

Holds for the DLLs, not the branch tip. `build_dll.sh` builds at the annotated local tag `v3.2.1` (verified: `git cat-file -t v3.2.1` is `tag`, peels to 83247ae0), and runs five checks (describe equals `v3.2.1`, clean status, submodule pins, no CR, posix thread model), all recorded as passed for both builds; the v07 log's `DXVK: v3.2.1` (no `-N-g` suffix) confirms the release DLL came from the tag with a clean tree. But `swtor` HEAD differs from the tag in `src/`: 12 commits and 15 files (522 insertions, 376 deletions), including the author's 29706d6e (whole-file reformat of `src/dxvk/dxvk_instance.cpp` plus the RenderDoc switch) and 11 upstream commits. "No DXVK source changes" therefore does not hold for the branch. The go-no-go record chose move-to-tag, with the rebase pending before Phase 2. Until it happens, the branch is not the tree that was built and measured.

"Matches the official release" is also not shown. It is not byte-identical by construction (GCC 13 posix vs upstream GCC 16.2 UCRT; 7,122,944 vs 7,532,544 bytes), and the behavioural check, BUILD-02, was deferred. Startup logs match except version, build line and shader-cache discard (documented in `build-verification.md`).

## Tooling

| Item | Result |
|------|--------|
| `tools/swtor/swap_dll.py selftest` | PASS (20 checks) |
| `analyze_captures.py selftest` | PASS |
| `ingest_capture.py selftest` | PASS |
| `env_record.py selftest` | PASS |
| Debt markers (TBD/FIXME/XXX) in `tools/swtor` and `docs/swtor-*.md` | None found |
| Manifest sha256 of 4 DLLs vs files on disk | Match |

Probe execution: no `scripts/*/tests/probe-*.sh` declared or present. Skipped.

## Known inaccuracies carried in the evidence (WARNING level)

- Manifest `probe-renderdoc-v3.2.1.expect_log.Build` says `gcc 13.2.0`; the probe's real line is `gcc 13.0.0`. Recorded as open in build-record.md; the `adopt` command cannot correct it.
- Smoke test pair 1 is mislabelled (probe DLL labelled A, native labelled B); not used, but the files remain in `captures/`.
- CapFrameX average (176.1) differs from the script's (176.72) on one capture, unexplained.
- B_fleet_r02 was captured with the OBS and CapFrameX Vulkan layers loaded and on a cold cache. Not a clean B.
- `MinFrameTime` of 200 fps cap is active; the engine holds about 178 fps anyway, so D-10 "uncapped" is not achievable as written.

## Human verification

None required for the gaps above; each needs author in-game capture, not judgment. The author needs to run the nine sessions (or accept formally with overrides), run the Fleet comparison, and launch the debugoptimized DLL once.

## Gaps Summary

1. Baseline absent: SC2, BASE-02, BASE-03, BASE-04 (author-deferred).
2. Go decision lacks numbers: SC3 half-met; BASE-05 depends on the author's call alone.
3. BUILD-02 unmet: SC5's first half (author-deferred), blocked on gap 1 since it needs the noise band.
4. BUILD-04 partial: debugoptimized never launched.
5. Branch tip is not the built tree until the move-to-tag rebase runs.

Gap 1 is the root; gap 3 depends on it. Recommended routing: do not close Phase 1 as passed. Either run the deferred captures (a short Fleet-only set, plus one debugoptimized launch, would close gaps 3 and 4), or record explicit `overrides:` entries to carry the deferrals into Phase 2 with the conditions already listed in `go-no-go.md`.

---

_Verified: 2026-12-20_
_Verifier: Claude (foundry-verifier)_
