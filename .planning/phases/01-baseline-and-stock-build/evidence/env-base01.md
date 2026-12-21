# Environment record: set `base01`

## Machine

- GPU: NVIDIA GeForce RTX 4080, driver 621.47, compute capability 8.9 (Ada)
- Windows: Windows-11-10.0.26300-SP0
- G-Sync / VRR: NOT RECORDED
- Profile Inspector backup: MISSING (sha256 None)
- GPU preference registry: [('DirectXUserGlobalSettings', 'VRROptimizeEnable=0;')]
- Persistent environment variables: VK_SDK_PATH=C:\VulkanSDK\1.4.350.0
- Implicit Vulkan layers:
  - C:\ProgramData\obs-studio-hook\obs-vulkan64.json [HKLM] enabled
  - C:\Program Files (x86)\Steam\SteamOverlayVulkanLayer64.json [HKLM] enabled
  - C:\Program Files (x86)\Steam\SteamFossilizeVulkanLayer64.json [HKLM] enabled
  - C:\Program Files\CapFrameX\vulkan\cfx_osd_vklayer.json [HKLM] enabled
  - C:\Program Files\RenderDoc\renderdoc.json [HKLM] enabled
  - C:\ProgramData\obs-studio-hook\obs-vulkan32.json [HKLM (32-bit view)] enabled
  - C:\Program Files (x86)\Steam\SteamOverlayVulkanLayer.json [HKLM (32-bit view)] enabled
  - C:\Program Files (x86)\Steam\SteamFossilizeVulkanLayer.json [HKLM (32-bit view)] enabled
  - C:\Program Files\CapFrameX\vulkan\x86\cfx_osd_vklayer.json [HKLM (32-bit view)] enabled
  - C:\Program Files\RenderDoc\x86\renderdoc.json [HKLM (32-bit view)] enabled
  - C:\ProgramData\obs-studio-hook\we-obs-vulkan64.json [HKCU] enabled
  - C:\ProgramData\obs-studio-hook\we-obs-vulkan32.json [HKCU] enabled
  - C:\ProgramData\obs-studio-hook\we-obs-vulkan64.json [HKCU (32-bit view)] enabled
  - C:\ProgramData\obs-studio-hook\we-obs-vulkan32.json [HKCU (32-bit view)] enabled
- CapFrameX capture info (None):

## Sessions

### 20261220_base01-aa-all_B (cfg B)

- d3d9.dll: probe-renderdoc-v3.2.1 (sha256 d6ad73fd8a5e62b128e9efc243075e6b84b41106b239905325c02bea6667fb8d), dxvk.conf: B
- DXVK: v3.2.1-1-g5f44cb22 | Build: x86_64 gcc 13.0.0 | Game: swtor.exe
- Binding model: Descriptor buffer
- Config file found: yes
- Effective configuration: d3d9.samplerAnisotropy = 16
- Swapchain (present mode, extent, image count, refresh): Format:          VK_FORMAT_B8G8R8A8_UNORM; Color space:     VK_COLOR_SPACE_SRGB_NONLINEAR_KHR; Present mode:    VK_PRESENT_MODE_IMMEDIATE_KHR (dynamic: yes); Buffer size:     3440x1440; Image count:     3; Timing:          yes (relative)
- Windowed: None
- Shader cache: Cache: 1920 shaders (26.7 MB)
- VS-constant errors: 4, total err lines: 4
- client_settings.ini: AntiAliasingLevel=0, MinFrameTime=4.9999999e-003, FullScreen=true, D3DFullScreen=false, ShadowMapResolution=2048, ShadowMapNumCascades=8, Height=1440, NativeHeight=3055, NativeWidth=5431, Width=3440
- Frame limiter: LIMITER ACTIVE (200 fps cap)

## Checks

- Driver: 621.47
- Binding model identical across DXVK sessions: yes (Descriptor buffer)
- In-game limiter (D-10): ACTIVE in 20261220_base01-aa-all_B
- Implicit layer enabled: obs-vulkan64.json (HKLM); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- Implicit layer enabled: SteamOverlayVulkanLayer64.json (HKLM); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- Implicit layer enabled: SteamFossilizeVulkanLayer64.json (HKLM); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- Implicit layer enabled: cfx_osd_vklayer.json (HKLM); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- Implicit layer enabled: renderdoc.json (HKLM); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- Implicit layer enabled: obs-vulkan32.json (HKLM (32-bit view)); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- Implicit layer enabled: SteamOverlayVulkanLayer.json (HKLM (32-bit view)); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- Implicit layer enabled: SteamFossilizeVulkanLayer.json (HKLM (32-bit view)); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- Implicit layer enabled: cfx_osd_vklayer.json (HKLM (32-bit view)); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- Implicit layer enabled: renderdoc.json (HKLM (32-bit view)); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- Implicit layer enabled: we-obs-vulkan64.json (HKCU); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- Implicit layer enabled: we-obs-vulkan32.json (HKCU); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- Implicit layer enabled: we-obs-vulkan64.json (HKCU (32-bit view)); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- Implicit layer enabled: we-obs-vulkan32.json (HKCU (32-bit view)); set its DISABLE_ variable at launch (launch-measure.cmd) and note it
- VS-constant errors per session: 20261220_base01-aa-all_B=4
