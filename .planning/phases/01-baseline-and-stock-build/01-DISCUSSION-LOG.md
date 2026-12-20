# Phase 1: Baseline and Stock Build - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-20
**Phase:** 1-Baseline and Stock Build
**Areas discussed:** MSAA premise evidence, Capture protocol, Evidence and go/no-go record, Build and DLL swap workflow

---

## MSAA premise evidence

### Evidence method

| Option | Description | Selected |
| ------ | ----------- | -------- |
| RenderDoc first | One frame capture per AA level on the official DLL, reading image sample counts. Attach through the launcher and descriptor-heap support unverified. | ✓ |
| DXVK logs first | Debug-level log on the official DLL, looking for sample counts. Depends on stock 3.2.1 logging them. | |
| Both, cross-checked | RenderDoc and logs must agree. About double the session time. | |
| You decide | Researcher picks the method that works. | |

**User's choice:** RenderDoc first

### Fallback if RenderDoc fails

| Option | Description | Selected |
| ------ | ----------- | -------- |
| Log check, then workarounds | Stock debug logging first, then RenderDoc workarounds (direct launch, descriptor heap off for the capture run). Gate stays ahead of fps captures. | ✓ |
| Pull the build forward | Build the stock DLL early with a throwaway logging patch. Bends the "toolchain after go" gate. | |
| Stop and ask me | No pre-agreed fallback. | |

**User's choice:** Log check, then workarounds

### AA levels covered

| Option | Description | Selected |
| ------ | ----------- | -------- |
| Every level incl. Off | One capture per menu setting; Off is the control. | ✓ |
| Off and High only | Two captures; intermediate levels unknown. | |
| Only the level I play on | One capture plus Off. | |

**User's choice:** Every level incl. Off

### Pass condition

| Option | Description | Selected |
| ------ | ----------- | -------- |
| Colour and depth multisampled | Main scene colour target and depth buffer both above one sample at one level or more; partial results reviewed by the author. | ✓ |
| Any multisampled scene target | Lower bar; details left to the frame map. | |
| I judge it from the table | No preset rule. | |

**User's choice:** Colour and depth multisampled

---

## Capture protocol

### Tool and 1%-low definition

| Option | Description | Selected |
| ------ | ----------- | -------- |
| CapFrameX, P1 percentile | 1% low = 1st-percentile fps. Stable, easy to recompute. | ✓ |
| CapFrameX, 1% low average | Average of the slowest 1% of frames. Noisier. | |
| PresentMon CLI + script | Raw CSVs and an agent script. More setup. | |

**User's choice:** CapFrameX, P1 percentile

### Frame rate and sync

| Option | Description | Selected |
| ------ | ----------- | -------- |
| Uncapped, G-Sync as you play | No limiter anywhere; VRR state recorded; V-Sync off. | ✓ |
| Capped as you play | One limiter as used in play; hides differences at the cap. | |
| Both, uncapped first | Uncapped for the decision, one capped run as a check. | |

**User's choice:** Uncapped, G-Sync as you play

### AA level for B and C

| Option | Description | Selected |
| ------ | ----------- | -------- |
| Closest to 4x MSAA | The level BASE-01 shows gives 4 samples; else High with the mismatch noted. | ✓ |
| High, always | Matches the M1 criterion; may be 4x versus 8x against A. | |
| Medium and High | Both levels; doubles the B and C captures. | |

**User's choice:** Closest to 4x MSAA

### Spot repeatability

| Option | Description | Selected |
| ------ | ----------- | -------- |
| Fixed pose, dummy combat | Recorded coordinate and heading, standing still; scripted rotation on an operations dummy. | ✓ |
| Fixed pose, real mob pull | Named mob pack; noisier and slower to interleave. | |
| Short fixed routes | 60-second loops; closer to play, more noise. | |

**User's choice:** Fixed pose, dummy combat
**Notes:** Offered more questions on fullscreen mode, GPU generation, HUD use and run order; the author chose to move on and leave them to the planner.

