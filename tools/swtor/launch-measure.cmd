@echo off
setlocal
rem Starts the SWTOR launcher for a measurement or capture session (plan 01-01).
rem Close the launcher fully first, so the game inherits this environment.
rem
rem Implicit Vulkan layers (the CapFrameX overlay, the OBS capture hook) only load
rem into DXVK processes, never into native Direct3D 9. Left on they would add cost to
rem configurations B and C and not to A, so they are switched off for measurement.
set DISABLE_CAPFRAMEX_VULKAN_LAYER=1
set DISABLE_VULKAN_OBS_CAPTURE=1
set DXVK_LOG_LEVEL=info
rem An empty value removes the variable, so no HUD and no debug overrides reach the game.
set DXVK_HUD=
set DXVK_DEBUG=
rem Argument "renderdoc": RenderDoc layer route of the BASE-01 sweep. A capture run is never timed.
if /i "%~1"=="renderdoc" set ENABLE_VULKAN_RENDERDOC_CAPTURE=1
start "" "D:\Star Wars - The Old Republic\launcher.exe"
endlocal
