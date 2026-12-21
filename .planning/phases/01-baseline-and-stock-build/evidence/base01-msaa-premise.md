# BASE-01: MSAA premise check

Plan 01-03. Question: on DXVK 3.2.1, which SWTOR render targets are multisampled at each in-game Anti Aliasing level? Everything below comes from saved evidence only. The `.rdc` captures were not opened for this write-up; the numbers are read from the four listing files written by `tools/swtor/rd_list_targets.py`, and, after the author's gate call, from the eight Texture Viewer screenshots (see Method and the table notes).

The sweep did not follow the protocol. Read `## Deviations from the plan` before trusting any row.

## Method

- RenderDoc 1.47.0 (renderdoccmd.exe file version on the machine; protocol section 3 pins 1.47).
- DLL under test: a probe build, not the official 3.2.1 DLL. It is the DXVK 3.2.1 release commit 83247ae0 plus an 8-line switch in `src/dxvk/dxvk_instance.cpp` that sets `ENABLE_VULKAN_RENDERDOC_CAPTURE` when a marker file exists (`tools/swtor/build_probe.sh`). Log version string `v3.2.1-1-g5f44cb22`, adopted in the manifest as `probe-renderdoc-v3.2.1`, sha256 `d6ad73fd8a5e62b128e9efc243075e6b84b41106b239905325c02bea6667fb8d` (from `session.json`). The source difference from 3.2.1 changes no rendering code; that is the author's and the build script's claim and was not re-checked here.
- Attach route: none of the protocol's routes. The launcher routes (`launch-measure.cmd renderdoc`, and the child-capture route) did not get RenderDoc to attach or load, per the author. The author then instructed the probe build above. RenderDoc's Vulkan layer is switched on by the marker file `D:\dxvk-logs\renderdoc.on`, and the author attached with File > Attach to Running Instance. No fallback from protocol section 3.1 was used. Section 3.1 records the direct-start deviation as the chosen order; the probe build is outside that list.
- Configuration: `dxvk.conf` B (`d3d9.samplerAnisotropy = 16`). Log: `Binding model: Descriptor buffer`, `Debug Utils are enabled. May affect performance.` (RenderDoc run, never timed).
- Premise scene: the burner character's location at the time of the sweep, not the Fleet main ring (the author is on a burner account and not on Fleet). Pose evidence: `D:\dxvk-swtor-data\evidence\phase01\base01\base01-pose.png`, sha256 `409093428f3d4d48c8401217908e59e688a6353df6f8fec4c5c7e3e575f55eeb`. In-game coordinates and camera heading were not reported (RESEARCH Open Question 9 stays open). The scene is independent of the 01-04 spot cards.
- AA was switched inside one running session without a restart; the author reports the game applied each change live. Capture times: aa-high 17:51, aa-very-high 17:53, aa-medium 18:08, aa-off 18:11 (2026-12-20, local time).
- Menu labels, in the order inferred from the file names: Off, Medium, High, Very High. The author later stated the INI mapping 0 = Off, 1 = Medium, 2 = High, 3 = Very High (`AntiAliasingLevel`); on 2026-12-20, during plan 01-04, the author corrected it to Off 0, Medium 2, High 3, Very High 4 ("Okay I was mistaken with my numbers for the ini file. Off = 0, Medium = 2, High = 3, Very High = 4."), and the corrected mapping is the one used below (the earlier one is superseded, kept here for the record); the menu text order itself is still inferred from the file names plus that mapping, and whether other labels exist was not stated.
- Screenshots (added after the first write-up): `D:\dxvk-swtor-data\evidence\phase01\screenshots\aa-{off,medium,high,very-high}-{color,depth}.png`, hyphenated names, in `screenshots\` and not in `base01\` as protocol section 3 says. Orchestrator opened the two High ones; this agent opened the other six (Off, Medium, Very High, colour and depth). Status-bar readings are in the table notes. SHA-256: aa-off-color `d6c1676e069e506e19f52f6d6646ecca9fbc3a7da3a3ed3884b4a7a577038815`, aa-off-depth `9c67b92085ddbf8407a935d48a1f43053976cff002aa9f527023e1a81775a3a9`, aa-medium-color `fb074f07ee2c707aa270cc91e8767b0b54be3c7e7ccf68d2de882262c2be50fe`, aa-medium-depth `082b4f5b011531ef1f4809847c40266b22061a24da75719bde83d7570762b221`, aa-high-color `9b9987e66f87e358b3e5a8437bb767b2daa2f3ddc4cab79dc4f61a3aa255d9b1`, aa-high-depth `914b2bba01e5abe330eb81c82cde8357e4d0a4254b6172a4d19a658cb3753e2e`, aa-very-high-color `b9def361ec4c5892e5c3b1336d15c2977d87f6c54495058f641af37783ab02fd`, aa-very-high-depth `60b5fb70eda21c834bab17969616e52f7eabba10278c5d6ef19457c7d27d0489`.
- State after the sweep (checked by the orchestrator, 2026-12-20): the game folder holds the managed `official-3.2.1` DLL again, the marker file was renamed to `D:\dxvk-logs\renderdoc.off`, and the game and launcher were not running. The four `.rdc` files are still in `base01\` (sha256 as in the table).
- One session folder holds all four runs: `D:\dxvk-swtor-data\evidence\phase01\sessions\20261220_base01-aa-all_B` (log, INI, `session.json`). The repo copy of its INI is `evidence/client_settings/base01-aa-all.ini`. One log covers all four captures, so there is one logged `Binding model:` line (Descriptor buffer), not one per run.
- Environment record: `env-base01.md` / `env-base01.json` (RTX 4080, driver 621.47).

## AA level table

Main colour and main depth were first identified by size and sample count (3440x1440, the swapchain size) and by resource order in the listing. The screenshots now check this directly for depth at every level and for colour at High and Very High; at Off and Medium the displayed colour image is a different single-sample image than the one named in the table (see Screenshot readings). Where a single-sample 3440x1440 pair exists next to a 4-sample pair, the single-sample pair is the likely resolve destination; that is an inference from the listing only.

| Menu label (inferred order) | INI `AntiAliasingLevel` | Main colour (format, WxH, samples) | Main depth (format, WxH, samples) | Other multisampled targets | Resolve | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Off | 0 (author's mapping; also the value in the only INI copy, taken at 18:14, after the Off capture) | Image (72152) B8G8R8A8_UNORM 3440x1440 samples=1 | Image (72153) D24S8 3440x1440 samples=1 | none | n/a | `aa-off.rdc` sha256 `b6ea5a6a4d35cd6654a1d23124c2a835fe5ef3e2724fd06ccdabfe5b07705d68`; listing `aa-off.txt` |
| Medium | 2 (author's corrected statement; was 1; no INI copy shows it) | Image (50726) B8G8R8A8_UNORM 3440x1440 samples=1 | Image (50727) D24S8 3440x1440 samples=1 | none | n/a | `aa-medium.rdc` sha256 `309d65d9677bffcdb72cf9c641ae046349d3c5109515705a4119b3cf086a23f3`; listing `aa-medium.txt` |
| High | 3 (author's corrected statement, was 2; the smoke-b2 INI copy of plan 01-04 shows 3 with the author reporting High) | Image (3) B8G8R8A8_UNORM 3440x1440 samples=4 | Image (4) D24S8 3440x1440 samples=4 | none beyond the pair | not seen in the listing; single-sample Image (7) colour and Image (13) D24S8 at 3440x1440 sit beside the pair | `aa-high.rdc` sha256 `9ad4a042736fd27d1f7a587a3a38e2982ea6ff329a06f1853d30f854645507d3`; listing `aa-high.txt` |
| Very High | 4 (author's corrected statement; was 3; no INI copy shows it) | Image (3) B8G8R8A8_UNORM 3440x1440 samples=4 | Image (4) D24S8 3440x1440 samples=4 | none beyond the pair | same as High | `aa-very-high.rdc` sha256 `806d5e353b08b81de422a5d40a51549b80643afbfd2196745af80eff47e6b741`; listing `aa-very-high.txt` |

Screenshot readings (Texture Viewer status bars; the Texture Viewer's event position when each was taken is not recorded):

| Level | Colour screenshot status bar | Depth screenshot status bar | Checked by |
| --- | --- | --- | --- |
| Off | `Image (72157) - 3440x1440 1 mips - B8G8R8A8_UNORM`; lit 3D scene, no HUD | `Image (72153) - 3440x1440 1 mips - D24S8`; character silhouette | this agent |
| Medium | `Image (50731) - 3440x1440 1 mips - B8G8R8A8_UNORM`; dark scene | `Image (50727) - 3440x1440 1 mips - D24S8`; character silhouette | this agent |
| High | `Image (3) - 3440x1440 MS 4x 1 mips - B8G8R8A8_UNORM`; 3D scene | `Image (4) - 3440x1440 MS 4x 1 mips - D24S8`; character silhouette | orchestrator |
| Very High | `Image (3) - 3440x1440 MS 4x 1 mips - B8G8R8A8_UNORM`; dark scene | `Image (4) - 3440x1440 MS 4x 1 mips - D24S8`; character silhouette | this agent |

What this settles: at High and Very High the screenshots show the 4x colour and depth pair directly, ids 3 and 4, matching the listing rows. At Off and Medium the depth screenshots show Image (72153) and Image (50727), matching the table. The Off and Medium colour screenshots show Image (72157) and Image (50731), not Image (72152) and Image (50726) named in the table; the listings give both pairs as 3440x1440 B8G8R8A8_UNORM samples=1 (Off also has Image (72156); Medium also Image (50730)). The sample count is 1 either way, so the control check is unaffected, but which of these single-sample images is the "main colour" at Off and Medium is not settled. No target in the Off or Medium listing has more than one sample.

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

AA level for B and C: High (INI AntiAliasingLevel = 3, samples = 4)

Correction, 2026-12-20 (plan 01-04): this line first read `High (INI AntiAliasingLevel = 2, samples = 4)`, from the author's first mapping. The author corrected the mapping to Off 0, Medium 2, High 3, Very High 4. The label (High), the sample count and the gate decision are unchanged; only the INI value changed.

Reason for the proposal: both High and Very High show exactly 4 samples on main colour and depth, so both meet the 4-sample rule, and the plan names no tie-break. High is the lower of the two and Very High's setting is not shown to differ from High (see below). Sample counts match A's forced 4x. The INI value for High comes from the author's statement, not from a premise-run INI copy. It was first written as 2 and corrected to 3; plan 01-04's smoke-b2 INI copy (`AntiAliasingLevel = 3`, author reporting High) agrees with 3. The author named no other level, so B and C use High (confirmed in the gate decision below).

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
6. No colour or depth screenshots. RESOLVED in part after the first write-up: the author supplied eight screenshots in `screenshots\`, not `base01\` and hyphen-named. They confirm the 4x colour/depth pair at High and Very High and the depth image at Off and Medium. They do not settle which single-sample colour image is main at Off and Medium (Image 72157 / 50731 shown, versus 72152 / 50726 in the table). Remaining cost: that identification, which does not change any sample count.
7. One session folder `sessions/20261220_base01-aa-all_B`, not one per level, with one INI copy (AntiAliasingLevel = 0). Consequence: the repo has one INI copy `client_settings/base01-aa-all.ini`, not one per level. RESOLVED in part: the author stated the mapping 0 = Off, 1 = Medium, 2 = High, 3 = Very High, so the INI values are filled in from that statement (corrected on 2026-12-20, see Method); only the Off value is backed by a saved INI copy.
8. Menu order and labels are inferred from file names. Consequence: the labels in the table and in the B/C line could differ from the in-game menu text. PARTLY RESOLVED: the author's INI mapping gives the same four labels in the same order; the menu text itself was still not read from the game.

## Open items carried forward

- Probe build used instead of the official DLL (deviation 1, D-05).
- The scene was the burner character's location, not the Fleet main ring, with no coordinates or heading.
- The Very High listing is byte-identical to High's, so it is unproven that Very High applied.
- Menu label order is inferred from file names plus the author's INI mapping.
- `MinFrameTime = 4.9999999e-003` (200 fps cap) must come off before any timed capture (D-10).
- Four `Invalid VS float constant index 305` errors in the session log.
- The manifest `expect_log.Build` says `gcc 13.2.0`; the probe logs `gcc 13.0.0`. The fix belongs to plan 01-06.
- Which single-sample colour image is main at Off and Medium (Screenshot readings above).

## Gate decision (author)

Gate decision (author): PASS

Author's words, 2026-12-20: "Pass" (option `pass`). The author named no other AA level, so configurations B and C use High (INI `AntiAliasingLevel` = 3 after the 2026-12-20 correction, 4 samples; recorded as 2 at the time of the gate call). The caveats under Open items travel with this decision.