---

## Evidence and go/no-go record

### Evidence storage

| Option | Description | Selected |
| ------ | ----------- | -------- |
| Small files in repo, big ones out | Summaries, environment records, `client_settings.ini` and tables committed; raw captures, `.rdc` files and screenshots outside the repo. | ✓ |
| Everything in the repo | Self-contained, but hundreds of megabytes. | |
| Everything outside the repo | Cleanest fork; record split across two places. | |

**User's choice:** Small files in repo, big ones out

### Hand-back of results

| Option | Description | Selected |
| ------ | ----------- | -------- |
| Agent reads the raw files | Agreed naming scheme; a script computes average, P1 and noise. | ✓ |
| I fill in a template | Hand-copied numbers. | |
| CapFrameX comparison export | Works from CapFrameX's own export. | |

**User's choice:** Agent reads the raw files

### Treatment of the plan's 10% rule

| Option | Description | Selected |
| ------ | ----------- | -------- |
| Guide, not rule | Numbers shown against the guide and noise, with the agent's reading; the author decides. | ✓ |
| Add a hard floor | A named stop point checked first. | |
| Numbers only | Tables and screenshots, no thresholds or reading. | |

**User's choice:** Guide, not rule

### Configuration C evidence

| Option | Description | Selected |
| ------ | ----------- | -------- |
| Stills plus a short clip | Screenshots plus a strafing clip of the reflective floor in C, with the same in B. | ✓ |
| Stills plus my written note | Screenshots and a written line per item. | |
| Stills only | Exactly BASE-04; flicker assessed in Phase 4. | |

**User's choice:** Stills plus a short clip

---

## Build and DLL swap workflow

### Keeping the two checkouts in sync

| Option | Description | Selected |
| ------ | ----------- | -------- |
| WSL clone pulls from Windows repo | Windows repo is a git remote of the WSL clone; builds see committed code only. | ✓ |
| Both push/pull a private remote | Hosted private repo; off-machine backup; code leaves the machine. | |
| Move work into WSL | WSL clone becomes the only working copy. | |

**User's choice:** WSL clone pulls from Windows repo

### Who runs the build

| Option | Description | Selected |
| ------ | ----------- | -------- |
| Agent runs, I watch | Agent runs WSL commands and writes the procedure as it goes; sudo steps go to the author. | ✓ |
| I run from the written procedure | Author runs every step. | |
| Agent first, then I repeat | Extra build cycle to prove repeatability. | |

**User's choice:** Agent runs, I watch

### DLL swap

| Option | Description | Selected |
| ------ | ----------- | -------- |
| Script with named builds | Named, hashed builds; script copies the chosen one and prints which is active; the author runs it. | ✓ |
| Manual rename | `d3d9.dll.official` beside the active DLL, renamed by hand. | |
| Agent swaps directly | Agent writes into the game folder itself. | |

**User's choice:** Script with named builds

### Local version tag

| Option | Description | Selected |
| ------ | ----------- | -------- |
| v3.2.1 base + swtor suffix | Tag the upstream commit `v3.2.1`; builds report `v3.2.1-N-g<hash>`; milestone tags such as `swtor-m0` later. | ✓ |
| Fork-only tags | `swtor-stock-3.2.1`, then `swtor-m0`. | |
| You decide | Planner picks. | |

**User's choice:** v3.2.1 base + swtor suffix

---

## Claude's Discretion

- Exclusive fullscreen versus windowed for the baseline
- Recording GPU generation and the descriptor path (not stated in discussion)
- `DXVK_HUD` use during runs and the interleaving order
- Scene and saved files for the RenderDoc premise captures
- Evidence and builds folder locations, file naming, table layout
- Choice of foliage area and the exact dummy rotation
- Script languages
- Definition of the "unmodified" build on a branch that carries planning-doc commits
- Layout of the rebase checklist

## Deferred Ideas

None.
