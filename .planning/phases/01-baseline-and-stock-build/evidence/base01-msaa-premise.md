# BASE-01: MSAA premise check

Plan 01-03. Question: on DXVK 3.2.1, which SWTOR render targets are multisampled at each in-game Anti Aliasing level? Everything below comes from saved evidence only. The `.rdc` captures were not opened for this write-up; the numbers are read from the four listing files written by `tools/swtor/rd_list_targets.py`.

The sweep did not follow the protocol. Read `## Deviations from the plan` before trusting any row.

## Method

- RenderDoc 1.47.0 (renderdoccmd.exe file version on the machine; protocol section 3 pins 1.47).
- DLL under test: a probe build, not the official 3.2.1 DLL. It is the DXVK 3.2.1 release commit 83247ae0 plus an 8-line switch in `src/dxvk/dxvk_instance.cpp` that sets `ENABLE_VULKAN_RENDERDOC_CAPTURE` when a marker file exists (`tools/swtor/build_probe.sh`). Log version string `v3.2.1-1-g5f44cb22`, adopted in the manifest as `probe-renderdoc-v3.2.1`, sha256 `d6ad73fd8a5e62b128e9efc243075e6b84b41106b239905325c02bea6667fb8d` (from `session.json`). The source difference from 3.2.1 changes no rendering code; that is the author's and the build script's claim and was not re-checked here.
- Attach route: none of the protocol's routes. The launcher routes (`launch-measure.cmd renderdoc`, and the child-capture route) did not get RenderDoc to attach or load, per the author. The author then instructed the probe build above. RenderDoc's Vulkan layer is switched on by the marker file `D:\dxvk-logs\renderdoc.on`, and the author attached with File > Attach to Running Instance. No fallback from protocol section 3.1 was used. Section 3.1 records the direct-start deviation as the chosen order; the probe build is outside that list.
- Configuration: `dxvk.conf` B (`d3d9.samplerAnisotropy = 16`). Log: `Binding model: Descriptor buffer`, `Debug Utils are enabled. May affect performance.` (RenderDoc run, never timed).
- Premise scene: the burner character's location at the time of the sweep, not the Fleet main ring (the author is on a burner account and not on Fleet). Pose evidence: `D:\dxvk-swtor-data\evidence\phase01\base01\base01-pose.png`, sha256 `409093428f3d4d48c8401217908e59e688a6353df6f8fec4c5c7e3e575f55eeb`. In-game coordinates and camera heading were not reported (RESEARCH Open Question 9 stays open). The scene is independent of the 01-04 spot cards.
- AA was switched inside one running session without a restart; the author reports the game applied each change live. Capture times: aa-high 17:51, aa-very-high 17:53, aa-medium 18:08, aa-off 18:11 (2026-12-20, local time).
- Menu labels, in the order inferred from the file names: Off, Medium, High, Very High. The author did not state the menu order or whether other labels exist.
- One session folder holds all four runs: `D:\dxvk-swtor-data\evidence\phase01\sessions\20261220_base01-aa-all_B` (log, INI, `session.json`). The repo copy of its INI is `evidence/client_settings/base01-aa-all.ini`. One log covers all four captures, so there is one logged `Binding model:` line (Descriptor buffer), not one per run.
- Environment record: `env-base01.md` / `env-base01.json` (RTX 4080, driver 621.47).

## AA level table

Main colour and main depth are identified by size and sample count (3440x1440, the swapchain size) and by resource order in the listing. They were not confirmed by looking at the bound targets in the captures (no screenshots exist). Where a single-sample 3440x1440 pair exists next to a 4-sample pair, the single-sample pair is the likely resolve destination; that is an inference from the listing only.

| Menu label (inferred order) | INI `AntiAliasingLevel` | Main colour (format, WxH, samples) | Main depth (format, WxH, samples) | Other multisampled targets | Resolve | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Off | 0 (from the only INI copy, taken at 18:14, after the Off capture; consistent, not independently verified) | Image (72152) B8G8R8A8_UNORM 3440x1440 samples=1 | Image (72153) D24S8 3440x1440 samples=1 | none | n/a | `aa-off.rdc` sha256 `b6ea5a6a4d35cd6654a1d23124c2a835fe5ef3e2724fd06ccdabfe5b07705d68`; listing `aa-off.txt` |
| Medium | not recorded | Image (50726) B8G8R8A8_UNORM 3440x1440 samples=1 | Image (50727) D24S8 3440x1440 samples=1 | none | n/a | `aa-medium.rdc` sha256 `309d65d9677bffcdb72cf9c641ae046349d3c5109515705a4119b3cf086a23f3`; listing `aa-medium.txt` |
| High | not recorded | Image (3) B8G8R8A8_UNORM 3440x1440 samples=4 | Image (4) D24S8 3440x1440 samples=4 | none beyond the pair | not seen in the listing; single-sample Image (7) colour and Image (13) D24S8 at 3440x1440 sit beside the pair | `aa-high.rdc` sha256 `9ad4a042736fd27d1f7a587a3a38e2982ea6ff329a06f1853d30f854645507d3`; listing `aa-high.txt` |
| Very High | not recorded | Image (3) B8G8R8A8_UNORM 3440x1440 samples=4 | Image (4) D24S8 3440x1440 samples=4 | none beyond the pair | same as High | `aa-very-high.rdc` sha256 `806d5e353b08b81de422a5d40a51549b80643afbfd2196745af80eff47e6b741`; listing `aa-very-high.txt` |

Listing lines behind the rows (quoted from the files):

