# Environment record: set `smoke`

## Machine

- GPU: NVIDIA GeForce RTX 4080, driver 621.47, compute capability 8.9 (Ada)
- Windows: Windows-11-10.0.26300-SP0
- G-Sync / VRR: G-Sync ON; Maximum Performance (author, 2026-12-20; the author did not say whether this is the Windows power plan or the NVIDIA power management mode)
- Profile Inspector backup: D:/dxvk-swtor-data/evidence/phase01/nip/swtor.nip (sha256 1892f78d95ef78da9abe123dc3d1b52a259ae14694c8b86969d6fa82aefd57ca)
- GPU preference registry: [('DirectXUserGlobalSettings', 'VRROptimizeEnable=0;'), ('d:\\star wars - the old republic\\swtor\\retailclient\\swtor.exe', 'GpuPreference=2;')]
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
- CapFrameX capture info (A_fleet_r01__CapFrameX-swtor.exe-2026-12-20T190333.json):
  - AppVersion: 1.9.3.2
  - Id: 99553124-b3a3-4c8f-a018-a08e39770d88
  - Processor: AMD Ryzen 7 9800X3D
  - GameName: Star Wars: The Old Republic
  - ProcessName: swtor.exe
  - CreationDate: 2026-12-21T02:03:33.4073721Z
  - DeviceName: DESKTOP-E0P4JGU
  - Motherboard: ASUS ROG STRIX X870-F GAMING WIFI
  - OS: Microsoft Windows 11 Pro Build 26300
  - SystemRam: 64GB (2x32GB) 6000MT/s
  - GPUDriverVersion: 621.47
  - GPU: NVIDIA GeForce RTX 4080
  - ApiInfo: unknown
  - ResizableBar: Enabled
  - WinGameMode: Enabled
  - HAGS: Enabled
  - PresentationMode: Windowed or Borderless
  - ResolutionInfo: 

## Sessions

### 20261220_smoke-a2_A (cfg A)

- d3d9.dll: None (sha256 None), dxvk.conf: None
- native D3D9, no DXVK log
- client_settings.ini: AntiAliasingLevel=0, MinFrameTime=4.9999999e-003, FullScreen=true, D3DFullScreen=false, ShadowMapResolution=2048, ShadowMapNumCascades=8, Height=1440, NativeHeight=3055, NativeWidth=5431, Width=3440
- Frame limiter: LIMITER ACTIVE (200 fps cap)

### 20261220_smoke-a_A (cfg A)

- d3d9.dll: None (sha256 None), dxvk.conf: None
- native D3D9, no DXVK log
- client_settings.ini: AntiAliasingLevel=0, MinFrameTime=0, FullScreen=true, D3DFullScreen=false, ShadowMapResolution=2048, ShadowMapNumCascades=8, Height=1440, NativeHeight=3055, NativeWidth=5431, Width=3440
- Frame limiter: no limiter

### 20261220_smoke-b2_B (cfg B)

- d3d9.dll: official-3.2.1 (sha256 4dfa75535232d7197e20d03a04e4929883d0c8090338cd3d6a9d611d9bedb3db), dxvk.conf: B
- DXVK: 3.2.1 | Build: x86_64 gcc 16.2.0 | Game: swtor.exe
- Binding model: Descriptor heap
- Config file found: yes
- Effective configuration: d3d9.samplerAnisotropy = 16
- Swapchain (present mode, extent, image count, refresh): Format:          VK_FORMAT_B8G8R8A8_UNORM; Color space:     VK_COLOR_SPACE_SRGB_NONLINEAR_KHR; Present mode:    VK_PRESENT_MODE_IMMEDIATE_KHR (dynamic: yes); Buffer size:     3440x1440; Image count:     3; Timing:          yes (relative)
- Windowed: None
- Shader cache: Cache: 1920 shaders (26.7 MB)
- VS-constant errors: 4, total err lines: 4
- client_settings.ini: AntiAliasingLevel=3, MinFrameTime=4.9999999e-003, FullScreen=true, D3DFullScreen=false, ShadowMapResolution=2048, ShadowMapNumCascades=8, Height=1440, NativeHeight=3055, NativeWidth=5431, Width=3440
- Frame limiter: LIMITER ACTIVE (200 fps cap)

### 20261220_smoke-b_B (cfg B)

- d3d9.dll: probe-renderdoc-v3.2.1 (sha256 d6ad73fd8a5e62b128e9efc243075e6b84b41106b239905325c02bea6667fb8d), dxvk.conf: B
- DXVK: v3.2.1-1-g5f44cb22 | Build: x86_64 gcc 13.0.0 | Game: swtor.exe
- Binding model: Descriptor heap
- Config file found: yes
- Effective configuration: d3d9.samplerAnisotropy = 16
- Swapchain (present mode, extent, image count, refresh): Format:          VK_FORMAT_B8G8R8A8_UNORM; Color space:     VK_COLOR_SPACE_SRGB_NONLINEAR_KHR; Present mode:    VK_PRESENT_MODE_IMMEDIATE_KHR (dynamic: yes); Buffer size:     3440x1440; Image count:     3; Timing:          yes (relative)
- Windowed: None
- Shader cache: Cache: 1920 shaders (26.7 MB)
- VS-constant errors: 4, total err lines: 4
- client_settings.ini: AntiAliasingLevel=0, MinFrameTime=0, FullScreen=true, D3DFullScreen=false, ShadowMapResolution=2048, ShadowMapNumCascades=8, Height=1440, NativeHeight=3055, NativeWidth=5431, Width=3440
- Frame limiter: no limiter

## Checks

- Driver: 621.47
- Binding model identical across DXVK sessions: yes (Descriptor heap)
- In-game limiter (D-10): ACTIVE in 20261220_smoke-a2_A, 20261220_smoke-b2_B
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
- VS-constant errors per session: 20261220_smoke-b2_B=4, 20261220_smoke-b_B=4