- Off: `Image (72152) 3440x1440 B8G8R8A8_UNORM samples=1 flags=0x3`, `Image (72153) 3440x1440 D24S8 samples=1 flags=0x4`. No line in the file has `samples=` above 1.
- Medium: `Image (50726) 3440x1440 B8G8R8A8_UNORM samples=1 flags=0x3`, `Image (50727) 3440x1440 D24S8 samples=1 flags=0x4`. No line has `samples=` above 1.
- High and Very High (the two listings are byte-identical, `diff` is empty): `Image (3) 3440x1440 B8G8R8A8_UNORM samples=4 flags=0x3`, `Image (4) 3440x1440 D24S8 samples=4 flags=0x4`, then `Image (7) 3440x1440 B8G8R8A8_UNORM samples=1 flags=0x3` and `Image (13) 3440x1440 D24S8 samples=1 flags=0x4`. These are the only lines with `samples=4`.
- Present in every listing: an 8192x4096 R32_FLOAT / D24S8 pair at samples=1 (flags 0x3 / 0x5; the INI has ShadowMapResolution = 2048 with 8 cascades, which fits an 8192x4096 atlas, an inference) and three `Swapchain Image` entries 3440x1440 at samples=1.

The Off and Medium captures show fresh resource ids (72152 and 50726), so the render targets were recreated when the AA level changed. High and Very High show the same ids (3, 4, 7, 13) and the same 5168 textures, so the targets were not recreated between those two captures, or the Very High setting did not take effect. This cannot be told from the listings.

## Control check

The Off row has samples=1 on main colour (Image 72152) and main depth (Image 72153), and no target in the Off listing has more than one sample. The control passes. The Medium listing also has no multisampled target.

## Verdict (D-08)

Verdict: **pass** (agent's reading of the D-08 rule; the gate decision belongs to the author).

D-08 rule: pass when both the main colour target and its depth have more than one sample at one level or more. At High and at Very High the 3440x1440 B8G8R8A8_UNORM colour image and the 3440x1440 D24S8 depth image both have samples=4, and Off and Medium have samples=1 throughout. The rule is met as written. Three facts limit how far the row can be trusted: the main-target identification rests on size, sample count and resource order, not on a look at the bound targets in the captures; the DLL under test is the probe build, not the official 3.2.1 DLL; and the scene is not the Fleet main ring. A single-sample 3440x1440 colour and depth pair also exists at High and Very High, which the listing alone cannot place as the resolve destination or as a second render path.

## AA level for B and C (D-11)

AA level for B and C: High (INI AntiAliasingLevel = not recorded, samples = 4)

Reason for the proposal: both High and Very High show exactly 4 samples on main colour and depth, so both meet the 4-sample rule, and the plan names no tie-break. High is proposed because it is the lower of the two and Very High's setting is not shown to differ from High (see below). Sample counts match A's forced 4x. The INI value for High is not recorded, so plan 01-04 must either read it from a High session or leave it out of the settings table.

## Side observations

- `Invalid VS float constant index 305`: 4 lines in the one session log (all `err:` lines in the log are these four). `env_record.py` counts the same 4.
- `Transparency supersampling (SSAA) is unsupported`: not in the log.
- AA applied without a restart: reported by the author; supported by the fresh resource ids at Off and Medium.
- In-game frame limiter: the session INI has `MinFrameTime = 4.9999999e-003`, which `env_record.py` flags as `LIMITER ACTIVE (200 fps cap)` (D-10). The INI records the value at 18:14 only.
- The log has two `Game:` / `DXVK:` header blocks (lines 1 and 28) and one `Binding model: Descriptor buffer` line; the cause was not investigated.
- Log `Build: x86_64 gcc 13.0.0`; the manifest's `expect_log.Build` says `gcc 13.2.0`. This mismatch affects the plan 01-06 manifest check, not the premise.
- Implicit Vulkan layers enabled on the machine (OBS, Steam overlay and Fossilize, CapFrameX, RenderDoc) are listed in `env-base01.md`; they describe the machine at record time, not the capture moment.

## Deviations from the plan

Each unmet acceptance criterion, with what it costs.

1. Probe build instead of the official 3.2.1 DLL (D-05 and D-06, and D-01's order of work). The premise is read on a DLL that adds one environment switch. Consequence: sample counts come from the same rendering code as 3.2.1 by construction, but "official DLL" is not literally true; the manifest entry `probe-renderdoc-v3.2.1` stands in for it. The build was made on the author's explicit instruction after both launcher routes failed.
2. No protocol attach route and no section 3.1 fallback. Consequence: the method note above is the record; nothing was checked against the section 3.1 order.
3. Premise scene is the burner character's current location, not the Fleet main ring. Consequence: sample counts are scene-independent in principle (they follow from how the game creates its targets) but this was not shown; the pose has no coordinates or heading.
4. AA switched in one session without a restart, one capture per level, not one fully restarted run per level. Consequence: the Very High capture shares resource ids with High, so it is unproven that Very High applied.
5. File names are `aa-off.txt`, `aa-medium.txt`, `aa-high.txt`, `aa-very-high.txt`, not `aa-<label>_textures.txt`. Consequence: none for content; plan references use the existing names.
6. No colour or depth screenshots. Consequence: main-target identification rests on the listing alone.
7. One session folder `sessions/20261220_base01-aa-all_B`, not one per level, with one INI copy (AntiAliasingLevel = 0). Consequence: the INI value for Medium, High and Very High is unknown, and the repo has one INI copy `client_settings/base01-aa-all.ini`, not one per level.
8. Menu order and labels are inferred from file names. Consequence: the labels in the table and in the B/C line could differ from the in-game menu text.

## Gate decision (author)

Gate decision (author): PENDING
